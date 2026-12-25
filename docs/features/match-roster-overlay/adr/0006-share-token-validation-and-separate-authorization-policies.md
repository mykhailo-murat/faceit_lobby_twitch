---
status: Accepted
owner: "Tech Lead"
reviewers: ["Tech Lead", "Security Lead"]
updated_at: "2026-12-20"
feature_size: "M"
ticket: "match-roster-overlay"
---

# 0006 — Share token validation and separate authorization policies

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Project owner and Tech Lead
## Context

Existing `channels/authorization.py:TwitchAuthorization.verify` validates signed HS256 JWTs and requires `broadcaster` role for private channel configuration. Roster data is available to ordinary viewers including anonymous and unlinked sessions with valid Twitch-signed context. FACEIT notifications have an independent authentication boundary demonstrated in the webhook probe.

## Decision drivers

- Spec AC-09 and §6.1 require channel-scoped roster reads, protection against unauthorized mutations and no viewer identity-link requirement.
- Spec AC-10 protects current state against forged or malformed notifications.
- Existing owner-only configuration contract and signed Twitch authorization precedent must remain compatible.

## Considered options

1. **Share verified Twitch claims and separate action policies.** Extract generic signature/expiry/channel/role validation, retain owner-only policy and introduce a read-only policy for viewer contexts. Verify FACEIT independently.
2. **Implement separate complete Twitch token verifiers for configuration and roster.** Isolates code paths but duplicates sensitive validation and increases divergence risk. FACEIT still needs a distinct secret.

## Decision outcome

**Chosen:** Option 1, confirmed by the project owner. Reuse the current base64-decoded Twitch secret and HS256 verification, exp and channel validation in one shared verifier. Keep the existing `TwitchAuthorization.verify`/owner-channel contract owner-only. A separate roster-read policy accepts signed `viewer`, `moderator` or `broadcaster` roles scoped to the token's own `channel_id`. Reject missing/invalid/expired claims, `external` or unknown roles and mismatched requested channel; do not grant configuration permissions to the read roles. Derive persistence scope from verified claims. No identity linking or durable viewer ID is needed. Exclude private profile proof data and any third-party credentials from roster responses.

FACEIT callbacks authenticate with an independent high-entropy server-side secret provisioned through configuration and the `X-Faceit-Webhook-Token` header configured in App Studio, using constant-time comparison before parsing or storage. Fail closed if the secret is unavailable or shares another signing credential. No token in URL, client bundle or log. HTTPS/CORS exact approved Twitch origins apply to viewer requests; webhook authentication does not rely on browser CORS. Apply bounded body/input validation and minimal normalized event storage (ADR 0003). Use independent initialization for authorization, provider transport, channel proof and match webhook configuration so a missing feature-specific secret disables that capability safely without widening another. If match-provider configuration is missing, report roster unavailability and do not publish indefinitely stale data.

Move the frontend Helper subscription and compatible claim-decoding utilities to a shared module with the previous config interface preserved. Browser claims guide presentation only. Keep tokens in memory, replace on Helper refresh, verify each service read, and cancel work or hide on invalidated context. Map match-specific auth and provider failures without leaking channel configuration or weakening existing owner endpoint error conventions.

## Consequences

- **Positive** — One signature validation implementation, least-privilege per-action authorization, compatible configuration behavior, and independently revocable webhook secret.
- **Negative** — Requires refactoring shared authorization and error wiring; regression test old owner restrictions and exercise all supported viewer roles and failure cases. Static callback secret requires secure provisioning and rotation coordination.
- **Neutral** — The proof signing and FACEIT data-service credentials remain independent. Hosted authorization and callback validation remain acceptance and security review items.

## Links

- [Spec AC-09–10 and §6.1](../spec.md#61-security--privacy) · [SAD §4, §8](../sad.md#4-solution-strategy)
- [Existing Twitch JWT ADR](../../channel-faceit-link/adr/0001-verify-twitch-extension-jwt.md) · [Twitch JWT reference](https://dev.twitch.tv/docs/extensions/reference/#jwt-schema) · [FACEIT Webhooks](https://docs.faceit.com/docs/webhooks/#callback)
