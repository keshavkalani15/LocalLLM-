# Local AI Workspace

Implementation of **On-Premise Large Language Model for Dynamic Tool Orchestration**.

This is the initial real application build. It is not yet the complete company deliverable. See STATUS.md for verified behavior and remaining required work.

## Run on this PC

Dependencies and the frontend build have already been prepared here. Double-click **start.cmd**. A local console starts the backend and opens the browser. Close the console with Ctrl+C to stop. The launcher supplies the local browser session; opening a bare URL without that session will request the launcher. If the server is already running, double-clicking start.cmd reopens the existing workspace. **open-browser.cmd** also reopens it without starting another server.

Open **Models** in the sidebar or use **Set up model** from chat. The application shows detected CPU, total/available RAM, GPU details when available, and free space on the application drive. It suggests a local model from a reviewed Qwen3 catalog using conservative sizing rules. These are estimates, not measured performance or guaranteed compatibility.

For more choices, **Browse Ollama models** opens the official catalog. Choose a local chat model with tool support and an appropriate size, download it through Ollama, then return to Models and click Refresh. Installed local models are discovered independently of the four suggested download cards. An embedding-only model is not a chat model, and cloud models are excluded. Compatibility and speed still require a real test.

If Ollama is missing, use **Install Ollama** on that screen for the one-time official runtime installer. Return and click Refresh. If it is installed but stopped, **Start Ollama** starts its local service with cloud features disabled. Click a model's **Download** button, which displays its approximate size. The app tracks per-file progress and supports cancelling the request and retrying cached layers. **Use model** appears after installation is visible in Ollama. No terminal command is required for this model-download workflow.

Current catalog downloads range from approximately 523 MB to 5.2 GB. Loading a model requires more memory than its download size. GPU acceleration needs a real runtime test. Downloads use the internet only after a user action; none start automatically. Sources: [0.6B](https://ollama.com/library/qwen3:0.6b), [1.7B](https://ollama.com/library/qwen3:1.7b), [4B](https://ollama.com/library/qwen3:4b), [8B](https://ollama.com/library/qwen3:8b).

For core local-only operation, disable Ollama cloud features in its server configuration or set `OLLAMA_NO_CLOUD=1` for the Ollama service and restart it. Setting this only for the application does not reconfigure an already running Ollama service. The app also rejects cloud/remote entries and checks local model metadata before sending conversation content. See the [Ollama local FAQ](https://docs.ollama.com/faq).

After installing a model, choose Use model, try a normal question, then `Calculate (1250 * 3) - 275 using the calculator`. Actual model downloads, inference and automatic model tool selection remain unverified on this PC because Ollama is still absent. Download protocol and browser progress checks use controlled fixtures; native hardware detection and the screen were tested against the actual application.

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
