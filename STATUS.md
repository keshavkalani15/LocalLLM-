# Implementation status

## Current stage

Initial application foundation and first MCP tool built from scratch. This is real source code with local integration checks. It is not the complete company product or a release-ready deployment.

## Implemented

- React/TypeScript workspace: chat, model selection, conversation history, tool settings, activity, desktop/mobile layout and explicit missing-runtime state.
- Loopback FastAPI API with local bootstrap/session, HttpOnly cookie, origin/host checks and CSRF checks for mutations.
- SQLite conversation/message/run/tool-setting/audit persistence. Interrupted runs are marked after application restart.
- Ollama streaming adapter with bounded output, local model metadata checks, remote/cloud model filtering and no hosted fallback. Live inference remains unverified.
- Real local MCP stdio discovery and calculator invocation. Decimal arithmetic parser rejects Python code and excessive expressions.
- Explicit LangGraph proposal -> current schema/policy gate -> MCP result -> model loop, with a step budget and cancellation.
- Calculator enable/disable applies at dispatch; observable outcomes are audited.
- Local launcher and dependency/setup scripts; exact Python and npm dependency locks.
- In-app Models screen: native hardware inspection, conservative Qwen3 suggestions, official runtime installer link, starting an installed Ollama, explicit model downloads, per-file progress/cancel/retry history and installed-model selection.
- Recommendations use total/available RAM, an individual GPU's detected free memory and estimated disk headroom. Unknown GPU memory stays unknown; GPU acceleration and performance are not assumed.
- Models also links to the full official Ollama catalog. Users can install another suitable local tool-capable model through Ollama and refresh the installed-model list.
- Browser startup now uses a fast readiness endpoint independent of Ollama. Reopening an existing server and open-browser.cmd avoid a second server process; readiness/browser failures are reported.

## Verification

- Backend suite covers arithmetic, real MCP connection, controlled-model graph workflow, API authentication/CSRF/origin, disabled/invalid tools, persistence, unavailable model, step limits, remote-model rejection, streamed-response assembly, cancellation and direct answers.
- Browser check uses the actual running backend and installed Chrome: launch session, URL-fragment removal, tool toggle, setting persistence after reload, audit view, desktop/mobile rendering and no page errors.
- The frontend production build and Python dependency consistency check passed.
- npm audit of production dependencies reported no known advisories at the time checked. This is not a security certification.
- Final command counts/results are recorded in docs/VERIFICATION.md after the final run.
- Actual Ollama generation, hardware benchmarks and clean second-PC installation: NOT RUN.

## Immediate blocker

Ollama was not found on PATH or at the normal per-user install location; no service responded at 127.0.0.1:11434, and no default local model manifests were found. No runtime or model was downloaded. Use Models in the app to inspect hardware, install/start the runtime and request a download. qwen3:1.7b is an initial CPU candidate, not a proven final model. Protocol and browser progress tests use fixtures rather than actual registry transfers.

## Next concrete task

1. Provision local-only Ollama, choose an installed model, verify real direct chat and automatic calculator use, and measure memory/latency.
2. Complete sensitive-action approval persistence and exact-action binding before introducing any write tool.
3. Add scoped uploads and real PDF reading with page evidence, then an approved note-save workflow and a configurable reviewed MCP provider registry.
4. Continue DOCX/XLSX/CSV, controlled web, memory, images, sandbox worker, evaluation and clean-machine delivery from docs/BUILD_PLAN.md.

## Required work still outstanding

General admin add/remove registrations; distinct application roles/profiles; sensitive-action approve/reject; scoped file handling; PDF/Word/Excel/image support; search/fetch; persistent user memory; code isolation; generated artifacts; restart-safe approval/idempotency; comparative model/tool-catalog benchmarks; three-tool company demonstration; clean install/update/backup verification; reconciled final SRS/UML/user/admin guides.

Do not replace this list with a completion claim based on the initial UI/calculator or deterministic model fixtures.
