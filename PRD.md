# PRD: Forensic Documentation Tool

Developer: **Saransh Jhariya**
Version: 1.0 draft, 25 Dec 2026

## 1. Problem
Every search or forensic job needs the same set of documents. Today the yellow-marked values are retyped by hand in each place, which is slow and causes copy-paste errors.

## 2. Goal
Enter each case detail **once** in a dashboard and generate every document, correctly filled, in under 5 minutes.

## 3. Users and constraints
- Cyber forensic analyst, working on one **Windows** laptop, often at the search premises.
- **Fully offline.** No case data leaves the machine. No cloud APIs, telemetry or CDN assets.
- Output must match the existing formats (wording, tables, page layout).
- Original templates are never modified.

## 4. Documents generated (v1)
1. Certificate u/s 63(4)(c) BSA 2023, **Part B** (expert)
2. **Chain of Custody** form
3. **Digital Evidence Collection Form** (with hash value report)
4. Certificate **Part A** (party)
5. **Extraction Report**
6. **Labels**: Master Copy and Working Copy
7. **Service Call Report**

The user can tick which documents to generate.

## 5. Data model (enter once, use everywhere)

### 5.1 Case
| Key | Label | Notes |
|---|---|---|
| file_no | File No. | e.g. GEXCOM/AE/INV/GST/0000/2026-AE |
| case_name | Case Name | M/s ... |
| gstin | GSTIN | 15 characters, checksum validated |
| address | Premises address | |
| case_premises | (computed) | `{case_name} (GSTIN- {gstin}), {address}` |
| agency | On behalf of | e.g. Anti-evasion, HQRS, CGST Commissioner, Nashik |
| office | Office | dropdown, or type a new one |

Office presets: **CGST Nashik**, **Income Tax JBP**, **CGST JBP**. A typed name is saved for reuse. Each preset stores department, city, agency line and **legal section wording**. The sample wording cites s.67(2) of the CGST Act, so it must not be reused for Income Tax cases. The Income Tax wording is to be supplied by the user; block generation for that preset until it is.

### 5.2 People
| Key | Label |
|---|---|
| party_name, party_role | Taxpayer / party name and role (Owner, Partner, Director...) |
| trade_name | Business name in signature blocks (defaults to case_name without "M/s") |
| officer_name, officer_designation, officer_office | Investigating / authorised / case officer |
| examiner_name, examiner_designation, examiner_company | DF analyst / lead examiner |

Officers and examiners are saved profiles. Seed examiners: Saransh Jhariya, Pranjal Panchawate (both Cyber Forensic Analyst, KCyber Experts Pvt. Ltd.). "Case officer" and "authorised officer" default to the same person and can differ.

### 5.3 Dates and times
| Key | Label | Used in |
|---|---|---|
| dos | Date of search | Part B, DECF |
| dop | Date of proceeding (defaults to dos) | Part B |
| coc_received_at | Received for imaging | Chain of Custody row 1 |
| coc_done_at | Imaging and backup done | Chain of Custody row 2 |
| extraction_start, extraction_end | Extraction start and end (may cross midnight) | Extraction Report |
| time_in, time_out | On site | Service Call Report |
| part_a_date | Part A date | Part A |
| total_hours | (computed from time_in and time_out, editable) | Service Call Report |

Dates are picked once and formatted per template (18.11.2026, 18-11-2026, 18/11/2026).

### 5.4 Evidence (repeatable list: add, remove, reorder)
Types:
1. Cloud Data
2. Mail Takeout
3. PetPooja
4. Tally
5. SAP
6. Busy
7. Android phone
8. iPhone
9. Laptop
10. MacBook
11. Desktop
12. HDD
13. SSD
14. SD card / Pen drive
15. Other (free text)

Groups: 4-6 accounting software; 12-14 storage devices.

Fields per item: type, description (Folder, Email...), name or identifier (folder name, Gmail ID...), make, model, serial no. / IMEI (devices), size and unit, MD5, SHA1, SHA256 (optional), imaging tool and version (default: Exterro FTK Imager), acquisition method, action taken.

The number of evidence items varies per case, so tables and blocks must grow and shrink. Nothing is hard-coded to two items. "Evidence no" (e.g. 1-2) is computed.

### 5.5 Storage copies
For **master** and **working** copy each: make, model, size (GB), serial no.

