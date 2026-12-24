# Prompt for Antigravity
Put PRD.md, ARCHITECTURE.md, PREREQUISITES.md and your **blank** templates in the project folder, then paste the text below.

---

You are a senior Python developer. Build the "Forensic Documentation Tool" described in PRD.md, following ARCHITECTURE.md and PREREQUISITES.md. Read all three fully before writing code. Developer: Saransh Jhariya (show in the dashboard footer, About box and source file headers).

Goal: I enter case details once in a local dashboard and get all seven forensic documents as DOCX and PDF in under 5 minutes.

Decisions: target is Windows. Word (DOCX) renderer in v1; add a LaTeX renderer in v1.1 behind the same interface.

Hard rules:
1. Fully offline. No external APIs, telemetry or CDN assets. Bind to 127.0.0.1.
2. Never alter the wording or layout of my templates, except to insert Jinja tags. Never modify the originals; work on copies.
3. Never invent, autocorrect or silently default a hash, serial number, GSTIN, date or legal wording. If missing, show an error.
4. Use dummy data only in code and tests.
5. Offices, evidence types and profiles go in YAML config.
6. If the PRD is unclear or conflicts with a template, ask me instead of guessing.

Work in phases. After each, run the tests, show me the result and wait for my OK:
- Phase 0: plan, open questions, and a tag list mapping every template placeholder to a data field.
- Phase 1: project setup, Pydantic models, validators, FTK Imager log parser (ask me for a sample log first), tests.
- Phase 2: tag templates and render all seven documents from a JSON sample with 2 evidence items; also test 1 and 6 items.
- Phase 3: dashboard (officer, examiner and office profile manager, Case, People, Evidence, Storage, Documents, Review and Generate), dropdowns with "Other / type your own".
- Phase 4: PDF export, SQLite save/load/duplicate, case folders, manifest.json.
- Phase 5: logo, setup.ps1, README in simple English.
- Phase 6 (after v1 approval): PRD "Should" features, LaTeX renderer first.

Acceptance tests must include: invalid hash length is rejected; the same hash on two items is rejected; wrong GSTIN checksum is rejected; no unfilled {{tag}} remains; a second case contains nothing from the first.
