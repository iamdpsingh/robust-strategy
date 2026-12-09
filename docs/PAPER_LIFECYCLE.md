# Paper research strategy review

A passing holdout is a candidate for review. Activation requires a signed, time-limited Ed25519 approval from a separate reviewer. The workspace stores only their public key. The private reviewer key stays with the reviewer and can be kept on a separate machine. Keep both the reviewer and the workspace under trusted local ownership.

Before initializing a new workspace, add a `reviewer` object and the `strategy_transition` permission to the workspace policy. The object takes the independent reviewer `principal` and `ed25519_public_key`, a lowercase hex encoding of the 32-byte raw public key. The reviewer name must differ from the research principal. Existing workspaces retain their signed policy and can continue prior research commands. To enable this feature, initialize a new policy-bound workspace and repeat evaluation only on an independently approved unused holdout. Do not edit protected policy bytes or reuse a previously exposed holdout in a new workspace.

After a workspace run, get the current review cursor and export the candidate result for independent review:

```sh
uv run --locked robust-strategy-workspace --root .local/research strategy_status --principal researcher
uv run --locked robust-strategy-workspace --root .local/research export --principal researcher --operation-key experiment-01
```

The reviewer records a JSON object with these exact fields before signing:

| Field | Value |
|---|---|
| schema_version | paper-strategy-review-v1 |
| workspace_identity_sha256 | From strategy_status |
| previous_review_sha256 | From strategy_status |
| reviewer | The reviewer pinned in the workspace policy |
| action | PROMOTE or ROLLBACK |
| operation_key | Target run or null for deactivation |
| stored_result_sha256 | `robust_strategy.boundary.digest(exported_result)` or null for deactivation |
| issued_at | Review time in UTC ISO format with a Z suffix |
| expires_at | Later UTC expiry, at most 30 days after issue |

On the reviewer machine, load the installed package and have the key holder sign `robust_strategy.lifecycle.signing_message(body)` with their Ed25519 private key. Encode the 64-byte signature as lowercase hex and add it to the object as `signature`. For example, for a trusted local `Ed25519PrivateKey` object named `reviewer_key`, use `receipt = {**body, "signature": reviewer_key.sign(signing_message(body)).hex()}`. Transfer only the signed review. Do not import unknown executable model code or give the workspace access to the signing key.

Apply the review with:

```sh
uv run --locked robust-strategy-workspace --root .local/research strategy_apply --principal researcher --review review.json
```

The registry requires a retained, independently verified, passing research result with the reviewed digest. A signed rollback targets a previously promoted retained run, or deactivates the current selection with both target fields null. Every transition checks freshness and its previous review cursor inside the write transaction. Expired reviews and expired or purged results disappear from the active view. The signed audit history and selection cursor are part of workspace backups. Explicit rollback to an old workspace backup can restore an older cursor. Keep external checkpoints if detecting host-level rollback is required.

The output is paper research state. It grants no authority to place or transmit orders. Run `uv run --locked pytest tests/test_lifecycle.py` to exercise separate reviewer signatures, exact result and workspace binding, failed candidates, expiry, replay, promotion, signed rollback, and backup restore.
