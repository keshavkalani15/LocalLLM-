# Initial build verification

These results cover the current foundation, calculator and controlled orchestration, not the complete company deliverable.

| Check | Result | What it establishes |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest tests -q` | 39 passed | Original checks plus hardware sizing, native probe, individual GPU memory, model download progress/failure/cancel/allowlist and model setup API/session/consent |
| `npm.cmd run build` in frontend | Passed | Strict TypeScript compilation and Vite production bundle |
| `npx.cmd playwright test` in frontend | 3 passed | Original actual-app check; actual hardware/model manager on desktop/mobile; browser-fixture download progress and model selection with no real model transfer |
| `python -m pip check` | Passed | No broken installed Python dependency requirements |
| `npm audit --omit=dev --json` | 0 reported advisories | Production dependency advisory query at time checked; not a security certification |
| Actual Ollama inference | Not run | Runtime/model missing on this PC |
| Real model automatic tool selection | Not run | Needs installed model; deterministic fixtures do not establish model quality |
| Hardware/performance benchmark | Not run | No measured model workload yet |
| Clean second-PC installation | Not run | Required before declaring installable delivery |
| Remaining company tools and write approval | Not implemented | See STATUS.md and requirements checklist |

The first browser attempt was blocked by the execution sandbox's local-network boundary. Running the owned local server and browser checks on the host resolved connectivity. The application remains bound to 127.0.0.1. No firewall or global networking policy was modified.

Testing found and fixed a streamed-event race: the stream previously could close after the run status changed but before its final committed event was read. It now drains pending events before closing.

Browser screenshots are generated under frontend/test-results and excluded from source control. The local test database and owner bootstrap key are excluded too. Temporary local bootstrap sessions used by browser checks are not company credentials.
