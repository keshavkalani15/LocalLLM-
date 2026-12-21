# Initial build verification

These results cover the current foundation, calculator and controlled orchestration, not the complete company deliverable.

| Check | Result | What it establishes |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest tests -q` | 43 passed | Original checks plus hardware/model setup and regression checks for fast readiness, old-server compatibility, browser return handling and visible timeout reporting |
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

A reported browser-launch failure was reproduced: the original two-second browser readiness request timed out while the Ollama-dependent health endpoint took about 2.1 seconds. Browser startup now waits on /api/ready, which does not call Ollama, and supports reopening an existing server. The corrected launcher emitted its browser-open success message; native Edge inspection was not authorized, so that message is not proof of the visible browser's final page state.

Browser screenshots are generated under frontend/test-results and excluded from source control. The local test database and owner bootstrap key are excluded too. Temporary local bootstrap sessions used by browser checks are not company credentials.
