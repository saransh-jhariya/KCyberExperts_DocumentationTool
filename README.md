<p align="center">
  <img src="assets/logo.png" alt="KCyber Experts" width="320" />
</p>

<h1 align="center">Forensic Documentation Tool</h1>

<p align="center">
  <strong>Enter case details once. Generate all 7 court-ready cyber forensic documents in under 5 minutes — 100% offline.</strong><br/>
  Developed by <strong>Saransh Jhariya</strong>
</p>

---

## Why This Tool?
During search and seizure or digital forensic examinations, analysts normally retype the same case numbers, GSTINs, addresses, hash values, and officer details across seven separate Word documents. This tool replaces manual copy-paste with a single offline dashboard (`127.0.0.1`) that validates every field and renders all documents cleanly in one click.

## Documents Generated
1. **Certificate u/s 63(4)(c) BSA 2023 — Part B** (Expert)
2. **Chain of Custody Form**
3. **Digital Evidence Collection Form** (with hash value report)
4. **Certificate Part A** (Party)
5. **Extraction Report**
6. **Storage Labels** — Master Copy & Working Copy (A4 Landscape)
7. **Service Call Report**

## Key Features
- **100% Offline & Private** — Runs locally on `127.0.0.1` with telemetry disabled and zero cloud APIs or external CDNs.
- **Strict Validation** — Verifies 15-character GSTIN mod-36 check digits, MD5 (32) / SHA-1 (40) / SHA-256 (64) hex lengths, duplicate hashes across evidence items, chronological timestamps (with midnight crossover), missing statutory wording, and unfilled template tags.
- **FTK Imager Log Import** — Parses summary `.txt` logs and previews proposed changes without ever silently overwriting typed values.
- **Dynamic Evidence & Storage Tables** — Automatically scales for 1, 2, 6, or more evidence items and pendrive rows.
- **Profile & Case Manager** — Save and reuse Offices, Officers, and Examiners in YAML; save, search, duplicate, and reload cases in SQLite (`data/cases.db`).
- **Audit Manifest** — Every generation writes `output/<date>_<case>/manifest.json` with timestamp, input snapshot, warning overrides, and SHA-256 hashes of all output files.
- **DOCX + Optional PDF** — Editable `.docx` files always generate offline; `.pdf` export uses LibreOffice headless when installed.

---

## Quick Start (Windows PowerShell)

### 1. First-Time Setup
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
*(Installs `uv`, `Python 3.12`, `Git`, `LibreOffice` if missing, and syncs dependencies.)*

### 2. Launch the Dashboard
```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```
Open your browser to **http://127.0.0.1:8501** (opens automatically).

### 3. Optional: Add Desktop Shortcut Icon
```powershell
powershell -ExecutionPolicy Bypass -File .\create_shortcut.ps1
```

---

## How to Use
1. **Case & Office** — Select an office preset (or add a new one) and enter File No., Case Name, GSTIN, and Premises Address.
2. **People & Dates** — Pick saved Officer & Examiner profiles, enter Party details, and set Search / CoC / Extraction / On-site timestamps.
3. **Evidence & FTK Log** — Add 1 to N evidence items or upload an FTK Imager `.txt` log to import hashes and sizes safely.
4. **Storage & Options** — Fill Master & Working copy details, DECF/Part A tick boxes, Service Call Report pendrives, and pick which documents to generate.
5. **Profiles Manager** — Save reusable Offices (including statutory legal wording), Officers, and Examiners.
6. **Review & Generate** — Verify the side-by-side summary, resolve any errors, and export DOCX / PDF + ZIP + `manifest.json`.

---

## Run Tests
```powershell
.venv\Scripts\pytest.exe
```

## Data Safety
- `BasicIndo/`, `data/`, and `output/` are excluded in `.gitignore` so real taxpayer names, GSTINs, addresses, and hashes never enter git.
- Presets without statutory legal wording (such as **Income Tax JBP** and **CGST JBP**) block Part B generation until you supply the correct wording in **Profiles Manager**.
