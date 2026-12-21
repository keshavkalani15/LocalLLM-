# AI coding workflow and reusable prompts

Use a coding agent with access to the application folder, terminal and a browser/test runner. A chat that can only return code requires someone to apply files and run the commands. A connected agent can edit files, run supported commands/tests, inspect failures and fix them. Installations, credentials, permissions and hardware checks may still need the user's participation.

## 1. Project context to keep in source

- **docs/REQUIREMENTS.md:** Required capabilities, later extensions, assumptions and requirement IDs.
- **docs/ARCHITECTURE.md:** Component responsibilities, execution flow, data boundaries and API/tool contracts.
- **docs/ACCEPTANCE.md:** Observable expected behavior and test/evidence per requirement.
- **docs/DECISIONS.md:** Technology choices, version pins, reasons and remaining decisions.
- **AGENTS.md:** How to start/test the repository, coding conventions and rules all coding agents must follow.
- **STATUS.md:** Current working state, last verified commands/results, actual blockers and exact next task.

Never depend only on chat memory. Keep source and lockfiles in Git. Keep secrets and real private documents outside Git. An AI subscription change does not remove locally saved source, but future AI tool availability and usage limits depend on the account/product.

## 2. Initial planning prompt

```text
Read Implementation_Plan.md and the original company requirement text available
in this workspace. Create a new application folder named local-ai-assistant.
Preserve the existing documents and demo files.

The system is On-Premise Large Language Model for Dynamic Tool Orchestration.
Initial target: Windows, one install per user's PC, 8-16 GB RAM, CPU baseline,
optional tested GPU acceleration. Core AI/orchestration/storage must stay local.
Use the Stage 0 requirement boundary and record unresolved assumptions.

Create REQUIREMENTS.md, ARCHITECTURE.md, ACCEPTANCE.md, DECISIONS.md,
AGENTS.md and STATUS.md in the structure specified by the build plan.
Map every company minimum to an implementation stage and observable check.
Keep images, sandboxed code and required document formats in the completion
checklist. Record Gmail/calendar/audio/video as extensions.

Inspect available development tools read-only and report actual versions.
Do not install model assets or make unsupported hardware claims.
Do not implement the whole application in this task.

Report the concrete first coding task and any essential missing information.
```

## 3. First coding prompt — foundation

```text
Read AGENTS.md, docs/REQUIREMENTS.md, docs/ARCHITECTURE.md,
docs/ACCEPTANCE.md, docs/DECISIONS.md and STATUS.md.

Implement Stage 1 only: reproducible application foundation.

Create the React/TypeScript UI and Python/FastAPI backend in the agreed layout.
Choose a mutually compatible supported dependency set and commit lockfiles.
Create a minimal typed health endpoint and connect the UI to the actual backend.
Record typed contracts for runs, events, file references, tool proposals/results,
errors and approvals without building unfinished feature screens.
Include configuration examples, clean start/stop commands and useful diagnostics.

Run the meaningful foundation checks, inspect the actual UI/backend connection,
fix failures and record the commands/results. Do not treat mock responses as
evidence of Ollama or MCP integration; those are subsequent stages.

Update STATUS.md with files changed, verified behavior, limitations and the exact
next task. Summarize blockers honestly and preserve all existing workspace files.
```

## 4. Feature implementation prompt — reuse for each small task

```text
Read the repository instructions, architecture, acceptance checks and STATUS.md.

Current task: [one feature/substep from the implementation plan].
Required user-visible behavior: [input -> actual action -> output].
Required failure/denial behavior: [specific cases].
Acceptance checks: [observable results, including relevant real integrations].

Inspect the current code before editing. Implement the smallest complete change
through the necessary contract, backend/tool, UI and tests. Use the existing
execution gate and storage boundaries. Consult pinned-version official docs
when an API is uncertain. Do not replace dependencies or rewrite unrelated
modules without showing why this task requires it.

Run affected tests and live integration checks available on this PC. Fix failures
and report checks that could not run. A fake/test-double success is not evidence
that a real model/tool integration works. Never claim a passing test you did not run.

Update STATUS.md, acceptance evidence and setup instructions where affected.
Finish with working behavior, actual verification, remaining issues and next task.
```

## 5. Debugging prompt

```text
Read AGENTS.md and STATUS.md. Reproduce this failure using the current project:
[exact error/reproduction steps, or inspect the available failing test/log].

Find the cause, implement a focused fix and add a regression check where useful.
Preserve working behavior and dependency pins unless evidence requires a change.
Run the affected checks and report the actual results. Update STATUS.md.
If reproduction is blocked, name the missing prerequisite rather than guessing
that the fix worked. Do not expose credentials or private document content in logs.
```

## 6. Continue in a new chat or after an AI-plan change

```text
Open this application folder. Read AGENTS.md, docs/REQUIREMENTS.md,
docs/ARCHITECTURE.md, docs/ACCEPTANCE.md, docs/DECISIONS.md and STATUS.md.
Inspect the source and Git status before changing anything.

Continue the exact next task recorded in STATUS.md. Do not restart the system
from scratch. Reproduce the current working state where practical, then implement
that task and run its acceptance checks. Report real results and update STATUS.md.
```

## 7. Integration and release prompt

```text
Check the actual application against docs/REQUIREMENTS.md and ACCEPTANCE.md.
Run the original company demonstration and relevant failure/permission cases.
Run the packaged application as well as development checks. Verify clean install,
local-model dependency handling, restart recovery, artifact validity and supported
hardware behavior on the machines actually available.

Produce a requirement-to-test report with passed, failed and not-run states,
commands/evidence and limitations. Fix reproducible defects within scope.
Do not remove required capabilities or weaken tests to obtain a green report.
If a required check fails or was not run, mark release readiness incomplete.
Update setup/user/admin documentation and STATUS.md to match real behavior.
```

## 8. How to direct the AI effectively

One high-level specification is useful for shared context. Subsequent implementation prompts should request one bounded working outcome. Do not ask the agent to build every feature, rewrite the design and polish all screens in the same task.

For example, request a real local chat connection, then a gated calculator MCP call, then automatic calculator selection, then scoped PDF reading. Each remains part of the same final application and keeps the required full scope in the checklist.

When the agent finishes, inspect the visible behavior and the recorded results. Actual credentials, permission grants and confirmation that output meets the company workflow still require the team's decisions. The project should remain reproducible from local source even when a chat ends or a service limit is reached.
