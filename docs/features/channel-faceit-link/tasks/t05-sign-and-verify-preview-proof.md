---
id: T5
title: "Issue and verify expiring channel-bound profile proofs"
layer: "app"
deps: ["T4"]
blocks: ["T8"]
acs: ["AC-06","AC-06b","AC-04b"]
files_hint: ["backend/app/channels/selection.py","backend/tests/test_channel_selection.py"]
owner: "Backend Lead"
estimate: "4h"
context_budget: "S"
status: "done"
step: "COMMIT"
---

# T5 — Issue and verify expiring channel-bound profile proofs

## Place in the sequence

- **Blocked by:** T4 — Verify Twitch extension owner JWT and derive channel scope.
- **Blocks:** T8 — Orchestrate nickname lookup and eligible preview issuance.
- **Wave:** 2.
- **Lane:** Own lane; can run in parallel with independent tasks.

## Why (user story)

> **As a** Broadcaster
> **I want** to explicitly confirm the resolved FACEIT profile
> **So that** my Twitch channel has a saved player association for future match tracking.
— `spec.md §4, US-02, verbatim` · full text: [spec.md](../spec.md)

The proof codec binds a previously shown eligible identity to the authorized channel and an explicit expiry.

## Inlined context

> The agreed approach is a nickname lookup with a profile preview followed by explicit confirmation. Each Twitch channel can have one saved FACEIT profile, and the same profile may be linked to multiple channels independently. A broadcaster can replace or unlink the profile later. A valid profile can be saved during testing regardless of its match-event enrollment, and the configuration presents the same general enrollment prerequisite for every linked profile.
— `spec.md §1, agreed approach, verbatim` · full text: [spec.md](../spec.md)

> selection.py                      signed profile preview proof
— `sad.md §5, module responsibilities, abridged` · full text: [sad.md](../sad.md)

> - Unintended FACEIT profile selection — display the resolved profile and require explicit confirmation of its identity.
— `spec.md §6.1, Unintended FACEIT profile selection, verbatim` · full text: [spec.md](../spec.md)

> | Preview integrity | Issue signed, purpose-specific, channel-bound proof for an eligible Profile preview. Proof contains selected Player ID and expiry of ten minutes. Verify signature, purpose, expiry and scope, then revalidate exact ID and CS2 eligibility. Use a separate server-only preview secret. | ADR 0003 |
— `sad.md §8, Preview integrity, verbatim` · full text: [sad.md](../sad.md)

> | Preview lifecycle | Component-local current selection and request generation prevent stale responses or obsolete proofs from becoming confirmable after input change, new search, cancel or proof expiry. A retained copy of a valid proof remains usable by that verified owner until expiry. Every use requires fresh provider verification. | ADR 0003, UX US-02 |
— `sad.md §8, Preview lifecycle, verbatim` · full text: [sad.md](../sad.md)

> **Chosen:** Signed expiring proof, valid for ten minutes. Use a separate server-only signing secret and explicit token purpose, with signature, expiry, verified channel scope and selected Player ID. The browser retains only the current proof in memory, clears it on nickname edits, new searches, cancellation or expiry, and ignores superseded lookup responses. The EBS verifies the proof before contacting FACEIT by Player ID and checks identity and CS2 eligibility again. Only successful revalidation produces a durable link.
— `adr/0003-sign-expiring-profile-previews.md §Decision outcome, ADR 0003, verbatim` · full text: [0003-sign-expiring-profile-previews.md](../adr/0003-sign-expiring-profile-previews.md)

**Fallback:** if a slice is insufficient or contradicts the code, read its full named artifact and follow it. The upstream artifact is authoritative.

## Data delta

No DB changes.

## API contract

Internal — no API surface.

## Acceptance criteria

### AC-06 — domain invariant

> **Given** a Broadcaster has yet to confirm an eligible profile selection
> **When** the Broadcaster attempts to establish a channel link
> **Then** the system requires the resolved profile to be confirmed first and retains the current link state.
— `spec.md §5, AC-06, verbatim` · full text: [spec.md](../spec.md)

### AC-06b — domain invariant

> **Given** a Broadcaster has a successful profile preview
> **When** the Broadcaster changes the nickname input, starts a new search, cancels the selection, or its confirmation proof expires
> **Then** the configuration UI invalidates the previous preview and requires a new successful lookup before the player can be confirmed. The saved link remains effective. The server verifies a signed, channel-bound preview proof and revalidates the exact Player ID and CS2 eligibility on every confirmation. A proof retained outside the normal UI by the authorized owner can be reused within its ten-minute validity.
— `spec.md §5, AC-06b, verbatim` · full text: [spec.md](../spec.md)

### AC-04b — error

> **Given** a Broadcaster confirms a previously eligible profile selection
> **When** the confirmation-time check cannot verify the same FACEIT Player ID or its CS2 eligibility
> **Then** the system blocks the save, identifies the applicable reason, provides a correction or retry path, and retains the existing link state.
— `spec.md §5, AC-04b, verbatim` · full text: [spec.md](../spec.md)

## Checklist

- [ ] Implement signed purpose-specific preview proof with separate server-only secret, verified channel ID, exact FACEIT Player ID and ten-minute expiration. Return the absolute expiration instant for the UI.
- [ ] Validate signature, purpose, expiry, channel scope and expected Player ID; distinguish invalid proof versus expiry. Keep raw proof in memory only and never log it.
- [ ] Test legitimate issuance/verification, modified payload/signature, wrong purpose/key/channel/ID, expired proof and valid same-channel repeat within TTL. Provider revalidation is a caller responsibility in T9.

## Edge cases

| Case | Behaviour |
|---|---|
| Expired proof | Reject and require fresh lookup. |
| Wrong channel or Player ID | Reject before provider access. |
| Retained unexpired proof reused by same owner | May be verified again; every actual confirmation still revalidates through T9. |

## Definition of Done

- [ ] Proof unit tests pass for valid ten-minute proof and every invalid, expired or mismatched case, using a separate key.
- [ ] Focused tests introduced for the behavior in this task pass through normal entry points or the relevant unit boundary.
- [ ] All inlined hard rules continue to hold.
- [ ] Applicable project build, lint and test gates are green.
