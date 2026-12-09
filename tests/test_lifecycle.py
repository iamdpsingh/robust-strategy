import copy
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from robust_strategy.boundary import digest, serial
from robust_strategy.lifecycle import signing_message
from robust_strategy.workspace import Workspace, main

NOW = datetime(2026, 12, 5, 18, tzinfo=UTC)
ACTOR = "researcher"
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def registry(tmp_path):
    policy = json.loads((ROOT / "examples/workspace-policy.json").read_text())
    key = Ed25519PrivateKey.generate()
    policy["reviewer"] = {
        "principal": "reviewer",
        "ed25519_public_key": key.public_key().public_bytes_raw().hex(),
    }
    policy["permissions"].append("strategy_transition")
    time = [NOW]
    ws = Workspace.initialize(tmp_path / "registry", policy, clock=lambda: time[0])
    return ws, key, time


def run(ws, sample, name, instrument=None):
    raw = copy.deepcopy(sample)
    if instrument:
        record = raw["records"][0]
        record["payload"]["instrument"] = instrument
        record["payload_sha256"] = digest(record["payload"])
    return ws.run(raw, ACTOR, name)


def approval(ws, key, target, result, action="PROMOTE", when=NOW, **overrides):
    state = ws.strategy_status(ACTOR)
    body = {
        "schema_version": "paper-strategy-review-v1",
        "workspace_identity_sha256": state["workspace_identity_sha256"],
        "previous_review_sha256": state["previous_review_sha256"],
        "reviewer": "reviewer",
        "action": action,
        "operation_key": target,
        "stored_result_sha256": digest(result) if result is not None else None,
        "issued_at": serial(when),
        "expires_at": serial(when + timedelta(hours=1)),
        **overrides,
    }
    return {**body, "signature": key.sign(signing_message(body)).hex()}


def test_promotion_rollback_history_and_backup_restore(registry, sample, tmp_path):
    ws, key, _ = registry
    first = run(ws, sample, "first")
    second = run(ws, sample, "second", "OTHER")
    one = approval(ws, key, "first", first)
    ws.strategy_apply(ACTOR, one)
    assert ws.strategy_status(ACTOR)["active"]["operation_key"] == "first"
    backup = tmp_path / "backup"
    ws.backup(ACTOR, backup)
    ws.strategy_apply(ACTOR, approval(ws, key, "second", second))
    assert ws.strategy_status(ACTOR)["active"]["operation_key"] == "second"
    ws.strategy_apply(ACTOR, approval(ws, key, "first", first, action="ROLLBACK"))
    assert ws.strategy_status(ACTOR)["active"]["operation_key"] == "first"
    with pytest.raises(ValueError, match="previously consumed"):
        ws.strategy_apply(ACTOR, one)
    ws.strategy_apply(ACTOR, approval(ws, key, None, None, action="ROLLBACK"))
    assert ws.strategy_status(ACTOR)["active"] is None
    ws.restore(ACTOR, backup, acknowledge_rollback=True)
    assert ws.strategy_status(ACTOR)["active"]["operation_key"] == "first"


def test_rejects_bad_approval_and_failed_candidate(registry, sample):
    ws, key, time = registry
    stored = run(ws, sample, "good")
    result = approval(ws, key, "good", stored)
    for change, pattern in [
        ({"signature": "0" * 128}, "signature"),
        ({"workspace_identity_sha256": "0" * 64}, "binding"),
    ]:
        with pytest.raises(ValueError, match=pattern):
            ws.strategy_apply(ACTOR, {**result, **change})
    with pytest.raises(ValueError, match="permission"):
        ws.strategy_apply("ungranted", result)
    with pytest.raises(ValueError, match="does not match"):
        ws.strategy_apply(ACTOR, approval(ws, key, "good", {"forged": True}))
    edited = copy.deepcopy(sample)
    edited["options"]["min_validation_net_return"] = "100"
    rejected = run(ws, edited, "rejected", "REJECTED")
    with pytest.raises(ValueError, match="Passing"):
        ws.strategy_apply(ACTOR, approval(ws, key, "rejected", rejected))
    with pytest.raises(ValueError, match="Rollback"):
        ws.strategy_apply(ACTOR, approval(ws, key, None, None, action="ROLLBACK"))
    time[0] += timedelta(hours=2)
    with pytest.raises(ValueError, match="stale"):
        ws.strategy_apply(ACTOR, result)
    assert ws.strategy_status(ACTOR)["active"] is None


def test_cli_uses_pinned_reviewer_and_survives_restart(
    registry, sample, tmp_path, monkeypatch, capsys
):
    ws, key, _ = registry
    result = run(ws, sample, "qualified")
    now = datetime.now(UTC)
    review = approval(ws, key, "qualified", result, when=now)
    path = tmp_path / "review.json"
    path.write_text(json.dumps(review))
    prefix = ["workspace", "--root", str(ws.root)]
    monkeypatch.setattr(
        sys, "argv", prefix + ["strategy_apply", "--principal", ACTOR, "--review", str(path)]
    )
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["applied"]
    monkeypatch.setattr(sys, "argv", prefix + ["strategy_status", "--principal", ACTOR])
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["active"]["operation_key"] == "qualified"


def test_active_strategy_expires_and_self_review_is_denied(registry, sample, tmp_path):
    ws, key, time = registry
    result = run(ws, sample, "qualified")
    ws.strategy_apply(ACTOR, approval(ws, key, "qualified", result))
    time[0] += timedelta(hours=2)
    assert ws.strategy_status(ACTOR)["active"] is None
    policy = copy.deepcopy(ws.policy_raw)
    policy["reviewer"]["principal"] = ACTOR
    with pytest.raises(ValueError, match="Independent"):
        Workspace.initialize(tmp_path / "self-review", policy)
