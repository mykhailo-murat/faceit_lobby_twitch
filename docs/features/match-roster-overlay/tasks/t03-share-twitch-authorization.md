---
id: "T3"
title: "Share backend Twitch claim validation and keep action-specific policies"
layer: "domain"
deps: []
blocks: ["T10", "T13"]
acs: ["AC-09"]
files_hint: ["backend/app/shared/authorization.py", "backend/app/shared/__init__.py", "backend/app/channels/authorization.py", "backend/tests/test_channel_authorization.py", "backend/tests/test_roster_authorization.py"]
owner: "Security Lead"
estimate: "5h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T3 — Share backend Twitch claim validation and keep action-specific policies

## Place in the sequence

- **Blocked by:** —.
- **Blocks:** T10 — Wire lifespan scheduler and independently configured match capabilities, T13 — Serve the authorized roster read and publish match API schemas.
- **Wave:** 1 (dependency depth, shared-file lanes serialize overlapping changes).
- **Lane:** Own lane. No shared planned files with other tasks..

## Why (user story)

> **As a** Viewer
>
> **I want** the overlay to present confirmed match data associated with the Twitch channel I am watching
>
> **So that** other channels, incomplete rosters and untrusted notifications cannot mislead me.
— `spec.md §4, US-07, verbatim` · full text: [spec.md](../spec.md)

Allow a valid viewer, moderator or broadcaster to read only their signed channel while retaining the established broadcaster-only configuration contract.

## Inlined context

> The approach is to discover matches automatically from verified FACEIT match lifecycle notifications, associate a confirmed match with the channel link by FACEIT Player ID, and make the two complete teams accessible in the Twitch player from game start until match completion or cancellation. The desktop view contains a left and a right team icon. Hovering an icon reveals its team panel from the corresponding edge. The mobile Twitch extension view offers two team selectors that reveal the five corresponding players on tap. Viewers share the match data for a channel and interact independently on either surface.
— `spec.md §1, committed approach, abridged` · full text: [spec.md](../spec.md)

> app/channels/                       Existing link, owner route and repository; retain schema and semantics
> app/shared/authorization.py         Planned common JWT claims checks with role/action policies, retaining channel wrapper
— `sad.md §5, module boundary and collaborators, abridged` · full text: [sad.md](../sad.md)

> | Roster accuracy and isolation | 100% of the planned acceptance cases satisfy roster eligibility, channel isolation and terminal-state invariants | Assert two groups of five distinct player identities, FACEIT team order, linked-player highlight, correct channel, and no resurrection of ended matches |
— `spec.md §6, relevant measured quality targets, abridged` · full text: [spec.md](../spec.md)

> - **AuthZ/AuthN impact** — Read current roster state only in the authenticated Twitch channel context of the viewer or broadcaster. Accept match lifecycle notifications only from the configured authenticated FACEIT event source. Existing owner-only channel-link permissions continue to govern configuration.
>   - Cross-channel read or mutation — deny attempts outside the authorized channel or role.
>   - Forged, malformed or replayed notifications — reject unauthenticated or malformed notifications and make repeated or outdated legitimate notifications harmless.
— `spec.md §6.1, authentication, authorization and credential constraints, abridged` · full text: [spec.md](../spec.md)

> S->>S: Verify token signature, expiry, role and channel scope
> alt Missing, invalid, expired or mismatched authorization
> else Valid authorized roster-read role
— `sad.md §6, US-03/07 — Read the authorized current snapshot, abridged` · full text: [sad.md](../sad.md)

> U->>V: Attempt cross-channel roster read or unauthorized mutation
> S->>S: Verify scope and action-specific role policy
— `sad.md §6, US-07 — Reject untrusted input and invalidate contradictory rosters, abridged` · full text: [sad.md](../sad.md)

> **Chosen:** Option 1, confirmed by the project owner. Reuse the current base64-decoded Twitch secret and HS256 verification, exp and channel validation in one shared verifier. Keep the existing `TwitchAuthorization.verify`/owner-channel contract owner-only. A separate roster-read policy accepts signed `viewer`, `moderator` or `broadcaster` roles scoped to the token's own `channel_id`. Reject missing/invalid/expired claims, `external` or unknown roles and mismatched requested channel; do not grant configuration permissions to the read roles. Derive persistence scope from verified claims. No identity linking or durable viewer ID is needed. Exclude private profile proof data and any third-party credentials from roster responses.
— `adr/0006-share-token-validation-and-separate-authorization-policies.md §Decision outcome, ADR 0006, abridged` · full text: [0006-share-token-validation-and-separate-authorization-policies.md](../adr/0006-share-token-validation-and-separate-authorization-policies.md)

> | Shared authorization refactor widens private access or emits credential material | High | Preserve owner-only route interface and tests; separate roster role policy and webhook credential, deny forged scopes/roles before access, redact logs, conduct required security review before feature acceptance. | Security Lead |
— `sad.md §11, risk/mitigation hard rules, abridged` · full text: [sad.md](../sad.md)

**Fallback:** If an inlined slice is insufficient, ambiguous or contradicts the current code, read the full named artifact. The upstream text and verified repository behavior are authoritative. Do not invent missing requirements.

## Data delta

No DB changes.

## API contract

- `GET /api/v1/channels/{channel_id}/match-roster` (`getChannelRoster`). Path channel_id must equal the signed channel. JWT bearer, viewer/moderator/broadcaster in own channel. Read-only, no-store.
- Authorization and admission outcomes: `401` `matches.invalid_token` (Cache-Control, WWW-Authenticate), `403` `matches.access_denied` (Cache-Control), `503` `matches.authorization_unavailable` (Cache-Control).
— `contracts/openapi.yaml §paths/components, operationId getChannelRoster, abridged` · full text: [openapi.yaml](../contracts/openapi.yaml)

## Acceptance criteria

### AC-09 — authorization

> **Given** a Viewer is authorized for one Twitch channel
>
> **When** the Viewer attempts to read roster state through a different channel identity or change a channel's match or link state
>
> **Then** the action is denied, the other channel's state is protected, and neither channel's saved state changes. Public FACEIT profile information remains independently accessible from FACEIT.
— `spec.md §5, AC-09, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Extract HS256 signature, expiry and nonempty signed channel validation into a single shared verifier in app/shared/authorization.py. Retain opaque exact signed channel comparison and existing invalid-token/denied distinctions.
- [ ] Keep TwitchAuthorization.verify as an owner-only compatibility wrapper and add a read policy for viewer, moderator and broadcaster. External/unknown roles and mismatched requested channel are denied before resource access.
- [ ] Test valid anonymous/unlinked viewer contexts, moderator and owner, tampered/expired/missing token, wrong role/channel and invalid configuration. Run existing channel authorization regression tests.

## Edge cases

| Case | Behaviour |
|---|---|
| Signed viewer or moderator | Roster read is permitted for the signed channel, owner mutations still denied. |
| Other channel path with valid token | Deny before protected store or quota access. |
| Missing/invalid JWT or secret | Fail closed and do not infer authorization from browser claims. |

## Definition of Done

- [ ] New read-policy and existing owner-policy tests pass for all signed/invalid roles and cross-channel boundaries without broadening configuration access.
- [ ] Focused tests for the task's normal entry point or unit boundary are passing.
- [ ] All relevant inlined hard rules are respected.
- [ ] Applicable repository build, lint and test gates are green.
