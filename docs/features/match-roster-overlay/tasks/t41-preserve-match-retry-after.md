---
id: "T41"
title: "Preserve Retry-After across failed match verification responses"
layer: "domain"
deps: ["T23", "T38"]
blocks: []
acs: ["AC-01b", "AC-12b"]
files_hint: ["backend/app/integrations/faceit/client.py", "backend/app/integrations/faceit/match_details.py", "backend/tests/test_match_details.py", "backend/tests/test_match_scheduler.py", "docs/features/match-roster-overlay/verification.md"]
owner: "Backend Lead"
estimate: "3h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T41 — Preserve Retry-After across failed match verification responses

## Place in the sequence

- **Blocked by:** T23 and T38.
- **Blocks:** independent re-review and release gate.

## Why (user story)

[Review R21](../_review/review-2026-12-25-r3.md) found that a failed match check can retry before FACEIT permits it. Viewers need reliable recovery after temporary provider failures, including when the response body is unusable.

## Inlined context

[T23](t23-honor-provider-retry-after.md) covers unsuccessful HTTP statuses. For HTTP 200, the client reads Retry-After before streaming the body. The interval can be lost when reading, decoding or parsing fails, or when normalization returns an unsuccessful result. Preserve the validated interval on every failed match verification once the header is available. Retain the existing transport limits, configuration behavior and outcome classification.

## Data delta

Reuse the existing MatchDetails.retry_after field and provider admission policy.

## API contract

[ADR 0005](../adr/0005-schedule-bounded-match-verification-in-ebs.md) and [events](../contracts/events.md) require the upstream interval as a minimum cooldown. Keep the local retry schedule, grace deadline and signed roster API contract intact.

## Acceptance criteria

### AC-01b

> **Given** a match lifecycle notification has identified a candidate match, but FACEIT still reports preparations, its verification is temporarily unavailable, or its details are incomplete
>
> **When** a subsequent verification can be attempted within the defined retry budget
>
> **Then** the extension automatically rechecks the known match until FACEIT confirms gameplay and complete eligible details, a terminal outcome is confirmed, or the defined observation window or failure retry budget is exhausted. A successful confirmation that the match is still preparing is an ordinary pre-game state, with no temporary-unavailability status. Once the match becomes eligible, the corresponding desktop team icons or mobile team selectors are available. If required information remains unavailable or incomplete after the failure retry budget is exhausted, the unconfirmed roster remains hidden and temporary unavailability is reported; a later relevant notification may trigger another verification attempt. This does not require discovery of a match whose notifications were never received.

— `spec.md §5, AC-01b, verbatim` · [source](../spec.md)

### AC-12b

> **Given** a current roster has already been confirmed and its channel association is still valid
>
> **When** a verification attempt cannot confirm the existing match because FACEIT is temporarily unavailable
>
> **Then** the last confirmed roster remains available for at most 60 seconds from the first unsuccessful attempt in the current interruption, with temporary unavailability indicated in the extension status. Repeated unsuccessful attempts do not extend this interval. If FACEIT confirms the current eligible roster again within the interval, regular display resumes. Otherwise all desktop team icons and open panels and mobile team selectors and open lists disappear at the deadline and become available again only after eligible current match data has been confirmed. A confirmed terminal notification, link change, superseding match or contradictory newer roster invalidates the previous roster without waiting for the deadline.

— `spec.md §5, AC-12b, verbatim` · [source](../spec.md)

## Verification

- [x] Reproduce R21 with HTTP 200 and Retry-After: 60 for malformed JSON, oversized bodies, invalid shapes and unsuccessful normalized match details. Cover failures during streaming or decoding after headers arrive.
- [x] Exercise the real client and scheduler with a controlled clock. For completion at 100 ms, verify work stays due at 5100 ms, no provider call starts at 5100 or 60099 ms, and the next call can start at 60100 ms.
- [x] Check missing and invalid headers, existing HTTP error handling, valid match responses and configuration calls.
- [x] Run the backend suite, lint and diff check. Record evidence in verification.md.

## Definition of Done

- [x] Failed match verification retains valid upstream Retry-After through body processing and parsing. The scheduler keeps due work pending until the provider cooldown expires.
- [x] Complete verification and submit for independent review.
