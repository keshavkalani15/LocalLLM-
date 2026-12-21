# Architecture

React browser UI -> loopback FastAPI API -> local Ollama adapter and explicit LangGraph loop -> current policy/schema gate -> MCP tools -> bounded results -> model -> UI.

The backend owns local session identity and resource scope. A model never chooses its own identity or permissions. SQLite stores conversations, messages, runs, tool settings and audit events. User data is excluded from source control. Local tool servers use the pinned stable MCP 1.x SDK and stdio. They are programs on the same PC, not hosted servers. The model adapter keeps the runtime replaceable.

Initial slice: one local-owner profile, chat, calculator MCP, bounded orchestration, tool enable/disable and audit. Multiple application accounts, scoped uploads, sensitive-action approval, additional tool registration, code isolation and other required capabilities remain in the completion checklist until built/tested.

The initial UI is served by Vite during development and by FastAPI after building. A launcher opens a random local bootstrap key in a URL fragment. The backend exchanges it for an HttpOnly SameSite session and CSRF token; the fragment is removed from browser history. The app binds only to loopback and rejects unexpected origins/hosts. App roles are not an OS-admin enforcement boundary.
