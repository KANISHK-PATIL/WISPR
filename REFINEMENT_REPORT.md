# BHASHINI Negotiation Engine — Refinement and Integration Repair Report

## A. Repository audit

- Read the six existing phase reports (Phases 2–7), the Phase 6 and Phase 7 specifications, root and backend READMEs, and the current frontend/backend implementation. Existing reports were preserved.
- Technologies: React 19, TypeScript, Vite, plain CSS; FastAPI/Pydantic/httpx; IndexedDB with localStorage and memory fallbacks; hand-written service worker; Docker Compose and nginx.
- The checkout was clean before this pass. No screenshot image was included with the pasted brief, so screenshot-specific comparison could not be performed.
- The repository has a final Phase 7 report and no refinement phase spec. This report treats the pasted refinement brief as the authorized scope.
- The Impeccable skill was applied to the status UI. Its detector reported two pre-existing side-border warnings elsewhere in `app.css` (lines 1227 and 1411); neither is in the changed status styles.

## B. UI issues

| Issue | Root cause | Fix implemented | Verification |
|---|---|---|---|
| “Sarvam AI connected” implied an upstream Sarvam check had succeeded. | The health endpoint only reports backend health and configured provider mode; it makes no Sarvam request. | Changed banner language to “Backend reachable · Sarvam selected.” Added separate provider status based on the last actual translation/extraction result. | Frontend build passed. Browser rendering and live provider behavior are NOT TESTED. |
| Connectivity, API status, provider status, offline readiness, and storage were mixed into one message hierarchy. | The status strip showed internet state and a generic AI reachability warning without naming which service was being checked. | Split the strip into Internet, AI backend, and AI provider rows; retained independent offline-readiness and local-storage messages. Long text wraps on small screens. | Frontend build passed. Responsive and visual checks are NOT TESTED. |
| “Retry connection” did not identify what it retried. | It did call the real `/api/health` endpoint, but its label suggested a general or provider reconnection attempt. | Renamed it “Retry backend check,” added a disabled checking state, and retained the actual health request. Network failures from other API calls trigger a fresh backend health check. | Verified by tracing `aiClient.getHealth()` and the status callback. Live HTTP behavior is NOT TESTED. |
| Provider request failures were not represented separately from backend health. | Health responses do not include upstream provider probes. | AI client emits observations only after a provider-backed response. The status reports the latest Sarvam request result and a plain-language error; demo output remains labelled simulated. | TypeScript production build passed. Actual Sarvam request is NOT TESTED. |

The UI fix preserves the existing layout and light theme. The supplied brief mentioned screenshots, but none were attached; no visual comparison is claimed.

## C. AI integration audit

| Integration | Initial status | Root cause / finding | Fix | Final status |
|---|---|---|---|---|
| Sarvam text translation | Configured in the backend adapter. | Adapter sends `api-subscription-key` to `POST /translate`, parses `translated_text`, and uses configured language/model fields. This matches the current official authentication and translation docs. No credentials were available for a real call. | No request-format change made. Status now distinguishes selected provider from a successful upstream request. | Code path inspected; real request NOT TESTED. |
| Sarvam negotiation extraction | Configured through `/v1/chat/completions`, JSON schema response format and Pydantic validation. | Adapter has timeout, retry for 429/5xx, safe error mapping and response parsing. Current official docs list this endpoint and `sarvam-105b`. Actual API behavior and schema compatibility remain unverified. | No speculative API changes. Provider result is reflected separately from backend health. | Code path inspected; real request NOT TESTED. |
| Demo translation | Deterministic and simulated. | Small exact phrase table and numeric offer templates; unsupported text returns `demo_phrase_unknown`. | Preserved and remains clearly identified as simulated. | Backend tests BLOCKED by missing dependencies; not runtime-verified this pass. |
| Negotiation intelligence / offer extraction | Sarvam chat extraction or deterministic demo heuristic. | Found a verification gap: an amount could be accepted because the same number appeared elsewhere, and a mismatched or unstated unit did not prevent a proposal from being marked verified. | Tightened backend checks: the amount must occur in the evidence and source, have an adjacent supported currency marker, and have a nearby explicit unit matching the session unit. Missing basis adds `ambiguous_price_basis`; mismatches add `unit_mismatch`. Explicit supported unit aliases normalize to the session unit. | Python syntax compilation passed. New backend regression tests are authored but NOT TESTED because Pydantic/FastAPI are unavailable. |
| Speech-to-text | Browser Web Speech recognition adapter. | Not a Sarvam STT integration; support varies by browser and internet availability. | No changes. | Browser behavior NOT TESTED. |
| Text-to-speech | Browser SpeechSynthesis adapter. | Not Sarvam TTS; installed voices vary by device. | No changes. | Browser behavior NOT TESTED. |
| Deal summary | Locally assembled from saved terms and translations. | No generative summary API is implemented. | No changes. | Static code review only; browser flow NOT TESTED. |

