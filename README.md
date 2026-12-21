# Local AI Workspace

Implementation of **On-Premise Large Language Model for Dynamic Tool Orchestration**.

This is the initial real application build. It is not yet the complete company deliverable. See STATUS.md for verified behavior and remaining required work.

## Run on this PC

Dependencies and the frontend build have already been prepared here. Double-click **start.cmd**. A local console starts the backend and opens the browser. Close the console with Ctrl+C to stop. The launcher supplies the local browser session; opening a bare URL without that session will request the launcher.

Ollama was not found on this PC at initial inspection. Install it from [Ollama for Windows](https://ollama.com/download/windows), then provision a local tool-capable model. A small initial test candidate is:

```powershell
ollama pull qwen3:1.7b
```

That model download is approximately 1.4 GB; total RAM requirements are higher and must be measured. It is a baseline candidate, not a proven final selection. No model has been downloaded by this repository's setup scripts.

For core local-only operation, disable Ollama cloud features in its server configuration or set `OLLAMA_NO_CLOUD=1` for the Ollama service and restart it. Setting this only for the application does not reconfigure an already running Ollama service. The app also rejects cloud/remote entries and checks local model metadata before sending conversation content. See the [Ollama local FAQ](https://docs.ollama.com/faq).

Once Ollama and a model are running, open the application, refresh its runtime indicator and choose the installed model. Try a normal question and `Calculate (1250 * 3) - 275 using the calculator`. Real inference and automatic model tool selection have not yet been verified on this PC.

## Install on another supported development machine

Prerequisites: Python 3.12 or 3.13, Node.js compatible with the locked Vite version, and Ollama for local inference. Run `setup.ps1` in PowerShell. It creates a project virtual environment, installs locked dependencies, installs the local package and builds the UI. Then run `start.cmd`.

Initial installation requires internet for dependencies/model assets. Core operation is designed to use local services after setup. Clean-machine installation is still an outstanding release check.

## Development and checks

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m pip check
cd frontend
npm.cmd run build
```

Browser checks require the backend running on 127.0.0.1:8765. In `frontend`, run `npx.cmd playwright test`. The current configuration uses installed Google Chrome; set `CHROME_PATH` when another executable path is needed. Test code uses deterministic model fixtures only for its controlled workflows, with real MCP subprocess calls. Those fixtures are not available as an application mode.

## Data and limitations

Development data lives in `.data/`: local SQLite database and owner bootstrap key. Do not share or commit that folder. This initial build has one local owner, not completed multiuser roles. Every registered calculator call is schema-checked, gated by its current enable/disable state, bounded and audited. General server registration, sensitive-action approval, scoped uploads, other document/vision/web/memory tools, sandboxing and full release packaging remain required work.

The earlier AI-generated SRS and diagrams are references. Follow the original brief in docs/Company_Requirements_Extracted.txt, the requirement checklist and the current build plan. Preserve STATUS.md so work can continue across chats.
