from datetime import UTC, datetime
from decimal import Decimal

import pytest

from robust_strategy.boundary import digest, execute


def calculate(sample, policy):
    for record in sample["records"]:
        record["payload_sha256"] = digest(record["payload"])
    return execute(sample, policy, "researcher", now=datetime(2026, 12, 5, 12, tzinfo=UTC))["data"]


def append_record(sample, policy, payload, source_id=None):
    identity = source_id or "extra-" + str(len(sample["records"]))
    at = payload.get("at", "2026-12-01T12:00:00Z")
    record = {
        "source_id": identity,
        "published_at": at,
        "captured_at": at,
        "rights": "synthetic",
        "archived_publication_proven": False,
        "payload_sha256": digest(payload),
        "payload": payload,
    }
    sample["records"].append(record)
    policy["permitted_sources"].append(identity)
    return record


def test_causal_selection_independent_oracle_and_all_trials(sample, policy):
    d = calculate(sample, policy)
    assert len(d["trials"]) == 2 and d["holdout_evaluated"]
    assert d["selected_candidate"]["mode"] == "trend"
    assert d["independent_verification"]["verified"]
    assert len(d["stress"]) == 4
    assert len(d["holdout_trace"]) == d["holdout"]["periods"]


def test_failed_validation_does_not_inspect_holdout_performance(sample, policy):
    sample["options"]["min_validation_net_return"] = "100"
    d = calculate(sample, policy)
    assert d["state"] == "REJECTED_VALIDATION" and not d["holdout_evaluated"]
    assert "holdout" not in d and not d["promotion_admissible"]


def test_holdout_change_cannot_change_validation_selection(sample, policy):
    before = calculate(sample, policy)
    start = before["split"]["holdout_start"]
    for i, c in enumerate(sample["records"][0]["payload"]["closes"][start:]):
        c["price"] = str(300 - i)
    after = calculate(sample, policy)
    assert before["selected_candidate"] == after["selected_candidate"]
    assert before["trials"] == after["trials"]
    assert before["holdout_sha256"] != after["holdout_sha256"]


def test_formatting_does_not_create_a_new_holdout_identity(sample, policy):
    before = calculate(sample, policy)
    for c in sample["records"][0]["payload"]["closes"]:
        c["price"] += "0" if "." in c["price"] else ".00"
    assert calculate(sample, policy)["holdout_sha256"] == before["holdout_sha256"]


@pytest.mark.parametrize(
    "change",
    [
        "late_bar",
        "duplicate_time",
        "future",
        "same_windows",
        "duplicate_candidate",
        "split_overlap",
        "warmup",
    ],
)
def test_leakage_and_ambiguous_protocol_rejected(sample, policy, change):
    if change == "late_bar":
        sample["records"][0]["payload"]["closes"][0]["available_at"] = "2026-12-01T12:00:00Z"
    elif change == "duplicate_time":
        sample["records"][0]["payload"]["closes"][1]["at"] = sample["records"][0]["payload"][
            "closes"
        ][0]["at"]
    elif change == "future":
        sample["records"][0]["payload"]["closes"][-1]["at"] = "2027-01-01T00:00:00Z"
    elif change == "same_windows":
        sample["options"]["candidates"][0]["fast"] = sample["options"]["candidates"][0]["slow"]
    elif change == "duplicate_candidate":
        sample["options"]["candidates"][1]["name"] = sample["options"]["candidates"][0]["name"]
    elif change == "split_overlap":
        sample["options"].update(train_fraction="0.7", validation_fraction="0.4")
    elif change == "warmup":
        sample["options"]["candidates"][0]["slow"] = 252
    with pytest.raises(ValueError):
        calculate(sample, policy)


def test_independent_verifier_catches_seeded_signal_and_fee_errors():
    from robust_strategy.verification import verify_trace

    with pytest.raises(ValueError):
        verify_trace(
            [Decimal(v) for v in ["100", "101", "102", "103"]],
            2,
            3,
            0,
            "trend",
            10,
            [1, 1, 1],
            [0, 0, 0],
        )


def test_holdout_failure_not_replaced_with_another_candidate(sample, policy):
    sample["options"]["min_holdout_net_return"] = "10"
    d = calculate(sample, policy)
    assert (
        d["state"] == "REJECTED_HOLDOUT"
        and d["holdout_evaluated"]
        and not d["promotion_admissible"]
    )


def test_historical_research_from_later_snapshot_requires_labeled_reconstruction(sample, policy):
    sample["knowledge_mode"] = "SYSTEM_KNOWN"
    with pytest.raises(ValueError):
        calculate(sample, policy)
    sample["knowledge_mode"] = "PUBLIC_HISTORY"
    sample["records"][0]["archived_publication_proven"] = False
    with pytest.raises(ValueError):
        calculate(sample, policy)