### 5.6 Service Call Report only
job_form_no, checkboxes (Data Acquisition, Data Extraction, Data Analysis, Data Recovery, Data Raw Backup, Email Backup, Cloud Acquisition, Other Works), action taken per device, total devices imaged (computed), pendrives used by size, split into issued by KCyber and issued by department (totals computed), examiner time in/out.

### 5.7 Form options (tick boxes)
System state (On / Off / Hibernation / N.A.), visible on screen, volatile memory collected, shutdown type, encryption (Yes/No and software), evidence handling (Seizure / Previewing / Backup & Imaging), source device type (Part A), ownership (Owned / Maintained / Managed / Operated), hash algorithms (derived from the hashes entered).

## 6. Field map per document
| Document | Fields |
|---|---|
| Part B | file_no, case_name, case_premises, date, agency, evidence list with MD5/SHA1/size/tool, examiner, dop, master and working copy (make, model, size, serial), signature blocks: examiner, officer, taxpayer |
| Chain of Custody | file_no, case_name, case_premises, date, time, evidence description, two custody rows (received from, received by, date, time). Row 1: officer to examiner. Row 2: examiner to officer |
| Evidence Collection Form | evidence list, case_name and premises, party, officer, examiner details, dos, address, evidence info (description, size), FTK version, MD5 and SHA1, master and working copy, tick boxes, three signature blocks |
| Part A | party name and role, case_name, GSTIN, address, evidence (description, info, size), software used, MD5 and SHA1 per item, date, place, taxpayer and IO signature blocks |
| Extraction Report | file_no, case_name, case_premises, date or date range, start, end, evidence description, evidence no, remarks, working copy (make, model, size, serial), examiner and IO signatures |
| Labels | Master and Working: model and size, serial no., case_name, GSTIN, address, particulars (image of each item, extraction of each item, with size) |
| Service Call Report | job_form_no, case_name, date and time in/out, case officer, authorised officer, party, address, works performed, device table (sr no, category, details, action), devices imaged, hours, pendrive table, examiner with time stamp, lead examiner, officer |

## 7. Validation (before generating)
Errors (block generation):
- Required field empty
- MD5 not 32 hex characters; SHA1 not 40; SHA256 not 64
- **Same hash on two different evidence items** (this exists in the sample set)
- GSTIN format or checksum wrong
- End before start (after allowing for midnight)
- Any `{{placeholder}}` left in an output

Warnings (user can override, override is logged):
- Party or business name spelled differently between fields
- Extraction starts before imaging is recorded as done
- Master and working serial numbers identical

A review screen shows all values side by side before generation.

## 8. Features
**Must (v1):** **FTK Imager log import** (read the log file and fill MD5, SHA1, size, tool version; show the values for confirmation; never overwrite a typed value silently), **officer, examiner and office profile manager**, single-entry dashboard, dropdowns with "Other", dynamic evidence list, all 7 documents, DOCX and PDF output, save/load/duplicate case, validation, per-case output folder `output/<date>_<case>/`, app logo and icon, "Developed by Saransh Jhariya" in the dashboard footer, About box and source file headers.

**Should (v1.1):** **LaTeX renderer** (PDF output, same data model, forms redrawn in LaTeX); compute MD5/SHA1/SHA256 from a selected file; case history with search; backup and restore.

**Could (later):** **Final analysis report** (needs a sample from the user); GSTIN lookup (offline list), label sheet sizes, QR code on labels, ZIP export with a manifest of output hashes, app password and encrypted database, Windows installer.

## 9. Success criteria
- A new two-item case is entered and all documents generated in under 5 minutes.
- No value from a previous case appears in any output.
- A case with 1 item and one with 6 items both lay out correctly.
- Output matches the current format on visual comparison.

## 10. Known template issues to fix
- Part B title reads "BHARTIYA SAKSHA ADHINIYAM"; the Act is the **Bharatiya Sakshya Adhiniyam**. There is also a stray "]" after "(BSA)".
- "Sanskriti" and "Sanskruti" are both used in the Hotel Sanskriti set.
- "Pavitrum" and "Pavitram" are both used in the Service Call Report.

## 11. Open decisions
- A sample FTK Imager log (with dummy data) to build the import against.
- A sample final analysis report, for later.
- Income Tax legal wording and template variants.
