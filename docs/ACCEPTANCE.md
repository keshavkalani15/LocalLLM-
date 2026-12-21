# Acceptance evidence

Tests must distinguish deterministic fixtures from a real local model. No application completion is inferred from mocked model responses.

Initial slice checks: arithmetic parsing/limits; actual stdio MCP discovery and invocation; disabled/unknown/invalid calls fail; model tool-result loop with controlled model fixture; persistent history; API session/origin/CSRF protection; cancellation and tool-loop limits; UI compile and real-backend health; Ollama-missing diagnostics.

Real-model acceptance requires an installed local tool-capable model: direct chat, automatic calculator use, no-tool conversation, errors and repeated tasks. This PC did not expose an Ollama installation or listening service at initial inspection. Report live inference as not run until provisioned.

Full acceptance follows R01-R14 in REQUIREMENTS.md and the build plan. In particular, calculator success alone is not the company's required multipart three-tool demonstration.
