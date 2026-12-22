---
id: "T22"
title: "Record sanitized webhook rejection reasons and admission counts"
layer: "ports"
deps: ["T29"]
blocks: ["T28"]
acs: ["AC-10"]
files_hint: ["backend/app/matches/routes.py", "backend/app/matches/errors.py", "backend/tests/test_match_webhook_api.py", "backend/app/main.py"]
owner: "Backend Lead"
estimate: "3h"
context_budget: "M"
status: "done"
step: "COMMIT"
---

# T22 — Record sanitized webhook rejection reasons and admission counts

## Place in the sequence

- Blocked by: T29.
- Blocks: T28.

## Why (user story)

Approved finding [R2](../_review/review-2026-12-22.md) from the independent review.

Production webhook rejection paths serialize errors without recording their operational reasons or overload counts. Successful intake discards accepted/duplicate disposition. Existing tests only assert HTTP/store outcomes.

## Inlined context

`backend/app/matches/routes.py:30-62`; `backend/app/matches/errors.py:21-27`; `backend/tests/test_match_webhook_api.py:32-64`; `spec.md:215`; `sad.md:888-890`; ADR 0007 §Decision outcome.

Record normalized rejection, authentication failure, overload and accepted/duplicate dispositions with safe structured logs or operational counters. Do not log raw bodies, tokens or credentials. Assert reason records and rejection counts.

Use the existing module boundaries, accepted ADRs, and shared components/tokens. Re-read the cited source artifact where more detail or a contract change is needed.

## Data delta

No planned DB changes.

## API contract

Preserve the accepted OpenAPI and events contracts; implement the cited behavior through the normal entry points.

## Acceptance criteria

### AC-10

> **Given** a purported match lifecycle notification is malformed or its source cannot be authenticated
>
> **When** it attempts to alter a linked profile's current match
>
> **Then** the extension rejects the notification, records the reason for operational investigation and preserves the existing verified match state.

— `spec.md §5, AC-10, verbatim` · [source](../spec.md)

## Checklist

- [ ] Record normalized rejection, authentication failure, overload and accepted/duplicate dispositions with safe structured logs or operational counters. Do not log raw bodies, tokens or credentials. Assert reason records and rejection counts.
- [ ] Reproduce the issue through its normal entry point, then make the regression test pass.
- [ ] Run the relevant repository tests, lint and build gates.

## Edge cases

Production webhook rejection paths serialize errors without recording their operational reasons or overload counts. Successful intake discards accepted/duplicate disposition. Existing tests only assert HTTP/store outcomes.

## Definition of Done

- [ ] Forged, malformed, oversized and throttled webhook requests produce sanitized operational reason records; accepted/duplicate dispositions are recorded, overload counts are available, and no rejected request mutates verified state or leaks secrets.
- [ ] Focused and applicable full regression gates are green.
