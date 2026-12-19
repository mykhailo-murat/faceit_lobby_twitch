---
status: Accepted
owner: "Tech Lead"
reviewers: ["Project owner"]
updated_at: "2026-12-19"
feature_size: "M"
ticket: ""
---

# 0003 — Sign expiring profile previews

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** Project owner and Tech Lead

## Context

An eligible profile preview is shown before explicit confirmation. The EBS must bind confirmation to the exact resolved FACEIT Player ID and prevent a client from fabricating a proof of prior eligible selection. A broadcaster can legitimately select any public eligible FACEIT profile.

## Decision drivers

- Spec AC-04, AC-04b, AC-06, AC-06b and AC-09 require explicit current selection, ID revalidation, invalidation and confirmed metadata changes.
- Spec §6.1 requires protection against unintended selection and credentials disclosure.
- The MVP uses a static browser view and a single backend.

## Considered options

1. **Signed expiring proof.** Issue a channel-bound, integrity-protected proof for a verified eligible Player ID and validate it during confirmation.
2. **Server-side pending selection record.** Persist a temporary draft keyed to the channel and configuration session, then retrieve it during confirmation.

## Decision outcome

**Chosen:** Signed expiring proof, valid for ten minutes. Use a separate server-only signing secret and explicit token purpose, with signature, expiry, verified channel scope and selected Player ID. The browser retains only the current proof in memory, clears it on nickname edits, new searches, cancellation or expiry, and ignores superseded lookup responses. The EBS verifies the proof before contacting FACEIT by Player ID and checks identity and CS2 eligibility again. Only successful revalidation produces a durable link.

## Consequences

**Positive**

- No pending selection storage or cleanup job is required.
- The authenticated caller cannot fabricate the signed channel and Player ID binding.
- Revalidation uses current provider data at confirmation.

**Negative**

- A copy of an unexpired proof may be replayed by the same verified owner until expiration. The Project owner explicitly accepted this MVP trade-off during design review. UI invalidation governs normal selection flow and the EBS revalidates every confirmation.
- The proof signing key needs secure provisioning and rotation.

**Neutral**

- Security review checks forged, altered, expired and wrong-channel proofs. Expired selections require a fresh successful search.

## Links

- [Specification](../spec.md) AC-04, AC-04b, AC-06, AC-06b, AC-09
- [SAD](../sad.md) §4, §6, §8
- [Related ADR](0001-verify-twitch-extension-jwt.md)