Official provider references reviewed: [Sarvam authentication](https://docs.sarvam.ai/api-reference/authentication), [text translation](https://docs.sarvam.ai/api-reference/text/translate-text), and [Chat Completions V1](https://docs.sarvam.ai/api-reference/chat/chat-completions-v1). The review confirms documented request shapes, not that the configured account/key/models work.

## D. Functional issues

| Feature | Initial status | Changes made | Final status |
|---|---|---|---|
| Backend health and retry | Real health request existed, but labels conflated backend with provider. | Clarified backend-only state and made retry/loading wording explicit. API network failures request a health refresh. | Frontend build passed; HTTP/browser check NOT TESTED. |
| Provider availability | No distinct state; a healthy backend was displayed as connected Sarvam. | Track last observed provider success/failure from actual analysis/translation responses. Do not claim an upstream check before a provider-backed result. | Frontend build passed; live Sarvam NOT TESTED. |
| Price proposal verification | Could trust a number elsewhere in the message and did not invalidate unit mismatches. | Strengthened evidence, currency, and unit checks; added ambiguity/mismatch clarifications; added regression cases. | Code changed; backend unit tests BLOCKED. |
| Session/message preservation | Existing save-first handling was retained. | No persistence or workflow rewrite. | Existing browser/persistence flows remain NOT TESTED in this environment. |

## E. Files changed

- `Frontend/vite-project/src/features/ai/AiHealthBanner.tsx` — accurate backend/provider labels.
- `Frontend/vite-project/src/features/offline/ConnectionStatus.tsx` — distinct status rows and clear provider failure copy.
- `Frontend/vite-project/src/features/offline/OfflineRuntimeProvider.tsx` — backend mode, health-check loading state, provider observation handling, and API-triggered health rechecks.
- `Frontend/vite-project/src/services/aiClient.ts` — provider outcome events and health recheck signal on transport failures.
- `Frontend/vite-project/src/styles/app.css` — compact, wrapping, responsive status layout.
- `Backend/app/services/verification.py` — stricter proposal amount/currency/unit verification.
- `Backend/tests/test_verification.py` — regression cases for unitless basis, quantity/price confusion, and mismatched units.
- `Backend/README.md` — corrected stale claim that the banner says “Sarvam AI connected.”
- `REFINEMENT_REPORT.md` — this report.

No dependency or credential changes were made. No existing reports were overwritten.

## F. Testing results

| Test | Result | Evidence |
|---|---|---|
| Frontend production build/type check | PASSED | `npm run build`; TypeScript succeeded and Vite transformed 89 modules. JS 391.29 kB (117.17 kB gzip); CSS 37.67 kB (7.66 kB gzip); HTML 0.79 kB (0.44 kB gzip). |
| Frontend unit tests | PASSED | `npm run test`: 2 files, 17 tests passed. These are the existing frontend tests; they do not cover rendered UI/provider calls. |
| Frontend lint | PASSED with warnings | `npm run lint`: 0 errors, 9 existing React warnings (Fast Refresh export structure and set-state-in-effect in the listed existing modules). No new warning was reported for the changed status component or API client. |
| Backend unit tests | BLOCKED / NOT TESTED | `Backend/.venv/bin/python -m unittest discover -v`: five modules failed during import. The project virtualenv exists, but lacks `pydantic`, `fastapi`, and `httpx`. Test bodies did not run. |
| Backend syntax compilation | PASSED | `PYTHONDONTWRITEBYTECODE=1 python3 -m compileall -q app tests` exited 0; syntax only, not behavior. |
| Compose configuration parse | PASSED | `docker compose config --quiet` exited 0. This does not build or run containers. |
| Docker daemon / stack | BLOCKED / NOT TESTED | Docker daemon access returned permission denied for `/var/run/docker.sock`. |
| Frontend dev server | BLOCKED / NOT TESTED | `npm run dev -- --host 127.0.0.1 --port 4173` failed to bind with `EPERM`; no browser rendering was possible. |
| Smoke script syntax | PASSED | `bash -n scripts/smoke_test.sh scripts/count_lines.sh` exited 0. The smoke script was not run against a live stack. |
| Diff whitespace | PASSED | `git diff --check` exited 0. |
| Browser routes, responsive UI, persistence, offline/PWA | NOT TESTED | Server bind restriction prevented browser checks. Screenshots were not included. |
| Sarvam real API | NOT TESTED | No authorized key/provider request was available. |

Initial frontend commands briefly failed while dependencies were not resolvable; subsequent build, test, and lint runs succeeded. The correct backend virtualenv was also checked and lacks its pinned test/runtime packages. Do not interpret the successful frontend checks as browser or integration verification.

## G. Remaining problems

- Backend tests, including the new verification cases, need to run after the missing pinned packages are made available in `Backend/.venv`.
- Docker image build, nginx runtime, Compose startup, and `scripts/smoke_test.sh` remain unverified because the daemon socket is inaccessible.
- Browser verification remains outstanding: status layout, keyboard/screen-reader behavior, mobile widths, negotiation, IndexedDB migration, service worker, offline behavior, and bilateral review.
- Real Sarvam translation and extraction remain unverified until an authorized key and network are available. The status now says “selected” until a request actually returns.
- The offer verifier is still rule-based; text with complex number/unit relationships may remain ambiguous. Buyer/seller identity is not verified on the shared device.
- Browser voice recognition and speech synthesis remain device/browser dependent and are not Sarvam integrations.
- No screenshots were attached, so screenshot-specific UI issues could not be addressed.
- Existing lint warnings remain. They are described in the lint result above and were not mass-disabled.

## H. Final assessment

- **Overall:** focused refinement implemented; frontend build, tests, lint, and static checks pass.
- **AI status:** request wiring matches the documented Sarvam request shape by inspection; actual provider operation is NOT TESTED. Backend and upstream provider status are now represented separately.
- **Negotiation safety:** price proposal verification is stricter, but its new backend tests still need to run and complex phrasing needs real-world validation.
- **UI:** status hierarchy and labels were refined; browser visual verification is NOT TESTED.
- **Offline/persistence:** no broad behavior changes; prior limitations and untested status remain.
- **Docker:** Compose syntax passes; stack is NOT TESTED.
- **Recommended next steps:** run backend tests in `Backend/.venv`, then start Docker Compose and smoke tests; run a browser pass at 360/390/768/1280 px; finally test real Sarvam requests with an authorized key and inspect offer edge cases with native speakers.
