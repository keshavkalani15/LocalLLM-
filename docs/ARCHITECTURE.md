# Architecture

React browser UI -> loopback FastAPI API -> local Ollama adapter and explicit LangGraph loop -> current policy/schema gate -> MCP tools -> bounded results -> model -> UI.

The backend owns local session identity and resource scope. A model never chooses its own identity or permissions. SQLite stores conversations, messages, runs, tool settings and audit events. User data is excluded from source control. Local tool servers use the pinned stable MCP 1.x SDK and stdio. They are programs on the same PC, not hosted servers. The model adapter keeps the runtime replaceable.

Initial slice: one local-owner profile, chat, calculator MCP, bounded orchestration, tool enable/disable and audit. Multiple application accounts, scoped uploads, sensitive-action approval, additional tool registration, code isolation and other required capabilities remain in the completion checklist until built/tested.

The initial UI is served by Vite during development and by FastAPI after building. A launcher opens a random local bootstrap key in a URL fragment. The backend exchanges it for an HttpOnly SameSite session and CSRF token; the fragment is removed from browser history. The app binds only to loopback and rejects unexpected origins/hosts. App roles are not an OS-admin enforcement boundary.

The Models screen reads local hardware and applies a reviewed static recommendation policy. No hardware profile is sent to an AI service. GPU detection does not certify acceleration; estimated memory fit is separate from benchmark evidence. Explicit model downloads use the loopback Ollama pull API. Downloads are persisted locally and unfinished records become interrupted after restart. Cancellation closes this app's request; Ollama can retain cached layers or continue work requested elsewhere. The UI cannot specify arbitrary URLs, shell commands or cloud model names.

The runtime helper starts only a locally installed Ollama executable at the configured loopback address with OLLAMA_NO_CLOUD=1. It does not run an internet installer or reconfigure an existing service. The official installer is a user-opened link for the one-time prerequisite. Orderly shutdown stops the helper's owned runtime process; live model/runtime lifecycle behavior still requires verification after installation.
