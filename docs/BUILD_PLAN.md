# Implementation plan from scratch

**System:** On-Premise Large Language Model for Dynamic Tool Orchestration

**Status:** Build plan. No new application code or successful implementation tests are claimed by this document.

## 1. Delivery assumptions

- A new, independent application repository; earlier demo code is a reference only. Preserve existing documents and files.
- Windows first, one local installation per user PC. The browser UI, backend, model runtime and core tools run on that PC. There is no shared inference server or cloud control plane.
- CPU-only 8–16 GB RAM is the assumed baseline. Model size, context limits and optional workers must be tested on available hardware. Stronger PCs can use tested GPU acceleration and larger models.
- Core inference, orchestration, storage and auditing remain local. Live web access sends only permitted public queries or URLs. Model assets and dependencies must be staged for offline operation after setup.
- An application administrator manages reviewed tool registrations and policies. This role does not automatically grant access to every private document and does not prevent an OS administrator from changing the software.
- Original minimum scope includes calculator, web access, sandboxed code, PDF/Word/Excel/image understanding, persistent memory, extensible connectors, automatic tool selection, approvals and auditing. File generation is included as the agreed useful write workflow. Audio/video and Gmail/calendar are later extensions.
- The complete capability set below cannot be called complete while any required capability remains a placeholder or an unverified integration. A smaller dated milestone requires a separately agreed delivery boundary.

## 2. Initial technical choices

| Part | Proposed choice | Responsibility |
| --- | --- | --- |
| Frontend | React + TypeScript + Vite | Chat, uploads, run status, approval previews, artifacts, settings and admin screens. |
| Backend | Python + FastAPI + Pydantic | Local sessions, typed API, execution requests, permissions and events. |
| Local model | Ollama through an application model adapter | List installed models, health checks, local inference, structured tool proposals and streaming. |
| Orchestration | Explicit LangGraph state graph | Direct answers, tool loops, validation branches, clarification, approval pauses and recovery. |
| Tool interface | MCP clients and reviewed local MCP servers | Discover operation schemas and dispatch permitted calls. Prefer local stdio initially. |
| Storage | SQLite and an application-owned local workspace | Conversations, memory, tool registrations, policies, approval/execution records, files and checkpoints. |
| Testing | pytest/backend tests and browser workflow tests | Verify real behavior, denial paths, recovery and installability. Select and pin compatible test dependencies during setup. |
| Packaging | Local launcher, built UI served by backend, pinned dependencies | Reproducible installation and start/stop on a clean supported PC. |

Select a compatible Python/Node/SDK dependency set before implementation, record versions and commit lockfiles. Do not upgrade framework APIs halfway through the build without a demonstrated need and regression checks.

LangGraph does not require the full LangChain framework. Add an adapter only where it reduces work. ReAct describes the action/result pattern; LangGraph implements the workflow; MCP connects implemented tools. No separate BERT classifier or embedding search is required for the first small tool catalog.

References: [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling), [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview), [MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture).

## 3. How every feature is developed

Use one small complete workflow per coding task:

1. State the user action, required inputs, permissions, outputs, failure behavior and acceptance checks.
2. Define or update the typed API/tool contract.
3. Implement the real backend or tool behavior and meaningful automated tests.
4. Connect the UI and verify the visible workflow against the real backend.
5. Test failure/denial cases, rerun affected regressions and inspect the diff.
6. Record commands, results, limitations and the next task in STATUS.md. Save a Git checkpoint.

Use test doubles for deterministic automated tests where appropriate, then also run live integration checks. A test with a fake model does not prove that the selected local model can call tools correctly. A passing happy-path example does not prove permission enforcement.

Do not build all screens before connecting the backend, or all tools before testing orchestration. Maintain an executable application as features are added.

## 4. Build stages and completion checks

### Stage 0 — Freeze the implementation contract

**Build:** A requirement checklist, initial supported platform, architecture responsibilities, data boundaries, tool inventory and acceptance scenarios. Identify unknown hardware/provider decisions explicitly. Map every company requirement to a future test and build stage.

**Complete when:** A reader can distinguish required features, future extensions, assumptions and evidence still needed. The initial product is a local per-PC application with an admin tool catalog, not an unbounded promise of every ChatGPT feature.

### Stage 1 — Repository, environment and typed contracts

**Build:** New application folder, Git, frontend/backend skeletons, configuration examples, lockfiles, database migration approach, minimal health API and a startup guide. Define chat/run IDs, scoped file IDs, tool definitions, proposals, results, events, approvals and errors.

**Complete when:** A documented command starts the backend and UI, the UI shows backend health, and a fresh setup can reproduce that result. Missing runtime/model dependencies produce useful diagnostics.

**Boundary:** No model download or administrator-level installation without the necessary user action/authorization. Record installation steps rather than claiming they happened.

### Stage 2 — Real local chat

**Build:** Ollama adapter, installed-model selection, local session/conversation persistence, streaming response, stop/cancel behavior and unavailable-model errors. Keep context bounded. Use one model initially; do not preload text, vision and embedding models together.

