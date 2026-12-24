# Architecture

## Stack
| Part | Choice | Why |
|---|---|---|
| Language | Python 3.12 | |
| Packages | uv | reproducible installs |
| Dashboard | Streamlit, bound to 127.0.0.1, usage stats off | quickest to build and extend |
| Data model and validation | Pydantic | one schema for UI and documents |
| Templates | docxtpl (Jinja inside the existing Word files) | keeps the current layout; output stays editable |
| PDF | LibreOffice headless | offline |
| Storage | SQLite | cases and profiles, single file |
| Tests | pytest | |

**Engines (decided: both):** Word first (v1), LaTeX in v1.1. Both sit behind `render/base.py`, so the UI and data model do not change. `render/latex.py` will use Jinja `.tex` templates compiled with MiKTeX, escaping all user text and with shell escape off. LaTeX output is PDF only.

**Target:** Windows.

## Flow
Dashboard -> CaseModel -> Validators -> Context builder (dates, computed fields) -> Renderer -> DOCX -> PDF -> case folder + manifest

## Folders
```
forensic-docs/
  pyproject.toml  uv.lock  setup.ps1  README.md
  app/
    main.py            # dashboard entry
    ui/                # case, people, evidence, storage, review pages
    core/models.py     # Pydantic schema
    core/validators.py
    core/context.py    # formatting and computed values
    core/ftk_log.py    # FTK Imager log parser
    core/hashing.py
    render/base.py     # Renderer interface
    render/docx.py
    render/pdf.py
    db/store.py
  templates/<office_type>/*.docx
  config/offices.yaml  evidence_types.yaml  profiles.yaml
  assets/logo.png
  data/    output/     # git-ignored
  tests/
```

## Rules
- Offices, evidence types and legal wording live in config, not code.
- One renderer call per document; labels are their own template.
- Evidence tables use docxtpl row loops (`{%tr for e in evidence %}`).
- Word may split a placeholder across runs: type each tag in one go, and test that every tag renders.
- Each generation writes `manifest.json` (time, app version, input snapshot, SHA-256 of each output).
