"""Ed25519 reviewer approvals for the local paper research registry."""

from typing import Annotated, Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import Field, model_validator

from .boundary import Hash, Identifier, Model, Timestamp, canonical

DOMAIN = b"robust-strategy/paper-research-transition/v1\x00"
GENESIS = "0" * 64


class Reviewer(Model):
    principal: Identifier
    ed25519_public_key: Hash


class Review(Model):
    schema_version: Literal["paper-strategy-review-v1"]
    workspace_identity_sha256: Hash
    previous_review_sha256: Hash
    reviewer: Identifier
    action: Literal["PROMOTE", "ROLLBACK"]
    operation_key: Identifier | None
    stored_result_sha256: Hash | None
    issued_at: Timestamp
    expires_at: Timestamp
    signature: Annotated[str, Field(pattern=r"^[0-9a-f]{128}$")]

    @model_validator(mode="after")
    def target_is_coherent(self):
        if (self.operation_key is None) != (self.stored_result_sha256 is None):
            raise ValueError("Target operation key and result hash must appear together")
        if self.operation_key is None and self.action != "ROLLBACK":
            raise ValueError("Promotion requires a target")
        if not 0 < (self.expires_at - self.issued_at).total_seconds() <= 30 * 86400:
            raise ValueError("Review lifetime must be within thirty days")
        return self


def signing_message(body):
    return DOMAIN + canonical(body).encode()


def verified_review(raw, authority, workspace_identity):
    review = Review.model_validate(raw)
    if (
        authority is None
        or review.reviewer != authority.principal
        or review.workspace_identity_sha256 != workspace_identity
    ):
        raise ValueError("Reviewer or workspace binding mismatch")
    public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(authority.ed25519_public_key))
    try:
        public_key.verify(
            bytes.fromhex(review.signature),
            signing_message(review.model_dump(exclude={"signature"})),
        )
    except InvalidSignature as exc:
        raise ValueError("Invalid reviewer signature") from exc
    return review


def require_passing(result):
    data = result.get("data", {})
    if not (
        data.get("state") == "RESEARCH_ACCEPTED"
        and data.get("holdout_evaluated") is True
        and data.get("promotion_admissible") is True
        and data.get("independent_verification", {}).get("verified") is True
        and data.get("selected_candidate")
    ):
        raise ValueError("Passing independently checked stored result required")
