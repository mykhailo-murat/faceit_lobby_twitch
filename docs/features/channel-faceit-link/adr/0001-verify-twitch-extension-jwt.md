---
status: Accepted
owner: "Tech Lead"
reviewers: ["Project owner"]
updated_at: "2026-12-19"
feature_size: "M"
ticket: ""
---

# 0001 — Verify Twitch extension JWT on each protected request

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** Project owner and Tech Lead

## Context

The extension configuration and viewer entries are browser surfaces. All private configuration operations, including lookup, require verified Twitch channel-owner authority. Twitch Extension Helper provides a signed authorization token containing role and channel claims.

## Decision drivers

- Spec AC-16 and AC-18 require owner-only configuration and channel isolation.
- Spec §6.1 requires a verified owner and protection of confidential credentials.
- Existing FastAPI EBS and static Twitch views support request-scoped authentication.

## Considered options

1. **Verify the Twitch JWT on every protected request.** Use the platform-issued token directly and a shared server-side verifier.
2. **Exchange a verified Twitch JWT for an application session.** Maintain application-specific session issuance, expiry and binding after verifying the platform token.

## Decision outcome

**Chosen:** Verify each protected request. The web client uses the current Extension Helper token from `onAuthorized`. The EBS restricts algorithm to HS256, verifies the signature using the base64-decoded extension secret, requires a valid expiry, nonempty opaque `channel_id`, and role `broadcaster`. Backend channel scope comes from that verified claim. A mismatched explicit channel ID is denied. The local automated test suite signs Twitch-shaped fixtures with a distinct test secret and exercises the same verifier. Local interactive fixtures are isolated to the local test environment. Hosted tests use real Twitch tokens.

## Consequences

**Positive**

- Authentication derives from Twitch's signed authority and requires no additional session store.
- Tests exercise the production authorization path with controlled credentials.

**Negative**

- Every protected request incurs signature validation and depends on current Twitch authorization.
- A usable platform token and verified EBS identity configuration are necessary for hosted testing.

**Neutral**

- Token and secret rotation are deployment responsibilities. The browser refreshes the in-memory token from Extension Helper.

## Links

- [Specification](../spec.md) AC-16, AC-18, §6.1
- [SAD](../sad.md) §4, §8
- [Related ADR](0003-sign-expiring-profile-previews.md)
- [Twitch Extension Helper and JWT reference](https://dev.twitch.tv/docs/extensions/reference/)
- [Twitch extension building guide](https://dev.twitch.tv/docs/extensions/building/)
