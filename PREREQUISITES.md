# Prerequisites

## Install (Windows, PowerShell)
```powershell
winget install --id astral-sh.uv
winget install --id Git.Git
winget install --id TheDocumentFoundation.LibreOffice
# only when the LaTeX renderer is started (v1.1)
winget install --id MiKTeX.MiKTeX
```
Reopen PowerShell, then run `uv python install 3.12`. Install Antigravity (or another coding agent) from its website.

## Project setup
```powershell
uv init forensic-docs
cd forensic-docs
uv python pin 3.12
uv add streamlit docxtpl python-docx pydantic pyyaml
uv add --dev pytest
uv run streamlit run app/main.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```
The last command works once the agent has created `app/main.py`.

Ask the agent to put these steps in `setup.ps1`.

## Prepare before coding
- [ ] **Blank copies** of both Word documents: every yellow value replaced by a `{{tag}}` or a dummy value
- [ ] A sample FTK Imager log made from a dummy folder
- [ ] Logo file (PNG, square), or let the agent draw a simple one
- [ ] Income Tax document formats and legal wording
- [ ] CGST JBP format, if it differs from Nashik
- [ ] One finished, checked case to compare output against (keep it off the coding agent)

## Data safety
Real reports hold taxpayer names, GSTINs, addresses, email IDs and hashes. Do not put them in the coding project, git or AI chats. Use dummy data while building.
