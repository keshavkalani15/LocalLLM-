# Requirements

Title: On-Premise Large Language Model for Dynamic Tool Orchestration.
Source: original company brief copied to docs/Company_Requirements_Extracted.txt.
Current working target: Windows, each user installs locally; CPU baseline, assumed 8-16 GB RAM. Actual hardware and company acceptance of per-PC delivery remain to confirm.

| ID | Required capability | Observable completion |
|---|---|---|
| R01 | Local text chat and model selection | Real installed model answers; no hosted fallback; conversation persists |
| R02 | Dynamic tool discovery and selection | Model chooses zero/one/several permitted calls from actual registered schemas |
| R03 | Calculator | Exact bounded arithmetic through actual MCP; errors controlled |
| R04 | PDF, Word, Excel/CSV | Actual authorized files parsed; page/sheet evidence; corrupt files rejected |
| R05 | Text and image input | Actual OCR/vision tasks tested on declared hardware |
| R06 | Web search/page reading | Current public sources; permitted minimal outbound requests |
| R07 | Restricted code execution | Useful analysis plus tested file/network/resource restrictions |
| R08 | Persistent memory | Explicit remember, list, forget across sessions, scoped to profile |
| R09 | Admin tool lifecycle | Reviewed compatible registration and disabling without orchestrator edits |
| R10 | Permission and approval gate | Current policy checked before every execution; actual reject/approve action |
| R11 | Local audit | Observable decisions, calls, failures and result references; no hidden reasoning/secrets |
| R12 | Model and tool evaluation | Actual consistent task suite, latency/resource/failure report |
| R13 | Installable delivery | Clean supported PC install/start/restart with core offline operation after assets provisioned |
| R14 | Useful output generation | Approved creation of valid note/PDF/DOCX with preview and no duplicate side effects |
| R15 | In-app hardware-guided model setup | Show detected hardware, explain estimates, explicitly download through Ollama with progress/cancel and select an installed local model |

No cloud control plane. Gmail/calendar and audio/video are later extensions. Do not infer implementation or approvals from older AI-generated documents. This repository begins from scratch.
