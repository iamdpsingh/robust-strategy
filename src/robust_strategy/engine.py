"""Causal transparent strategy selection with frozen holdout, stress and independent traces."""

from __future__ import annotations

import math
import random
import statistics
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .boundary import (
    Currency,
    Identifier,
    Model,
    Money,
    Nonnegative,
    Positive,
    Probability,
    Timestamp,
    digest,
)
from .verification import verify_trace

PROJECT_ID = "QSP-03"


class Close(Model):
    at: Timestamp
    available_at: Timestamp
    price: Positive


class History(Model):
    instrument: Identifier
    currency: Currency
    adjustment: Literal["split_dividend_adjusted"]
    closes: Annotated[list[Close], Field(min_length=90, max_length=4000)]


class Candidate(Model):
    name: Identifier
    fast: Annotated[int, Field(ge=2, le=100)]
    slow: Annotated[int, Field(ge=3, le=252)]
    threshold: Annotated[Probability, Field(le=Decimal("0.2"))] = Decimal(0)
    mode: Literal["trend", "mean_revert"] = "trend"

    @model_validator(mode="after")
    def lengths(self):
        if self.fast >= self.slow:
            raise ValueError("Fast window must be shorter than slow")
        return self


class Options(Model):
    candidates: Annotated[list[Candidate], Field(min_length=1, max_length=25)]
    train_fraction: Annotated[Probability, Field(ge=Decimal("0.3"), le=Decimal("0.7"))] = Decimal(
        "0.5"
    )
    validation_fraction: Annotated[Probability, Field(ge=Decimal("0.15"), le=Decimal("0.4"))] = (
        Decimal("0.25")
    )
    cost_bps: Annotated[Nonnegative, Field(le=100)]
    min_validation_net_return: Money = Decimal(0)
    min_holdout_net_return: Money = Decimal(0)
    max_drawdown: Annotated[Probability, Field(gt=0, lt=1)] = Decimal("0.2")
    minimum_turnover_events: Annotated[int, Field(ge=0, le=100)] = 1
    periods_per_year: Annotated[int, Field(ge=1, le=8784)] = 252
    embargo_periods: Annotated[int, Field(ge=1, le=30)] = 1
    bootstrap_paths: Annotated[int, Field(ge=100, le=1000)] = 200
    bootstrap_block_length: Annotated[int, Field(ge=1, le=30)] = 5
    seed: Annotated[int, Field(ge=0, le=2**31 - 1)] = 7

    @model_validator(mode="after")
    def protocol(self):
        if self.train_fraction + self.validation_fraction > Decimal("0.85"):
            raise ValueError("Preserve at least 15% holdout")
        if len({c.name for c in self.candidates}) != len(self.candidates):
            raise ValueError("Unique candidate names required")
        if (
            not self.min_validation_net_return.is_finite()
            or not self.min_holdout_net_return.is_finite()
        ):
            raise ValueError("Finite acceptance thresholds required")
        return self


def payload_schema():
    return History.model_json_schema()


def decisions(prices, spec):
    prefix = [Decimal(0)]
    for price in prices:
        prefix.append(prefix[-1] + price)
    signals = []
    for end in range(1, len(prices)):
        if end < spec.slow:
            signals.append(0)
            continue
        fast = (prefix[end] - prefix[end - spec.fast]) * spec.slow
        slow = (prefix[end] - prefix[end - spec.slow]) * spec.fast
        signals.append(
            int(fast > slow * (1 + spec.threshold))
            if spec.mode == "trend"
            else int(fast < slow * (1 - spec.threshold))
        )
    return signals


def run_trace(prices, signals, cost_bps):
    returns = []
    previous = 0
    turnovers = []
    for t, signal in enumerate(signals, 1):
        turnover = abs(signal - previous)
        returns.append(
            signal * (prices[t] / prices[t - 1] - 1) - Decimal(turnover) * cost_bps / 10000
        )
        turnovers.append(turnover)
        previous = signal
    return returns, turnovers


