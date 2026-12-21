# Working rules

This is the real application repository for On-Premise Large Language Model for Dynamic Tool Orchestration.
Read docs/REQUIREMENTS.md, docs/ARCHITECTURE.md and STATUS.md before implementation.
Keep all model reasoning, private files, orchestration and persistence local. No hosted AI fallback.
Implement bounded working features; use real integrations and meaningful tests. Do not describe test doubles as live model results.
Never dispatch a model-proposed operation without current schema/permission checks. Tool disable must apply at dispatch.
Preserve user data. Do not commit .data, credentials, private files, dependencies or model assets.
Use .venv/Scripts/python.exe on Windows. Backend: python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8765.
Frontend: cd frontend; npm run dev. Tests: python -m pytest tests -q. Frontend build: npm run build.
After changes update STATUS.md with actual tests and the next concrete task. Do not claim the full product is complete while required capabilities remain unimplemented.
