---
status: PASS
owner: "Backend Lead"
updated_at: "2026-12-19"
feature_size: "M"
route: standard
---

# API sync report — channel-faceit-link

## Scope and approved API decisions

The contract was derived from the [data model](../data-model.md), [SAD §6](../sad.md#6-runtime-view), [specification](../spec.md), [UX flows](../ux-flows.md), both glossaries and the accepted feature ADRs. All upstream inputs exist. The declared surfaces are backend-service and web-frontend. The resulting interface is HTTP/OpenAPI 3.1.

| Method | Resource | Operation |
|---|---|---|
| POST | `/api/v1/channels/{channel_id}/faceit-link/preview` | `previewFaceitProfile` |
| GET | `/api/v1/channels/{channel_id}/faceit-link` | `getChannelLink` |
| PUT | `/api/v1/channels/{channel_id}/faceit-link` | `confirmChannelLink` |
| DELETE | `/api/v1/channels/{channel_id}/faceit-link?expected_player_id=...` | `unlinkChannelLink` |

The Project owner approved the API v1 resource shape with an explicit channel path scope, the existing FastAPI `detail` convention with structured `code` and `message`, plus `details.current_link` in the stale unlink response.

The scaffold's existing channels router has prefix `/channels` and contains no feature operations. Use the API v1 prefix when mounting these new routes. The existing health endpoint remains outside the feature contract. Each protected operation verifies the current EBS JWT and matches the signed channel ID to the path. Repository scope is the verified claim. The service key and preview signing secret remain server-side. The documented hosted server address is an illustrative placeholder to be replaced with the configured HTTPS EBS host.

The lookup operation and confirmation consume one provider verification reservation apiece under ADR 0005. The Project owner confirmed the existing local rolling limit of ten outbound verification requests per minute per channel for the controlled MVP. The [FACEIT Data API reference](https://docs.faceit.com/api/data/) documents 429 responses for nickname and Player ID lookup, but supplies no numeric credential-wide quota for these operations. Both local and upstream throttling produce 429 with distinct machine codes and actionable retry guidance. Local throttling includes the remaining interval in seconds. Upstream throttling includes a valid normalized Retry-After interval when available. The aggregate provider quota and suitability at production scale remain open until public-release verification. No live-key load test was conducted.

The resource is a single current association per channel and has no collection pagination. The asynchronous provider adapter operates inside synchronous request-response runtime flows with a ten-second provider deadline. There is no webhook, event producer, consumer, asynchronous mutation delivery or automatic mutation retry in this increment. The user-visible recovery is actual-state reconciliation (AC-10b), so there is no event document or Idempotency-Key requirement.

## A. Field origins

Confidence: **high** for a matching stored entity column and **medium** for a derived transient field, transport convention, response wrapper or security requirement explicitly backed by the specification, SAD or accepted ADR. Transient preview and error data are contract projections and require no new persistence columns.

| Operation and field | Origin | Confidence |
| --- | --- | --- |
| `previewFaceitProfile.path.channel_id` | data-model.md → channel_links.twitch_channel_id and ADR 0001 (verified claim equality) | high |
| `previewFaceitProfile.request.Authorization` | ADR 0001 / SAD §8: current Twitch Extension Helper EBS token | medium |
| `previewFaceitProfile.response.Cache-Control` | SAD §8 logging/privacy private-response caching constraint | medium |
| `previewFaceitProfile.response.401.WWW-Authenticate` | BearerAuth HTTP authentication contract and ADR 0001 | medium |
| `previewFaceitProfile.error.detail` | CLAUDE.md / SAD §8: FastAPI detail convention, approved API review | medium |
| `previewFaceitProfile.error.detail.code` | SAD §6 error branches and neutral module.error_name API convention | medium |
| `previewFaceitProfile.error.detail.message` | Spec actionable correction and retry, SAD §8 error handling | medium |
| `getChannelLink.path.channel_id` | data-model.md → channel_links.twitch_channel_id and ADR 0001 (verified claim equality) | high |
| `getChannelLink.request.Authorization` | ADR 0001 / SAD §8: current Twitch Extension Helper EBS token | medium |
| `getChannelLink.response.Cache-Control` | SAD §8 logging/privacy private-response caching constraint | medium |
| `getChannelLink.response.401.WWW-Authenticate` | BearerAuth HTTP authentication contract and ADR 0001 | medium |
| `getChannelLink.error.detail` | CLAUDE.md / SAD §8: FastAPI detail convention, approved API review | medium |
| `getChannelLink.error.detail.code` | SAD §6 error branches and neutral module.error_name API convention | medium |
| `getChannelLink.error.detail.message` | Spec actionable correction and retry, SAD §8 error handling | medium |
| `confirmChannelLink.path.channel_id` | data-model.md → channel_links.twitch_channel_id and ADR 0001 (verified claim equality) | high |
| `confirmChannelLink.request.Authorization` | ADR 0001 / SAD §8: current Twitch Extension Helper EBS token | medium |
| `confirmChannelLink.response.Cache-Control` | SAD §8 logging/privacy private-response caching constraint | medium |
| `confirmChannelLink.response.401.WWW-Authenticate` | BearerAuth HTTP authentication contract and ADR 0001 | medium |
| `confirmChannelLink.error.detail` | CLAUDE.md / SAD §8: FastAPI detail convention, approved API review | medium |
| `confirmChannelLink.error.detail.code` | SAD §6 error branches and neutral module.error_name API convention | medium |
| `confirmChannelLink.error.detail.message` | Spec actionable correction and retry, SAD §8 error handling | medium |
| `unlinkChannelLink.path.channel_id` | data-model.md → channel_links.twitch_channel_id and ADR 0001 (verified claim equality) | high |
| `unlinkChannelLink.request.Authorization` | ADR 0001 / SAD §8: current Twitch Extension Helper EBS token | medium |
| `unlinkChannelLink.response.Cache-Control` | SAD §8 logging/privacy private-response caching constraint | medium |
| `unlinkChannelLink.response.401.WWW-Authenticate` | BearerAuth HTTP authentication contract and ADR 0001 | medium |
| `unlinkChannelLink.error.detail` | CLAUDE.md / SAD §8: FastAPI detail convention, approved API review | medium |
| `unlinkChannelLink.error.detail.code` | SAD §6 error branches and neutral module.error_name API convention | medium |
| `unlinkChannelLink.error.detail.message` | Spec actionable correction and retry, SAD §8 error handling | medium |
| `previewFaceitProfile.request.nickname` | Spec AC-01, AC-02 input nickname and raw search input is distinct from persisted canonical nickname | medium |
| `previewFaceitProfile.response.profile` | Spec AC-01, feature glossary Profile preview | medium |
| `previewFaceitProfile.response.profile.faceit_player_id` | data-model.md → channel_links.faceit_player_id and SAD Flow 1 public preview projection | high |
| `previewFaceitProfile.response.profile.faceit_nickname` | data-model.md → channel_links.faceit_nickname and SAD Flow 1 public preview projection | high |
| `previewFaceitProfile.response.profile.faceit_profile_url` | data-model.md → channel_links.faceit_profile_url and SAD Flow 1 public preview projection | high |
| `previewFaceitProfile.response.cs2_eligible` | Spec AC-01, AC-03 and feature glossary CS2 eligibility and transient boolean | medium |
| `previewFaceitProfile.response.preview_proof` | ADR 0003 / SAD §8 channel-bound signed preview proof, eligible response only | medium |
| `previewFaceitProfile.response.preview_expires_at` | ADR 0003 / SAD §6 Flow 2 and §8 ten-minute expiry and absolute UTC timestamp for UI invalidation | medium |
| `previewFaceitProfile.response.429.Retry-After` | ADR 0005 local quota retry guidance and provider throttling | medium |
| `getChannelLink.response.link` | Spec AC-08, AC-10 and data-model.md: saved association or confirmed absence | medium |
| `getChannelLink.response.link.twitch_channel_id` | data-model.md → channel_links.twitch_channel_id | high |
| `getChannelLink.response.link.faceit_player_id` | data-model.md → channel_links.faceit_player_id | high |
| `getChannelLink.response.link.faceit_nickname` | data-model.md → channel_links.faceit_nickname | high |
| `getChannelLink.response.link.faceit_profile_url` | data-model.md → channel_links.faceit_profile_url | high |
| `confirmChannelLink.response.link` | Spec AC-04, AC-07 and data-model.md: committed saved association | medium |
| `confirmChannelLink.response.link.twitch_channel_id` | data-model.md → channel_links.twitch_channel_id | high |
| `confirmChannelLink.response.link.faceit_player_id` | data-model.md → channel_links.faceit_player_id | high |
| `confirmChannelLink.response.link.faceit_nickname` | data-model.md → channel_links.faceit_nickname | high |
| `confirmChannelLink.response.link.faceit_profile_url` | data-model.md → channel_links.faceit_profile_url | high |
| `confirmChannelLink.request.faceit_player_id` | data-model.md → channel_links.faceit_player_id and AC-04 exact selected Player ID | high |
| `confirmChannelLink.request.preview_proof` | ADR 0003 / SAD Flow 2 signed confirmation proof | medium |
| `confirmChannelLink.response.429.Retry-After` | ADR 0005 quota retry guidance | medium |
| `unlinkChannelLink.request.expected_player_id` | data-model.md → channel_links.faceit_player_id and AC-14b confirmed ID condition | high |
| `unlinkChannelLink.response.link` | Spec AC-14 and data-model.md: confirmed absence represented by null | medium |
| `unlinkChannelLink.error.detail.details` | Spec AC-14b and SAD Flow 5: only stale-unlink conflict | medium |
| `unlinkChannelLink.error.detail.details.current_link` | Spec AC-14b: display current preserved profile | medium |
| `unlinkChannelLink.error.detail.details.current_link.twitch_channel_id` | data-model.md → channel_links.twitch_channel_id | high |
| `unlinkChannelLink.error.detail.details.current_link.faceit_player_id` | data-model.md → channel_links.faceit_player_id | high |
| `unlinkChannelLink.error.detail.details.current_link.faceit_nickname` | data-model.md → channel_links.faceit_nickname | high |
| `unlinkChannelLink.error.detail.details.current_link.faceit_profile_url` | data-model.md → channel_links.faceit_profile_url | high |

## B. Error and sequence reconciliation

All error responses have a strict envelope `{ "detail": { "code": "...", "message": "...", "details": ... } }`. Details is required only for the stale unlink conflict. Each ordinary error response restricts the allowed codes in its JSON Schema. The webhook probe has string-valued FastAPI detail errors and is separate diagnostic code. No application-wide error registry or channel-domain error definitions exist in the scaffold. The following code definitions are contractual proposals for the feature implementation and must be reconciled to the implementation at review.

| HTTP status | Error codes | Operations |
| --- | --- | --- |
| 401 | `channel_links.invalid_token` | `previewFaceitProfile`, `getChannelLink`, `confirmChannelLink`, `unlinkChannelLink` |
| 403 | `channel_links.access_denied` | `previewFaceitProfile`, `getChannelLink`, `confirmChannelLink`, `unlinkChannelLink` |
| 422 | `channel_links.invalid_request` | `previewFaceitProfile`, `confirmChannelLink`, `unlinkChannelLink` |
| 400 | `channel_links.invalid_nickname` | `previewFaceitProfile` |
| 404 | `channel_links.profile_not_found` | `previewFaceitProfile`, `confirmChannelLink` |
| 400 | `channel_links.invalid_preview` | `confirmChannelLink` |
| 409 | `channel_links.preview_expired`, `channel_links.cs2_required` | `confirmChannelLink` |
| 429 | `channel_links.rate_limit_exceeded`, `channel_links.provider_rate_limited` | `previewFaceitProfile`, `confirmChannelLink` |
| 502 | `channel_links.provider_invalid_response` | `previewFaceitProfile` |
| 502 | `channel_links.provider_invalid_response`, `channel_links.player_id_mismatch` | `confirmChannelLink` |
| 503 | `channel_links.provider_unavailable` | `previewFaceitProfile`, `confirmChannelLink` |
| 504 | `channel_links.provider_timeout` | `previewFaceitProfile`, `confirmChannelLink` |
| 500 | `channel_links.storage_read_failed` | `getChannelLink` |
| 500 | `channel_links.storage_write_failed` | `confirmChannelLink`, `unlinkChannelLink` |
| 409 | `channel_links.stale_unlink` | `unlinkChannelLink` |

An unauthorized request cannot consume the provider allowance or load private channel data. UI-level empty-input checks, cancellation, invalidation, superseded responses and viewer navigation are local branches with no mutation request. Body/parameter validation uses normalized 422 errors when the request structure is invalid. A syntactically valid raw nickname that becomes empty after trim receives 400 invalid_nickname. A valid resolved but ineligible preview is a successful 200 representation with `cs2_eligible: false` and no confirmation proof. The confirmation operation rejects later loss of CS2 eligibility with 409.

A verified failed mutation response is definitive only for a known contract error and complete valid response. An unknown transport or server outcome does not generate a fictitious terminal status. The UI shows the unknown operation result, performs GET and reports current committed state as of that read. Unknown-operation indication and recheck remain available even after a successful read. The API exposes no operation ledger, consistent with the approved reconciliation semantics.

## C. Bidirectional coverage

| Acceptance criterion | User story | Operation / response | Coverage |
| --- | --- | --- | --- |
| AC-01 | US-01 | previewFaceitProfile 200 (eligible/ineligible preview) | Exact trimmed lookup, canonical identity/link and CS2 flag. |
| AC-02 | US-01 | previewFaceitProfile 400, 404, 422 | Empty/rejected nickname and confirmed absence distinct; malformed request handled. |
| AC-02b | US-01 | previewFaceitProfile 429, 502, 503, 504 | Local/provider throttle, malformed upstream data, unavailable provider and deadline. |
| AC-03 | US-01 | previewFaceitProfile 200 ineligible; confirmChannelLink 409 | No proof for ineligible preview, confirmation blocked or revalidation rejected. |
| AC-04 | US-02 | confirmChannelLink 200 | Revalidate proof and exact Player ID, durable atomic save. |
| AC-04b | US-02 | confirmChannelLink 400, 404, 409, 422, 429, 502, 503, 504 | Invalid selection or failed verification prevents write and supplies applicable reason. |
| AC-05 | US-02 | confirmChannelLink 200; getChannelLink 200 | Client renders identical enrollment prerequisite for every saved profile. |
| AC-06 | US-02 | confirmChannelLink 400, 422, 409 | Missing or invalid selection proof is denied; normal UI prevents sending absent selection. |
| AC-06b | US-02 | previewFaceitProfile 200; confirmChannelLink 400, 409 | UI invalidates proof locally; expiry returned for UI; signed proof checked and profile revalidated. |
| AC-07 | US-02 | confirmChannelLink 200 | Same-ID upsert refreshes metadata with one effective row. |
| AC-08 | US-03 | getChannelLink 200 linked | Persistence and reopened link with general prerequisite. |
| AC-09 | US-03 | getChannelLink 200; confirmChannelLink 200 | Read last confirmed metadata; confirm refresh only. |
| AC-10 | US-03 | getChannelLink 500; 200 unconfigured | Read error and confirmed absence distinguished. |
| AC-10b | US-03 | getChannelLink 200/500 after ambiguity of confirmChannelLink or unlinkChannelLink | No automatic mutation reattempt; state snapshot and unknown outcome plus recheck. |
| AC-11 | US-04 | confirmChannelLink 200 | Replacement becomes sole effective association. |
| AC-12 | US-04 | previewFaceitProfile error responses; confirmChannelLink confirmed error responses | Cancel is local, verified failed action makes no mutation of its own. |
| AC-13 | US-04 | confirmChannelLink 200; getChannelLink 200 | Concurrent commits preserve one link; read last recorded successful commit. |
| AC-14 | US-05 | unlinkChannelLink 200; getChannelLink 200 unconfigured | Commit removal, durable absence and future no selected profile. |
| AC-14b | US-05 | unlinkChannelLink 409 | Expected ID mismatch preserves newer row and returns current link. |
| AC-15 | US-05 | unlinkChannelLink 401/403/422/500 | Cancel is local; confirmed rejection or failed transaction preserves saved association. |
| AC-16 | US-06 | All operations 403 | Verified signed channel mismatch denied before private read, provider or mutation. |
| AC-17 | US-06 | confirmChannelLink 200; unlinkChannelLink 200; getChannelLink 200 | Same Player ID can be saved in separate channel records; each operation scoped to owner. |
| AC-18 | US-07 | All operations 401/403 | Invalid tokens, Viewer and non-owner roles denied without protected access. |

The operation metadata traces every operation to its user stories and acceptance criteria. Every one of the seven US and 23 AC is represented. The two design overview diagrams and seven detailed runtime flows are consistent with the four operations. Expected lookup eligibility and stale-unlink outcomes are both formal schema variants. Local-only flow branches represent client behavior and are not given an invented HTTP response.

## D. Drift checklist

| Check | Result | Evidence |
|---|---|---|
| Endpoint ↔ data model (core) | PASS | GET, PUT and DELETE read/write the `channel_links` aggregate. POST preview intentionally reads only the provider and returns transient profile fields matching the persisted projection (SAD Flow 1 and AC-01–03). |
| Error codes ↔ repository definition (core) | PASS — proposed codes | No error registry found. Existing API convention is FastAPI detail, preserved through approved wrapper. Implement the 17 defined neutral channel_links codes during the feature and reconcile at review. |
| Validation ↔ constraint (core) | PASS | All four persisted required TEXT fields are non-null, nonempty strings in the contract. IDs are opaque. Public profile URL is validated, and no length or UUID restriction was invented. Same Player ID can be stored for multiple channels. Nonpersistent input and proof constraints trace to the spec and ADR 0003. |
| OpenAPI ↔ runtime sequences (supporting) | PASS | All protected operation responses have corresponding Flow 1–7 branches. Status and code mapping distinguishes confirmed absence from provider faults, quota, authorization, temporary errors, failed storage and stale unlink. No missing or orphan runtime operation. |
| Back-feed coverage | PASS | All 7 user stories, 23 AC and all operations mapped above. UI-only branches and ambiguous transport outcomes explicitly accounted for. |

There are no unresolved core drift findings. The source decisions for local quota and pre-release aggregate quota are recorded as approved at this API review.

## E. Validation

- OpenAPI structure validated with the standalone `openapi-spec-validator` tool in an isolated environment. Result: PASS.
- Parsed actual YAML and validated all 44 request/response examples, including path and query parameter examples, against their JSON Schema definitions. Result: PASS.
- Ten negative schema checks covered invalid/null persisted fields, wrong URL, forbidden extra fields, missing proof, invalid eligibility variants, stale unlink details, and wrong error code/details on unauthorized response. Result: PASS.
- All operations require BearerAuth, every response has the private no-store header, and only lookup/confirmation carry provider-related errors. No events artifact was required.
- No package was added to the repository; the standalone validator was run outside project dependencies.

Next stage: `/sdd:screens channel-faceit-link`.