def metrics(returns, turnover, periods_per_year):
    if not returns:
        raise ValueError("Nonempty evaluation window required")
    value = Decimal(1)
    peak = value
    worst = Decimal(0)
    for r in returns:
        value *= 1 + r
        peak = max(peak, value)
        worst = min(worst, value / peak - 1)
    data = [float(r) for r in returns]
    if not all(math.isfinite(v) for v in data):
        raise ValueError("Nonfinite strategy statistic")
    sigma = statistics.stdev(data) if len(data) > 1 else 0.0
    sharpe = statistics.mean(data) / sigma * math.sqrt(periods_per_year) if sigma > 0 else None
    return {
        "net_return": value - 1,
        "worst_drawdown": worst,
        "turnover_events": sum(turnover),
        "periods": len(data),
        "annualized_sharpe": sharpe,
    }


def bootstrap_interval(returns, paths, block, seed):
    values = [float(v) for v in returns]
    rng = random.Random(seed)
    samples = []
    n = len(values)
    if n < block:
        raise ValueError("Bootstrap block exceeds holdout length")
    for _ in range(paths):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(values[(start + j) % n] for j in range(block))
        samples.append(statistics.mean(sample[:n]))
    samples.sort()
    return {
        "mean_return_interval_95": [
            samples[int(0.025 * (paths - 1))],
            samples[int(0.975 * (paths - 1))],
        ],
        "paths": paths,
        "block_length": block,
        "method": "circular block bootstrap; descriptive fixed-protocol uncertainty",
    }


