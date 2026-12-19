---
status: Accepted
owner: "Tech Lead"
reviewers: ["Project owner"]
updated_at: "2026-12-19"
feature_size: "M"
ticket: ""
---

# 0004 — Bound asynchronous FACEIT verification

- **Status:** Accepted
- **Date:** 2026-12-19
- **Deciders:** Project owner and Tech Lead

## Context

The diagnostic probes already resolve public identities but production handling needs an explicit total deadline and actionable errors. The EBS uses synchronous SQLAlchemy persistence and serves independent channels concurrently.

## Decision drivers

- Spec §6 requires FACEIT verification timeout ≤ 10 s and ≥ 10 concurrent channel operations.
- Spec §6 separates provider time from p95 ≤ 500 ms configuration-operation latency.
- Spec AC-02b and AC-04b require actionable upstream failure and preserve the saved association.

## Considered options

1. **Asynchronous provider adapter with synchronous DB offload.** Use a lifespan-managed asynchronous HTTP client with a total cancellation deadline and run short synchronous repository work in a worker thread.
2. **Synchronous handlers and HTTP client.** Use bounded synchronous calls and explicit deadline control while each request occupies a worker thread.

## Decision outcome

**Chosen:** Asynchronous provider adapter. Add a lifespan-managed async HTTP client (HTTPX) under the existing FACEIT integration boundary. Wrap the complete awaited verification request, response consumption and validation in an overall ten-second deadline, with appropriately bounded transport timeouts, bounded response size and no automatic provider retries. Use the Data API exact nickname lookup and lookup by Player ID. Validate response identity, public link and CS2 game information, distinguishing confirmed absence, rejected nickname, temporary errors and throttling. Execute short SQLite repository calls in a worker thread with sessions created and closed there, after verification. The detailed dependency pin and adapter interfaces follow during implementation planning.

## Consequences

**Positive**

- Provider wait does not occupy a database session or block the event loop.
- Concurrent channels can progress independently while a provider response is pending.
- The overall deadline and local operation duration can be measured separately.

**Negative**

- The feature adds an asynchronous HTTP client dependency and explicit async-to-sync repository boundary.
- Cancellation, response limits and error classification require controlled provider tests.

**Neutral**

- The diagnostic probe remains separate. Shared production client lifetime is managed by the FastAPI application factory.

## Links

- [Specification](../spec.md) AC-02b, AC-04b, §6
- [SAD](../sad.md) §4, §6–§8
- [Related ADR](0005-limit-verification-per-channel-in-memory.md)
- [FACEIT Data API](https://docs.faceit.com/api/data/)
- [HTTPX async support](https://www.python-httpx.org/async/)
