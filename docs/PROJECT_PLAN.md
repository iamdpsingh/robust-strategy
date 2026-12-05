# QSP-03 - Robust Strategy

Status: CONFIRMED project direction, 2026-12-05. Implementation: IN_PROGRESS; see RUNTIME.md and FINTECH_ACCEPTANCE.md for the adopted scope. Detailed algorithms, deployment and interfaces below are requirements/proposals to adopt through authorized implementation, not evidence that they exist.

## Purpose and full standalone behavior

Build an independent strategy research and validation product that develops reproducible trading hypotheses and measures robustness instead of promising profitability.

Begin with a transparent deterministic baseline strategy and a separate independently implemented verifier. Add causal walk-forward validation, parameter stability and perturbation tests, explicit purging/embargo where label overlap requires them, and controlled model research only with frozen protocols. The backtesting engine is an optional versioned consumer/producer, not an absolute-path import or a required sibling database.

## Inputs

Point-in-time universes/features, immutable train/validation/untouched evaluation snapshots; falsifiable hypothesis/specification; signal/decision/execution lags; position sizing and risk constraints; costs/fees/financing; explicit search space, seeds and complete trial registry.

## Outputs and ownership

Versioned strategy artifacts and explanations, independent signal/order/accounting audits, walk-forward/regime/stress/cost-sensitivity evaluations, baseline comparisons with uncertainty, accepted/rejected candidate records and reproducible research reports.

Own the project's state and release lifecycle here. Related original component responsibilities: 33, 34, 35, 36, 37, 38, 39, 47, 49, 65, 67. These mappings are reuse opportunities and traceability, not verified runtime dependencies. Inspect actual source pins/exports/tests before choosing reuse/adapt/extend/refactor/replace. New independent capability must satisfy this project's scope; existing upstream limitations are tracked gaps. Maintain neutral identities and optional consumer adapters; do not duplicate or mutate another project's canonical ledger/model registry without an adopted ownership/migration decision.

## Failure and control behavior

Reject leakage, undeclared/overlapping evaluation, reused holdouts, omitted failed trials, unsupported causal claims, unrealistic zero costs and unqualified promotions. Exhausted research budgets or stale risk/approval state block admission. Adaptive/AI suggestions cannot approve themselves or grant live trading.

Money uses exact decimal strings across boundaries or explicitly contracted integer ticks/minor units internally. Scientific calculations declare independent reference tolerances and rounding/error behavior. Preserve aware UTC event/publication/capture/effective/revision times and explicit exchange/display zones. Apply authorization, data rights and cutoff filtering before retrieval, calculations, caches and model context. No unknown permission/integrity/stale-risk state grants action authority. Default to offline research/simulation; actual live activity requires separate operator authorization and qualification.

## Observable acceptance

1. Freeze the specification/data/selection protocol before held-out evaluation and retain every trial, including null/negative results.
2. An independent verifier catches seeded look-ahead, off-by-one signal timing, sizing, fee and accounting defects without calling the strategy implementation.
3. Report degradation under costs, latency, missingness, parameter changes and market regimes; compare conventional baselines with declared uncertainty.
4. Only independently reviewed, versioned passing evidence permits a paper-research lifecycle transition; failed/stale evidence and rollback are enforced deterministically.

Also require independent installation/use, an appropriate usable research/report surface, versioned schemas and compatibility/migration fixtures, reproducible environment/data/code/model manifests, original offline fixtures and deterministic clocks, functional/failure/permission/temporal/recovery tests, predeclared empirical qualification where applicable, and measured workload-specific performance/cost limits. Security, privacy, rights, retention, observability, backup/restore and release/rollback procedures require real evidence before production readiness.

## First bounded task

Write one falsifiable baseline strategy specification and an independent signal/accounting oracle, then create causal fixtures that fail on seeded leakage and cost errors.

Read the relevant central source/card/contracts and inspect actual examples/tests. Write inputs, outputs, files, assumptions, failure semantics, independent acceptance cases, source SHA and exact check commands before implementing. Record evidence, preserve failed candidates/checks and leave one next actionable task. Do not invent test counts or reduce full scope to this first task.