def analyze(records, raw_options, as_of, *, knowledge_mode="SYSTEM_KNOWN", holdout_guard=None):
    options = Options.model_validate(raw_options)
    if len(records) != 1:
        raise ValueError("One explicit instrument history per independent experiment")
    source = records[0]
    history = History.model_validate(source.payload)
    times = [c.at for c in history.closes]
    if times != sorted(set(times)) or any(
        c.available_at > c.at or c.at > min(as_of, source.published_at) for c in history.closes
    ):
        raise ValueError("Unique chronological decision-eligible closes required")
    if source.captured_at > history.closes[0].at and (
        knowledge_mode != "PUBLIC_HISTORY" or not source.archived_publication_proven
    ):
        raise ValueError(
            "Historical strategy replay from a later snapshot requires explicit public-history reconstruction"
        )
    prices = [c.price for c in history.closes]
    n = len(prices) - 1
    train_end = int(Decimal(n) * options.train_fraction)
    validation_end = int(Decimal(n) * (options.train_fraction + options.validation_fraction))
    validation_start = train_end + options.embargo_periods
    holdout_start = validation_end + options.embargo_periods
    if (
        min(validation_end - validation_start, n - holdout_start) < 10
        or max(c.slow for c in options.candidates) > train_end
    ):
        raise ValueError("Insufficient independent windows/warmup")
    if (
        n * len(options.candidates) > 50000
        or (n - holdout_start) * options.bootstrap_paths > 1000000
    ):
        raise ValueError("Research trial/uncertainty work budget exceeded")
    protocol = {
        "options": raw_options,
        "instrument": history.instrument,
        "source_payload_sha256": source.payload_sha256,
        "train_end": train_end,
        "validation_start": validation_start,
        "validation_end": validation_end,
        "holdout_start": holdout_start,
    }
    trials = []
    eligible = []
    # Selection only constructs traces through validation; holdout prices are not scored here.
    selection_prices = prices[: validation_end + 1]
    for candidate in options.candidates:
        signals = decisions(selection_prices, candidate)
        net, turnover = run_trace(selection_prices, signals, options.cost_bps)
        result = metrics(
            net[validation_start:validation_end],
            turnover[validation_start:validation_end],
            options.periods_per_year,
        )
        passed = (
            result["net_return"] >= options.min_validation_net_return
            and result["worst_drawdown"] >= -options.max_drawdown
            and result["turnover_events"] >= options.minimum_turnover_events
        )
        trials.append(
            {"candidate": candidate.model_dump(), "validation": result, "validation_passed": passed}
        )
        if passed:
            eligible.append((candidate, result))
    holdout_digest = digest(
        {
            "instrument": history.instrument,
            "closes": [
                {"at": c.at, "price": format(c.price.normalize(), "f")}
                for c in history.closes[holdout_start:]
            ],
        }
    )
    base = {
        "instrument": history.instrument,
        "currency": history.currency,
        "protocol_sha256": digest(protocol),
        "source_id": source.source_id,
        "holdout_sha256": holdout_digest,
        "split": {
            "training_end": train_end,
            "validation_start": validation_start,
            "validation_end": validation_end,
            "holdout_start": holdout_start,
            "end": n,
            "embargo_periods": options.embargo_periods,
        },
        "trials": trials,
        "holdout_evaluated": False,
        "selected_candidate": None,
        "promotion_admissible": False,
    }
    if not eligible:
        return {**base, "state": "REJECTED_VALIDATION"}, [
            "All trials retained; no holdout performance inspected because validation admission failed."
        ]
    candidate, _ = min(
        eligible, key=lambda c: (-c[1]["net_return"], c[1]["turnover_events"], c[0].name)
    )
    if holdout_guard is not None:
        holdout_guard(
            holdout_digest,
            {
                "instrument": history.instrument,
                "start_at": history.closes[holdout_start].at,
                "end_at": history.closes[-1].at,
            },
        )
    signals = decisions(prices, candidate)
    net, turnover = run_trace(prices, signals, options.cost_bps)
    verification = verify_trace(
        prices,
        candidate.fast,
        candidate.slow,
        candidate.threshold,
        candidate.mode,
        options.cost_bps,
        signals,
        net,
    )
    holdout = net[holdout_start:]
    hold_turnover = turnover[holdout_start:]
    outcome = metrics(holdout, hold_turnover, options.periods_per_year)
    baseline_returns = [prices[t] / prices[t - 1] - 1 for t in range(1, len(prices))]
    baseline_cost = Decimal(options.cost_bps) / 10000
    baseline_returns[0] -= baseline_cost
    baseline = metrics(
        baseline_returns[holdout_start:], [0] * len(holdout), options.periods_per_year
    )
    scenarios = []
    for label, cost in [
        ("declared_costs", options.cost_bps),
        ("double_costs", options.cost_bps * 2),
        ("fivefold_costs", options.cost_bps * 5),
    ]:
        stressed, _ = run_trace(prices, signals, cost)
        scenarios.append(
            {
                "scenario": label,
                "cost_bps": cost,
                "result": metrics(
                    stressed[holdout_start:], hold_turnover, options.periods_per_year
                ),
            }
        )
    shock = list(holdout)
    shock[len(shock) // 2] -= Decimal("0.05") * signals[holdout_start + len(shock) // 2]
    scenarios.append(
        {
            "scenario": "predeclared_midwindow_five_point_frozen_position_shock",
            "result": metrics(shock, hold_turnover, options.periods_per_year),
        }
    )
    qualified = outcome["net_return"] >= options.min_holdout_net_return and all(
        s["result"]["worst_drawdown"] >= -options.max_drawdown for s in scenarios
    )
    return {
        **base,
        "state": "RESEARCH_ACCEPTED" if qualified else "REJECTED_HOLDOUT",
        "selected_candidate": candidate.model_dump(),
        "holdout_evaluated": True,
        "holdout": outcome,
        "buy_and_hold_comparison": baseline,
        "stress": scenarios,
        "uncertainty": bootstrap_interval(
            holdout, options.bootstrap_paths, options.bootstrap_block_length, options.seed
        ),
        "independent_verification": verification,
        "holdout_trace": [
            {
                "end_at": history.closes[t + 1].at,
                "signal": signals[t],
                "net_return": net[t],
                "turnover": turnover[t],
            }
            for t in range(holdout_start, n)
        ],
        "promotion_admissible": qualified,
    }, [
        "Research acceptance is not registry activation, execution authorization or evidence of future profitability.",
        "Stateless reports cannot enforce cross-run holdout blindness; persistent experiment admission must reject changed-protocol holdout reuse.",
        "No transforms are fit on evaluation data; one-period labels use explicit embargo gaps. Bootstrap/Sharpe assumptions and fixed-position shocks are descriptive.",
    ]