**Complete when:** A message reaches an actually installed local model and its response appears in the UI. Reloading preserves the conversation. Runtime unavailability and cancellation are handled. No hosted model fallback is configured.

### Stage 3 — Execution gate, identity and audit foundation

**Build:** Local session authentication/origin protection, user/admin authorization, workspace ownership, trusted tool-policy metadata, schema validation, execution budget, timeout/error handling and an audit event format. Add a deny-by-default dispatcher before allowing tool execution.

**Complete when:** Unknown/disabled/unauthorized tools, invalid arguments and out-of-scope file references are rejected through backend checks. Audit entries identify run, operation, decision and outcome without recording secrets or hidden reasoning.

### Stage 4 — First real MCP tool: calculator

**Build:** A reviewed calculator MCP server, backend MCP client, schema discovery, operation-name mapping, registry entry and gated invocation. Use a narrow arithmetic parser/allowlist and explicit numeric/rounding limits; never execute arbitrary expressions with eval.

**Complete when:** A backend-driven integration call discovers the calculator and returns the correct result through the actual MCP connection. Division by zero, forbidden syntax, excessive inputs and a stopped server produce controlled errors. Restart cleans up and reconnects predictably.

### Stage 5 — Automatic orchestration and approval state

**Build:** The LangGraph workflow: context -> permitted catalog -> local model proposal -> validation/policy -> approval if needed -> revalidation -> execution -> tool observation -> next proposal or final answer. Support no-tool answers, clarification, step limits, cancellation and bounded repair.

Add persistent approval records and UI approval/rejection events before introducing writes. Bind approval to user/run, operation/version, exact arguments, destination, resource scope and expiry. Separate execution records and prevent duplicate side effects on retries/resume.

**Complete when:** A calculator question automatically invokes the real tool and the model explains the returned result; a normal conversation does not force a tool call. Invalid proposals fail safely, and approval pause/resume is tested with controlled fixtures. Actual write/reject behavior is proven in Stage 8.

### Stage 6 — Admin tool lifecycle

**Build:** Admin screens/API for reviewed MCP registration, schema inspection, health, enable/disable, policy grants and removal. Start with approved packages/executable configurations rather than arbitrary shell commands or automatic internet installation.

**Complete when:** Registering another compatible implemented server exposes its permitted operations without editing the orchestration code. Disabling an operation removes it from selection and blocks stale/pending dispatch. Unauthorized users cannot change the catalog. Admin test calls use the same gate.

**Meaning:** Registering an implemented connector is configuration. Creating a new business capability still requires implementing and testing that tool.

### Stage 7 — Scoped uploads and document reading

**Build in substeps:** Upload/storage layer -> digital PDF reader with page evidence -> DOCX reader -> XLSX/CSV reader with sheet/range evidence. Add file/type/size limits and bounded parsers. Pass authorized file IDs, not arbitrary filesystem paths.

**Complete when:** The assistant reads real synthetic fixtures in each required format, cites locations, handles corrupt/unsupported files and cannot access files outside the authorized workspace/profile. Spreadsheet totals use structured computation over the required data, not just retrieved snippets.

**Library limits:** pypdf is not OCR; python-docx handles DOCX rather than legacy DOC; openpyxl does not calculate Excel formulas. Show when a formula's cached value is missing or stale. Treat scanned PDFs and image understanding in Stage 11.

### Stage 8 — Approved output creation

**Build in substeps:** Save a new text/Markdown note -> DOCX/PDF generation -> CSV/XLSX export where needed. Show content/action preview and destination. Approve or reject before the model-directed write. Distinguish explicit user uploads and automatic app conversation persistence from model-initiated actions.

**Complete when:** Rejection creates no artifact; approval creates the intended valid file; changed/expired requests cannot reuse old approval; retry/restart does not silently duplicate the action. Generated PDF/Word files are opened and visually inspected, not merely checked for existence.

### Stage 9 — Controlled web search and page reading

**Build:** A provider adapter, configured search route, public URL fetch, bounded readable-text extraction, source URL/time, and citation rendering. Apply query preview/approval rules to outbound actions and restrict destinations/redirects. Treat page content as untrusted data.

**Complete when:** The assistant answers a current public-information query with real sources. Private uploaded text is not inserted into a web request by default. Invalid destinations, timeouts, unavailable credentials and malicious page instructions are handled. Offline core features still work.

**Decision:** Agree an actual usable provider; an API key, internet connection, provider fees or a self-hosted search service must not be assumed available.

### Stage 10 — Persistent memory and bounded retrieval

**Build:** Explicit remember/list/forget operations, profile-scoped memory, conversation recovery, retention/deletion rules and context budgets. Add local document chunking/retrieval when long files demonstrate the need. Introduce an embedding adapter only for measured retrieval work.

**Complete when:** An approved preference is recalled in a new session and deletion removes it from future retrieval. Another profile cannot retrieve it. Long documents return relevant source evidence within context limits. Deletion behavior covers derived indexes/checkpoints according to the documented retention policy.

**Distinction:** Chat history, execution checkpoints and long-term user memory are different data with different purposes.

### Stage 11 — Images and scanned documents

