# Decisions

- Start independently of the unverified earlier demo. Preserve all prior documents.
- React/TypeScript/Vite; Python/FastAPI/Pydantic; SQLite; Ollama adapter; LangGraph; local MCP.
- Pin the tested dependency set in requirements.lock.txt and frontend/package-lock.json after installation. Stable MCP 1.x is intentional; do not mix SDK 2.x example APIs into this code.
- One local owner initially; do not describe this as completed enterprise multiuser/RBAC.
- Show real setup failures rather than generated/demo answers. No model download on page load or silent cloud fallback.
- Choose model and hardware capabilities from measured tests after Ollama/model provisioning.
- Current build stage, verification and next task are recorded in STATUS.md.
- Model setup is in-app. Four reviewed Qwen3 tags are offered initially. Download sizes come from the Ollama library; RAM/VRAM/disk thresholds are conservative engineering estimates, not vendor minimums or benchmark results.
- Unknown GPU VRAM is not guessed or summed across adapters. Downloads require a direct user action and are not exposed as an LLM tool.