**Build:** On-demand local image understanding and/or local OCR with explicit capability reporting. Use OCR for text extraction, a suitable vision model for scene/chart understanding, and source references for extracted evidence. Avoid loading unnecessary models at once.

**Complete when:** The supported image tasks and scanned-document tasks pass real fixtures on the declared hardware. Unsupported tasks/insufficient RAM produce a clear message. An OCR-only result is not described as full visual understanding.

**Required scope:** Text and image input are company minimums. If a target PC cannot support the selected route, record the capability/hardware gap and agree the supported profile; do not label image support complete based on a text-only demo.

### Stage 12 — Restricted code analysis worker

**Build:** A separate isolated execution worker with constrained CPU/RAM/time/process/output, no network by default, no secrets, a read-only root, scoped inputs, a limited output directory and reliable cleanup. Route code through validation, policy and explicit approval where required.

**Complete when:** Intended calculations/data analysis succeed and attempted network access, unrelated file access, excessive resource use and endless execution are contained under actual tests. Cancellation cleans up the worker. Show the extra RAM/disk requirements on Windows.

**Boundary:** Do not substitute an ordinary host subprocess when the sandbox is unavailable. Containers require explicit configuration and are not an absolute security guarantee. Do not claim deployment support on 8 GB until the full workload is measured.

### Stage 13 — Integrated evaluation and research evidence

**Build:** A frozen task suite covering direct/no-tool answers, correct tool/arguments, each real tool, multi-step tasks, approvals, disabled tools, file isolation, errors, cancellation and restart recovery. Compare candidate models and hardware profiles using the same tasks.

**Complete when:** The original minimum demonstration succeeds with at least three appropriate tool types in a multipart conversation, one rejected action and one real approved action. Record final task state, tool correctness, cold/warm latency, memory use and failure cases. Keep actual results separate from targets.

Scale the catalog experiment after the small catalog works: permitted full catalog vs a tested BM25/embedding/hybrid shortlist. Separate policy filtering from semantic matching. Do not claim a new routing algorithm or a paper's speedup without implementing and measuring it.

### Stage 14 — Installation, delivery and documentation

**Build:** Production frontend build served locally, launcher/start-stop, health/setup diagnostics, dependency/model manifest, migrations, backup/restore, cleanup/update procedure and supported OS/hardware matrix. Keep app data separate from program files.

**Complete when:** A second clean supported PC can install, start, use core offline features after assets are provisioned, use web features when configured, restart and preserve intended data. Required tools pass against the installed package, not only development servers. Documentation includes known limitations and real test results.

Update the SRS, architecture, UML, user/admin guide and test report to match the actual delivered implementation. A deployment-ready claim applies only to supported configurations and tested capabilities; it does not mean every PC or unrestricted enterprise scale.

## 5. Suggested repository layout

```text
local-ai-assistant/
  README.md
  AGENTS.md
  STATUS.md
  .env.example
  docs/
    REQUIREMENTS.md
    ARCHITECTURE.md
    ACCEPTANCE.md
    DECISIONS.md
  frontend/
    src/
      chat/
      approvals/
      admin/
      settings/
  backend/
    app/
      api/
      model_adapters/
      orchestration/
      tooling/
      security/
      storage/
  tool_servers/
    calculator/
    documents/
    artifacts/
    web/
    memory/
  workers/
    python_sandbox/
  tests/
    unit/
    integration/
    workflows/
    fixtures/
  scripts/
  packaging/
```

This is a proposed layout, not a scaffold already created. Related operations may share one lightweight MCP server to reduce overhead. Avoid one heavyweight process/model per operation. Keep user documents, databases, logs, model assets and secrets outside committed source.

## 6. Definition of complete

- [ ] Required capabilities are mapped to passing acceptance checks; no required fake/stub response remains.
- [ ] The selected local model reliably chooses zero, one and multiple tools on recorded representative tasks.
- [ ] Calculator, PDF/DOCX/XLSX/CSV reading, image support, controlled web, persistent memory and restricted code execution are real, exercised integrations.
- [ ] Admin registration and disabling work without editing orchestration source for compatible servers.
- [ ] Every call passes validation and current permissions; sensitive actions have an actual approval/rejection path.
- [ ] Rejection, stale approval, disabled tools, invalid files, unavailable services, cancellation and restart are tested.
- [ ] Local file access is scoped; permitted outbound payloads and local-data handling have been inspected.
- [ ] Generated artifacts are valid and useful, and tool/audit evidence matches the action performed.
- [ ] Clean-machine installation and supported hardware behavior have been demonstrated.
- [ ] Real benchmark/test reports, source, lockfiles, setup instructions and accurate SRS/diagrams are handed over.

## 7. Practical schedule rule

These are dependent implementation stages, not a promise of one stage per day. Some stages need several tasks and repeated integration checks. Time estimates should be revised after Stage 2 and again after the real MCP/model loop in Stage 5. Two days of AI access should be used for durable requirements, an executable foundation and evidence, without promising that the whole scope is finished in two days.

The next coding task is Stage 1 after the Stage 0 checklist is recorded. The accompanying AI_Coding_Prompts.md defines how to request one stage at a time and preserve progress across chats or account changes.
