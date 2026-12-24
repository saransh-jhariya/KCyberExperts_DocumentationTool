"""Generate clean, Jinja-tagged DOCX templates for Forensic Documentation Tool.

Developed by Saransh Jhariya.

Zero real case data is included. Templates reproduce the exact structure, wording,
margins, page orientations, borders, and typography of the reference forms, with
clean single-run Jinja tags and `{%tr for ... %}` table row loops.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "templates" / "cgst"

BODY_FONT = "Times New Roman"
SYM_FONT = "Segoe UI Symbol"
ALT_FONT = "Arial"


def _set_run_font(run, name: str = BODY_FONT, size: float = 10.5, bold: bool = False, italic: bool = False, color: tuple[int, int, int] = (0, 0, 0)):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:cs"), name)


def _add_p(container, text: str = "", size: float = 10.5, bold: bool = False, italic: bool = False,
           align=WD_ALIGN_PARAGRAPH.LEFT, space_before: float = 0, space_after: float = 3,
           font: str = BODY_FONT, line_spacing: float = 1.15):
    p = container.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        _set_run_font(r, font, size, bold, italic)
    return p


def _add_mixed(p, parts: list[tuple], default_size: float = 10.5, default_font: str = BODY_FONT):
    """parts: list of (text, bold) or (text, bold, font) or (text, bold, font, size)."""
    for item in parts:
        text = item[0]
        bold = item[1] if len(item) > 1 else False
        font = item[2] if len(item) > 2 else default_font
        size = item[3] if len(item) > 3 else default_size
        r = p.add_run(text)
        _set_run_font(r, font, size, bold)
    return p


def _set_cell_text(cell, text: str, size: float = 9.5, bold: bool = False,
                   align=WD_ALIGN_PARAGRAPH.LEFT, font: str = BODY_FONT,
                   space_before: float = 1, space_after: float = 1):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.1
    if text:
        r = p.add_run(text)
        _set_run_font(r, font, size, bold)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    return p


def _set_cell_lines(cell, lines: list[list[tuple]], size: float = 9.5,
                    align=WD_ALIGN_PARAGRAPH.LEFT, default_font: str = BODY_FONT):
    cell.text = ""
    for i, parts in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.12
        _add_mixed(p, parts, default_size=size, default_font=default_font)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def _shade_cell(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def _set_table_borders(table, color: str = "222222", sz: str = "4", inside: bool = True):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    inner_val = "single" if inside else "none"
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="{inner_val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="{inner_val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def _set_cell_margins(table, top: int = 70, bottom: int = 70, left: int = 100, right: int = 100):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblCellMar")):
        tblPr.remove(old)
    mar = parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        f'  <w:top w:w="{top}" w:type="dxa"/>'
        f'  <w:left w:w="{left}" w:type="dxa"/>'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'  <w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tblCellMar>'
    )
    tblPr.append(mar)


def _set_col_widths(table, widths_inches: list[float]):
    table.autofit = False
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    total_dxa = sum(int(w * 1440) for w in widths_inches)
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for w in widths_inches:
            tblGrid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{int(w * 1440)}"/>'))
    for row in table.rows:
        for idx, w in enumerate(widths_inches):
            if idx < len(row.cells):
                row.cells[idx].width = Inches(w)


def _new_doc(width: float = 8.27, height: float = 11.69, left: float = 0.49, right: float = 0.49,
             top: float = 0.35, bottom: float = 0.30, landscape: bool = False) -> Document:
    doc = Document()
    sec = doc.sections[0]
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width = Inches(width)
    sec.page_height = Inches(height)
    sec.left_margin = Inches(left)
    sec.right_margin = Inches(right)
    sec.top_margin = Inches(top)
    sec.bottom_margin = Inches(bottom)
    style = doc.styles["Normal"]
    style.font.name = BODY_FONT
    style.font.size = Pt(10.5)
    return doc


def _add_storage_table(doc: Document, widths: list[float] | None = None):
    widths = widths or [3.64, 3.65]
    t = doc.add_table(rows=3, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t)
    _set_cell_margins(t, top=60, bottom=60, left=100, right=100)
    _set_cell_text(t.cell(0, 0), "Master Copy Storage Device", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(0, 1), "Working Copy Storage Device", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t.cell(0, 0), "EAEAEA")
    _shade_cell(t.cell(0, 1), "EAEAEA")
    _set_cell_lines(t.cell(1, 0), [
        [("Make: ", True), ("{{ master.make }}", False)],
        [("Model: ", True), ("{{ master.model }}", False)],
        [("Size: ", True), ("{{ master.size_gb }} GB", False)],
    ], 9.5)
    _set_cell_lines(t.cell(1, 1), [
        [("Make: ", True), ("{{ working.make }}", False)],
        [("Model: ", True), ("{{ working.model }}", False)],
        [("Size: ", True), ("{{ working.size_gb }} GB", False)],
    ], 9.5)
    _set_cell_lines(t.cell(2, 0), [[("Sr. No.: ", True), ("{{ master.serial_no }}", False)]], 9.5)
    _set_cell_lines(t.cell(2, 1), [[("Sr. No.: ", True), ("{{ working.serial_no }}", False)]], 9.5)
    _set_col_widths(t, widths)
    return t


def _add_3_sig_table(doc: Document, widths: list[float] | None = None):
    widths = widths or [2.43, 2.43, 2.43]
    t = doc.add_table(rows=2, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t)
    _set_cell_margins(t, top=60, bottom=60, left=80, right=80)
    _set_cell_text(t.cell(0, 0), "Examiner’s Signature", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(0, 1), "Investigation Officer", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(0, 2), "Taxpayer Signature", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t.cell(0, 0), "F2F2F2")
    _shade_cell(t.cell(0, 1), "F2F2F2")
    _shade_cell(t.cell(0, 2), "F2F2F2")
    _set_cell_lines(t.cell(1, 0), [
        [("", False)],
        [("", False)],
        [("{{ examiner.salutation_name }}", True)],
        [("{{ examiner.designation }}", False)],
        [("{{ examiner.company }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(1, 1), [
        [("", False)],
        [("", False)],
        [("{{ officer.salutation_name }}", True)],
        [("{{ officer.designation }},", False)],
        [("{{ officer.office }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(1, 2), [
        [("", False)],
        [("", False)],
        [("{{ party.name }},", True)],
        [("{{ party.role }}", False)],
        [("{{ party.trade_name }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_col_widths(t, widths)
    return t


def build_part_b() -> None:
    doc = _new_doc(top=0.35, bottom=0.30)
    _add_p(doc, "CERTIFICATE U/S 63 (4) (c) OF THE BHARATIYA SAKSHYA ADHINIYAM, 2023 (BSA)",
           12.5, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    _add_p(doc, "PART B", 12, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

    _add_mixed(_add_p(doc, space_after=3), [("File No- ", True), ("{{ file_no }}", False)])
    _add_mixed(_add_p(doc, space_after=3), [("Case Name: ", True), ("{{ case_name }}", False)])
    _add_mixed(_add_p(doc, space_after=8), [("Case Premises: ", True), ("{{ case_premises }}.", False)])

    _add_mixed(_add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=8), [
        ("This is to certify that following digital evidences has been analyzed by the professionals of "
         "{{ examiner.company_full }}, {{ company_city }}, on behalf of ", False),
        ("{{ agency }}", True),
        (". The following digital evidence was in the custody of the officer during the search action conducted on ", False),
        ("{{ dos_dot }}.", True),
    ])

    t = doc.add_table(rows=4, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t)
    _set_cell_margins(t, top=55, bottom=55, left=90, right=90)
    _set_cell_text(t.cell(0, 0), "Sr.No", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(0, 1), "Imaging of Particulars", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t.cell(0, 0), "EAEAEA")
    _shade_cell(t.cell(0, 1), "EAEAEA")
    # Loop start row
    _set_cell_text(t.cell(1, 0), "{%tr for e in evidence %}", 8, False)
    _set_cell_text(t.cell(1, 1), "", 8, False)
    # Loop body row
    _set_cell_text(t.cell(2, 0), "{{ e.sr_no }}", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(2, 1), [
        [("Description: ", True), ("{{ e.description }}", False)],
        [("{{ e.identifier_label }}: ", True), ("{{ e.identifier_value }}", False)],
        [("Size: ", True), ("{{ e.size_display }}", False)],
        [("Hash Value: MD5: ", True), ("{{ e.md5 }}", False, "Courier New", 8.5)],
        [("Hash Value: SHA 1: ", True), ("{{ e.sha1 }}", False, "Courier New", 8.5)],
        [("{% if e.sha256 %}Hash Value: SHA 256: {{ e.sha256 }}{% endif %}", False, "Courier New", 8.0)],
        [("Imaging and Hashing Tool: ", True), ("{{ e.tool_display }}", False)],
    ], 9.0)
    # Loop end row
    _set_cell_text(t.cell(3, 0), "{%tr endfor %}", 8, False)
    _set_cell_text(t.cell(3, 1), "", 8, False)
    _set_col_widths(t, [0.75, 6.54])

    _add_mixed(_add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=10, space_after=4), [
        ("Accordingly, I, ", False),
        ("{{ examiner.salutation_name }}", True),
        (", certify that the above-mentioned particulars were inventoried and in the custody of the officer "
         "during the proceeding’s ", False),
        ("{{ legal_section_wording }}", False),
        (", in the above-mentioned office premises. (D.O.P.: ", False),
        ("{{ dop_dot }}", True),
        (")", False),
    ])
    _add_p(doc, "In the device with the following details.", 10.5, space_after=6)
    _add_storage_table(doc)

    _add_p(
        doc,
        "I certify that above data backup is a true and identical copy / reproductions of electronic record. "
        "I further state that the previously mentioned devices and technologies are utilized by me and my staff "
        "members were operating properly and there is no distortion in the accuracy of the contents of the backup "
        "taken during the aforementioned proceedings.",
        10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=10, space_after=8,
    )
    _add_p(
        doc,
        "This certificate, therefore, is sufficient and in compliance of Section 63 (4) (c) of the Bharatiya "
        "Sakshya Adhiniyam, 2023 (BSA).",
        10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=14,
    )
    _add_3_sig_table(doc)
    doc.save(OUT_DIR / "part_b.docx")


def build_chain_of_custody() -> None:
    doc = _new_doc(top=0.40, bottom=0.35)
    _add_p(doc, "Chain of Custody Form", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)

    t = doc.add_table(rows=7, cols=6)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t)
    _set_cell_margins(t, top=75, bottom=75, left=80, right=80)

    # Row 0: merged header info
    c0 = t.cell(0, 0).merge(t.cell(0, 5))
    _set_cell_lines(c0, [
        [("File No- ", True), ("{{ file_no }}", False)],
        [("Case Name: ", True), ("{{ case_name }}", False)],
        [("Case Premises: ", True), ("{{ case_premises }}.", False)],
    ], 10)

    # Row 1: Date | Time
    c_date = t.cell(1, 0).merge(t.cell(1, 2))
    c_time = t.cell(1, 3).merge(t.cell(1, 5))
    _set_cell_lines(c_date, [[("Date: ", True), ("{{ coc_received_date_dash }}", False)]], 10)
    _set_cell_lines(c_time, [[("Time: ", True), ("{{ coc_received_time_12 }}", False)]], 10)

    # Row 2: Description of evidence
    c_desc = t.cell(2, 0).merge(t.cell(2, 5))
    c_desc.text = ""
    p0 = c_desc.paragraphs[0]
    p0.paragraph_format.space_after = Pt(2)
    _add_mixed(p0, [("Description of Evidence:", True)], 10)
    p_s = c_desc.add_paragraph()
    p_s.paragraph_format.space_before = Pt(0)
    p_s.paragraph_format.space_after = Pt(0)
    _set_run_font(p_s.add_run("{%p for e in evidence %}"), size=9.5)
    p_b = c_desc.add_paragraph()
    p_b.paragraph_format.space_before = Pt(1)
    p_b.paragraph_format.space_after = Pt(2)
    _add_mixed(p_b, [
        ("{{ e.sr_no }}. Description: ", True),
        ("{{ e.description }}, {{ e.identifier_label }}: {{ e.identifier_value }}, Size: {{ e.size_display }}", False),
    ], 9.5)
    p_e = c_desc.add_paragraph()
    p_e.paragraph_format.space_before = Pt(0)
    p_e.paragraph_format.space_after = Pt(0)
    _set_run_font(p_e.add_run("{%p endfor %}"), size=9.5)

    # Row 3: Section banner
    c_sec = t.cell(3, 0).merge(t.cell(3, 5))
    _set_cell_text(c_sec, "Chain of Custody", 10.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(c_sec, "EAEAEA")

    # Row 4: Column headers
    headers = ["Reason/\nAction", "Received\nFrom", "Received\nBy", "Date", "Time", "Sign of\nReceiver"]
    for idx, h in enumerate(headers):
        _set_cell_text(t.cell(4, idx), h, 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
        _shade_cell(t.cell(4, idx), "F2F2F2")

    # Row 5: Officer -> Examiner
    _set_cell_text(t.cell(5, 0), "Forensic Imaging & Backup", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(5, 1), [
        [("{{ officer.salutation_name }}", True)],
        [("{{ officer.designation }},", False)],
        [("{{ officer.office }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(5, 2), [
        [("{{ examiner.salutation_name }}", True)],
        [("{{ examiner.designation }}", False)],
        [("{{ examiner.company }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(5, 3), "{{ coc_received_date_slash }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(5, 4), "{{ coc_received_time_12_lower }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(5, 5), "\n\n", 9.0)

    # Row 6: Examiner -> Officer
    _set_cell_text(t.cell(6, 0), "Forensic Imaging & Backup Done", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(6, 1), [
        [("{{ examiner.salutation_name }}", True)],
        [("{{ examiner.designation }}", False)],
        [("{{ examiner.company }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t.cell(6, 2), [
        [("{{ officer.salutation_name }}", True)],
        [("{{ officer.designation }},", False)],
        [("{{ officer.office }}", False)],
    ], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(6, 3), "{{ coc_done_date_slash }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(6, 4), "{{ coc_done_time_12_lower }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(6, 5), "\n\n", 9.0)

    _set_col_widths(t, [1.15, 1.65, 1.65, 0.92, 0.87, 1.05])
    doc.save(OUT_DIR / "chain_of_custody.docx")


def build_decf() -> None:
    doc = _new_doc(top=0.35, bottom=0.30)
    t_title = doc.add_table(rows=1, cols=1)
    t_title.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_title)
    _set_cell_text(t_title.cell(0, 0), "Digital Evidence Collection Form", 13, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t_title.cell(0, 0), "EAEAEA")
    _set_col_widths(t_title, [7.29])

    # Case details table
    t1 = doc.add_table(rows=6, cols=2)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t1)
    _set_cell_margins(t1, top=45, bottom=45, left=80, right=80)

    c_hdr = t1.cell(0, 0).merge(t1.cell(0, 1))
    c_hdr.text = ""
    ph = c_hdr.paragraphs[0]
    _add_mixed(ph, [("Hash Value report of the following devices:", True)], 9.5)
    p_s = c_hdr.add_paragraph()
    p_s.paragraph_format.space_before = Pt(0); p_s.paragraph_format.space_after = Pt(0)
    _set_run_font(p_s.add_run("{%p for e in evidence %}"), size=9.0)
    p_i = c_hdr.add_paragraph()
    p_i.paragraph_format.space_before = Pt(0); p_i.paragraph_format.space_after = Pt(1)
    _add_mixed(p_i, [("{{ e.sr_no }}. Description: {{ e.description }} — {{ e.identifier_label }}: {{ e.identifier_value }}", False)], 9.0)
    p_e = c_hdr.add_paragraph()
    p_e.paragraph_format.space_before = Pt(0); p_e.paragraph_format.space_after = Pt(0)
    _set_run_font(p_e.add_run("{%p endfor %}"), size=9.0)

    for r_idx, label, tag in [
        (1, "Name of the Case: ", "{{ case_premises }}."),
        (2, "Name of Party: ", "{{ party.full_line }}"),
        (3, "Name of Authorized Officer: ", "{{ officer.full_line }}"),
        (4, "Examiner’s Name and Details: ", "{{ examiner.salutation_name }}, {{ examiner.designation }}, {{ examiner.company_full }}."),
    ]:
        cell = t1.cell(r_idx, 0).merge(t1.cell(r_idx, 1))
        _set_cell_lines(cell, [[(label, True), (tag, False)]], 9.0)

    _set_cell_lines(t1.cell(5, 0), [[("DOS: ", True), ("{{ dos_slash }}", False)]], 9.0)
    _set_cell_text(t1.cell(5, 1), "{{ case_premises }}.", 9.0)
    _set_col_widths(t1, [1.55, 5.74])

    # Evidence info banner + system state
    t2 = doc.add_table(rows=3, cols=3)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t2)
    _set_cell_margins(t2, top=40, bottom=40, left=80, right=80)
    c_ei = t2.cell(0, 0).merge(t2.cell(0, 2))
    _set_cell_text(c_ei, "Evidence Information", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(c_ei, "EAEAEA")
    _set_cell_text(t2.cell(1, 0), "System State", 9.0, True, WD_ALIGN_PARAGRAPH.CENTER)
    c_vis = t2.cell(1, 1).merge(t2.cell(1, 2))
    _set_cell_lines(c_vis, [[("If Switched On, what is visible on Screen? ", True), ("{{ options.visible_on_screen }}", False)]], 9.0)
    _set_cell_lines(t2.cell(2, 0), [[("{{ cb.sys_on }}", False, SYM_FONT), (" On", False)]], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t2.cell(2, 1), [[("{{ cb.sys_off }}", False, SYM_FONT), (" Off", False)]], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t2.cell(2, 2), [[("{{ cb.sys_hibernation }}", False, SYM_FONT), (" Hibernation / Sleep", False)]], 9.0, WD_ALIGN_PARAGRAPH.CENTER)
    _set_col_widths(t2, [2.43, 2.43, 2.43])

    # Dynamic evidence info rows
    t_ev = doc.add_table(rows=3, cols=3)
    t_ev.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_ev)
    _set_cell_margins(t_ev, top=40, bottom=40, left=80, right=80)
    _set_cell_text(t_ev.cell(0, 0), "{%tr for e in evidence %}", 7.5)
    _set_cell_text(t_ev.cell(0, 1), "", 7.5)
    _set_cell_text(t_ev.cell(0, 2), "", 7.5)
    _set_cell_lines(t_ev.cell(1, 0), [
        [("Evidence {{ e.sr_no }}: Description: {{ e.description }}", True)],
        [("{{ e.identifier_label }}: {{ e.identifier_value }}", False)],
    ], 8.5)
    _set_cell_lines(t_ev.cell(1, 1), [
        [("{% if e.make %}Make: {{ e.make }}{% else %}Description: {{ e.description }}{% endif %}", False)],
        [("{{ e.identifier_label }}: {{ e.identifier_value }}", False)],
    ], 8.5)
    _set_cell_lines(t_ev.cell(1, 2), [[("Size: ", True), ("{{ e.size_display }}", False)]], 8.5, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t_ev.cell(2, 0), "{%tr endfor %}", 7.5)
    _set_cell_text(t_ev.cell(2, 1), "", 7.5)
    _set_cell_text(t_ev.cell(2, 2), "", 7.5)
    _set_col_widths(t_ev, [2.95, 2.95, 1.39])

    # Options table
    t_opt = doc.add_table(rows=7, cols=3)
    t_opt.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_opt)
    _set_cell_margins(t_opt, top=40, bottom=40, left=80, right=80)
    c_vol = t_opt.cell(0, 0).merge(t_opt.cell(0, 2))
    _set_cell_lines(c_vol, [[("Whether volatile Memory / RAM Memory was collected? ", True), ("{{ options.volatile_memory_collected }}", False)]], 9.0)
    _set_cell_text(t_opt.cell(1, 0), "Shut Down Type", 9.0, True)
    c_sd = t_opt.cell(1, 1).merge(t_opt.cell(1, 2))
    _set_cell_lines(c_sd, [[
        ("{{ cb.shutdown_normal }}", False, SYM_FONT), (" Normal     ", False),
        ("{{ cb.shutdown_power }}", False, SYM_FONT), (" Power Plug pulled     ", False),
        ("{{ cb.shutdown_battery }}", False, SYM_FONT), (" Battery Removed", False),
    ]], 9.0)
    c_enc1 = t_opt.cell(2, 0).merge(t_opt.cell(2, 1))
    _set_cell_lines(c_enc1, [[
        ("Is the suspected media encrypted?   ", True),
        ("{{ cb.encrypted_yes }}", False, SYM_FONT), (" Yes   ", False),
        ("{{ cb.encrypted_no }}", False, SYM_FONT), (" No", False),
    ]], 9.0)
    _set_cell_lines(t_opt.cell(2, 2), [[("Encryption Software: ", True), ("{{ options.encryption_software }}", False)]], 8.5)
    _set_cell_text(t_opt.cell(3, 0), "Evidence Handling:", 9.0, True)
    c_eh = t_opt.cell(3, 1).merge(t_opt.cell(3, 2))
    _set_cell_lines(c_eh, [[
        ("{{ cb.handle_seizure }}", False, SYM_FONT), (" Seizure     ", False),
        ("{{ cb.handle_preview }}", False, SYM_FONT), (" Forensic Previewing     ", False),
        ("{{ cb.handle_imaging }}", False, SYM_FONT), (" Backup & Imaging", False),
    ]], 9.0)
    c_sw = t_opt.cell(4, 0).merge(t_opt.cell(4, 2))
    _set_cell_lines(c_sw, [
        [("Details of Imaging Software/Version to be Given for above mention devices:", True)],
        [("{{ imaging_tools_summary }}", False)],
    ], 9.0)
    _set_cell_text(t_opt.cell(5, 0), "Is the Hash Value Calculated?", 9.0, True)
    c_alg_h = t_opt.cell(5, 1).merge(t_opt.cell(5, 2))
    _set_cell_text(c_alg_h, "Algorithm:", 9.0, True)
    _set_cell_lines(t_opt.cell(6, 0), [[
        ("{{ cb.hash_yes }}", False, SYM_FONT), (" Yes     ", False),
        ("{{ cb.hash_no }}", False, SYM_FONT), (" No", False),
    ]], 9.0)
    c_alg = t_opt.cell(6, 1).merge(t_opt.cell(6, 2))
    _set_cell_lines(c_alg, [[
        ("{{ cb.algo_md5 }}", False, SYM_FONT), (" MD5     ", False),
        ("{{ cb.algo_sha1 }}", False, SYM_FONT), (" SHA1     ", False),
        ("{{ cb.algo_sha256 }}", False, SYM_FONT), (" SHA-256     ", False),
        ("{{ cb.algo_other }}", False, SYM_FONT), (" Others", False),
    ]], 9.0)
    _set_col_widths(t_opt, [2.20, 2.55, 2.54])

    # Dynamic hash value table
    t_hash = doc.add_table(rows=3, cols=2)
    t_hash.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_hash)
    _set_cell_margins(t_hash, top=40, bottom=40, left=80, right=80)
    _set_cell_text(t_hash.cell(0, 0), "{%tr for e in evidence %}", 7.5)
    _set_cell_text(t_hash.cell(0, 1), "", 7.5)
    _set_cell_lines(t_hash.cell(1, 0), [
        [("Evidence {{ e.sr_no }}: Description: {{ e.description }}", True)],
        [("{{ e.identifier_label }}: {{ e.identifier_value }}", False)],
    ], 8.5)
    _set_cell_lines(t_hash.cell(1, 1), [
        [("MD5 checksum: ", True), ("{{ e.md5 }}", False, "Courier New", 8.0)],
        [("SHA1 checksum: ", True), ("{{ e.sha1 }}", False, "Courier New", 8.0)],
        [("{% if e.sha256 %}SHA-256 checksum: {{ e.sha256 }}{% endif %}", False, "Courier New", 7.5)],
    ], 8.0)
    _set_cell_text(t_hash.cell(2, 0), "{%tr endfor %}", 7.5)
    _set_cell_text(t_hash.cell(2, 1), "", 7.5)
    _set_col_widths(t_hash, [2.75, 4.54])

    _add_p(doc, "", 6, space_after=4)
    _add_storage_table(doc)
    _add_p(doc, "", 6, space_after=4)
    _add_3_sig_table(doc)
    doc.save(OUT_DIR / "decf.docx")


def build_part_a() -> None:
    doc = _new_doc(top=0.38, bottom=0.35)
    _add_p(doc, "The Bharatiya Sakshya Adhiniyam, 2023 The Schedule", 12, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    _add_p(doc, "[See section 63(4)(c)]", 10.5, False, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    _add_p(doc, "Certificate Part A", 12, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    _add_p(doc, "(To be filled by the Party)", 10, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

    _add_mixed(_add_p(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6), [
        ("I, ", False),
        ("{{ party.name }}, {{ party.role }}", True),
        (", of ", False),
        ("{{ case_premises }}", True),
        (", do hereby solemnly affirm and sincerely state and submit as follows:", False),
    ])
    _add_p(doc, "I have produced electronic record/output of the digital record taken from the following device/digital record source (tick mark): -", 10, space_after=4)
    _add_mixed(_add_p(doc, space_after=2), [
        ("Computer / Storage Media ", False), ("{{ cb.src_computer }}", False, SYM_FONT),
        ("   DVR ", False), ("{{ cb.src_dvr }}", False, SYM_FONT),
        ("   Mobile ", False), ("{{ cb.src_mobile }}", False, SYM_FONT),
        ("   Flash Drive ", False), ("{{ cb.src_flash }}", False, SYM_FONT),
        ("   CD/DVD ", False), ("{{ cb.src_cddvd }}", False, SYM_FONT),
        ("   Server ", False), ("{{ cb.src_server }}", False, SYM_FONT),
        ("   Cloud ", False), ("{{ cb.src_cloud }}", False, SYM_FONT),
    ], default_size=9.5)
    _add_mixed(_add_p(doc, space_after=6), [
        ("Other ", False), ("{{ cb.src_other }}", False, SYM_FONT),
        ("   Other: {{ options.source_device_other }}", False),
    ], default_size=9.5)

    # Dynamic evidence table
    t_ev = doc.add_table(rows=3, cols=2)
    t_ev.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_ev)
    _set_cell_margins(t_ev, top=40, bottom=40, left=80, right=80)
    _set_cell_text(t_ev.cell(0, 0), "{%tr for e in evidence %}", 7.5)
    _set_cell_text(t_ev.cell(0, 1), "", 7.5)
    _set_cell_lines(t_ev.cell(1, 0), [
        [("Evidence {{ e.sr_no }}: Description: {{ e.description }}", True)],
        [("{{ e.identifier_label }}: {{ e.identifier_value }}", False)],
    ], 9.0)
    _set_cell_lines(t_ev.cell(1, 1), [
        [("{% if e.make %}Make: {{ e.make }}{% else %}Description: {{ e.description }}{% endif %}", False)],
        [("{{ e.identifier_label }}: {{ e.identifier_value }}", False)],
        [("Size: {{ e.size_display }}", False)],
    ], 9.0)
    _set_cell_text(t_ev.cell(2, 0), "{%tr endfor %}", 7.5)
    _set_cell_text(t_ev.cell(2, 1), "", 7.5)
    _set_col_widths(t_ev, [3.64, 3.65])

    t_eh = doc.add_table(rows=2, cols=1)
    t_eh.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_eh)
    _set_cell_margins(t_eh, top=45, bottom=45, left=80, right=80)
    _set_cell_lines(t_eh.cell(0, 0), [[
        ("Evidence Handling:     ", True),
        ("{{ cb.handle_seizure }}", False, SYM_FONT), (" Seizure          ", False),
        ("{{ cb.handle_preview }}", False, SYM_FONT), (" Forensic Previewing          ", False),
        ("{{ cb.handle_imaging }}", False, SYM_FONT), (" Backup & Imaging", False),
    ]], 9.5)
    _set_cell_lines(t_eh.cell(1, 0), [
        [("Details of Imaging Software alongwith its version to be given for above mention devices:", True)],
        [("{{ imaging_tools_summary }}", False)],
    ], 9.5)
    _set_col_widths(t_eh, [7.29])

    _add_p(
        doc,
        "The digital device or the digital record source was under the lawful control for regularly creating, "
        "storing or processing information for the purposes of carrying out regular activities and during this "
        "period, the computer or the communication device was working properly and the relevant information was "
        "regularly fed into the computer during the ordinary course of business.",
        9.8, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=6, space_after=5,
    )
    _add_p(
        doc,
        "If the computer/digital device at any point of time was not working properly or out of operation, then "
        "it has not affected the electronic/digital record or its accuracy. The digital device or the source of "
        "the digital record is: -",
        9.8, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=4,
    )
    # Clean ownership checkboxes (no black shading bug!)
    _add_mixed(_add_p(doc, space_after=6), [
        ("Owned ", False), ("{{ cb.own_owned }}", False, SYM_FONT),
        ("   Maintained ", False), ("{{ cb.own_maintained }}", False, SYM_FONT),
        ("   Managed ", False), ("{{ cb.own_managed }}", False, SYM_FONT),
        ("   Operated ", False), ("{{ cb.own_operated }}", False, SYM_FONT),
        ("     by me (select as applicable).", False),
    ], default_size=9.8)

    _add_p(doc, "I state that the HASH value/s of the electronic/digital record/s is", 9.8, space_after=4)

    t_hc = doc.add_table(rows=2, cols=1)
    t_hc.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_hc)
    _set_cell_margins(t_hc, top=40, bottom=40, left=80, right=80)
    _set_cell_lines(t_hc.cell(0, 0), [[
        ("Is the hash value calculated:          ", True),
        ("{{ cb.hash_yes }}", False, SYM_FONT), (" Yes                    ", False),
        ("{{ cb.hash_no }}", False, SYM_FONT), (" No", False),
    ]], 9.5)
    _set_cell_lines(t_hc.cell(1, 0), [[
        ("Hash algorithm used:          ", True),
        ("{{ cb.algo_md5 }}", False, SYM_FONT), (" MD5          ", False),
        ("{{ cb.algo_sha1 }}", False, SYM_FONT), (" SHA-1          ", False),
        ("{{ cb.algo_sha256 }}", False, SYM_FONT), (" SHA-256          ", False),
        ("{{ cb.algo_other }}", False, SYM_FONT), (" Others", False),
    ]], 9.5)
    _set_col_widths(t_hc, [7.29])

    t_h = doc.add_table(rows=3, cols=2)
    t_h.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_h)
    _set_cell_margins(t_h, top=40, bottom=40, left=80, right=80)
    _set_cell_text(t_h.cell(0, 0), "{%tr for e in evidence %}", 7.5)
    _set_cell_text(t_h.cell(0, 1), "", 7.5)
    _set_cell_lines(t_h.cell(1, 0), [
        [("Evidence {{ e.sr_no }}: Description: {{ e.description }}", True)],
        [("{{ e.identifier_label }}: {{ e.identifier_value }}", False)],
    ], 8.5)
    _set_cell_lines(t_h.cell(1, 1), [
        [("MD5 checksum: ", True), ("{{ e.md5 }}", False, "Courier New", 8.0)],
        [("SHA1 checksum: ", True), ("{{ e.sha1 }}", False, "Courier New", 8.0)],
        [("{% if e.sha256 %}SHA-256 checksum: {{ e.sha256 }}{% endif %}", False, "Courier New", 7.5)],
    ], 8.0)
    _set_cell_text(t_h.cell(2, 0), "{%tr endfor %}", 7.5)
    _set_cell_text(t_h.cell(2, 1), "", 7.5)
    _set_col_widths(t_h, [2.75, 4.54])

    _add_p(doc, "obtained through the following algorithm: -", 9.8, space_before=5, space_after=2)
    _add_mixed(_add_p(doc, space_after=1), [("SHA1: ", True), ("{{ cb.algo_sha1 }}", False, SYM_FONT)], 9.5)
    _add_mixed(_add_p(doc, space_after=1), [("SHA256: ", True), ("{{ cb.algo_sha256 }}", False, SYM_FONT)], 9.5)
    _add_mixed(_add_p(doc, space_after=1), [("MD5: ", True), ("{{ cb.algo_md5 }}", False, SYM_FONT)], 9.5)
    _add_mixed(_add_p(doc, space_after=3), [("Other: ", True), ("{{ cb.algo_other }}", False, SYM_FONT), (" (Legally acceptable standard)", False)], 9.5)
    _add_p(doc, "(Hash report to be enclosed with the certificate)", 9.5, italic=True, space_after=6)
    _add_mixed(_add_p(doc, space_after=2), [("Date: ", True), ("{{ part_a_date_slash }}", False)], 10)
    _add_mixed(_add_p(doc, space_after=16), [("Place: ", True), ("{{ case_premises }}.", False)], 10)

    t_sig = doc.add_table(rows=1, cols=2)
    t_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_sig, color="FFFFFF", sz="0", inside=False)
    _set_cell_lines(t_sig.cell(0, 0), [
        [("", False)],
        [("{{ officer.salutation_name }}", True)],
        [("{{ officer.designation }},", False)],
        [("{{ officer.office }}", False)],
    ], 9.5, WD_ALIGN_PARAGRAPH.LEFT)
    _set_cell_lines(t_sig.cell(0, 1), [
        [("", False)],
        [("{{ party.name }},", True)],
        [("{{ party.role }}", False)],
        [("{{ party.trade_name }}", False)],
    ], 9.5, WD_ALIGN_PARAGRAPH.RIGHT)
    _set_col_widths(t_sig, [3.64, 3.65])
    doc.save(OUT_DIR / "part_a.docx")


def build_extraction_report() -> None:
    doc = _new_doc(top=0.45, bottom=0.40)
    _add_p(doc, "Extraction Report", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)

    t = doc.add_table(rows=6, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t)
    _set_cell_margins(t, top=75, bottom=75, left=90, right=90)

    c0 = t.cell(0, 0).merge(t.cell(0, 2))
    _set_cell_lines(c0, [
        [("File No- ", True), ("{{ file_no }}", False)],
        [("Case Name: ", True), ("{{ case_name }}", False)],
        [("Case Premises: ", True), ("{{ case_premises }}.", False)],
    ], 10)

    _set_cell_lines(t.cell(1, 0), [[("Date: ", True), ("{{ extraction_date_display }}", False)]], 9.5)
    _set_cell_lines(t.cell(1, 1), [[("Start Time: ", True), ("{{ extraction_start_time }}", False)]], 9.5)
    _set_cell_lines(t.cell(1, 2), [[("End Time: ", True), ("{{ extraction_end_time }}", False)]], 9.5)

    c_desc = t.cell(2, 0).merge(t.cell(2, 2))
    c_desc.text = ""
    p0 = c_desc.paragraphs[0]
    _add_mixed(p0, [("Description of Evidence:", True)], 10)
    ps = c_desc.add_paragraph(); ps.paragraph_format.space_before = Pt(0); ps.paragraph_format.space_after = Pt(0)
    _set_run_font(ps.add_run("{%p for e in evidence %}"), size=9.5)
    pb = c_desc.add_paragraph(); pb.paragraph_format.space_before = Pt(1); pb.paragraph_format.space_after = Pt(2)
    _add_mixed(pb, [
        ("{{ e.sr_no }}. Description: ", True),
        ("{{ e.description }}, {{ e.identifier_label }}: {{ e.identifier_value }}, Size: {{ e.size_display }}", False),
    ], 9.5)
    pe = c_desc.add_paragraph(); pe.paragraph_format.space_before = Pt(0); pe.paragraph_format.space_after = Pt(0)
    _set_run_font(pe.add_run("{%p endfor %}"), size=9.5)

    c_rep = t.cell(3, 0).merge(t.cell(3, 2))
    _set_cell_text(c_rep, "Report", 11, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(c_rep, "EAEAEA")

    _set_cell_text(t.cell(4, 0), "Evidence no", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    c_rmk_h = t.cell(4, 1).merge(t.cell(4, 2))
    _set_cell_text(c_rmk_h, "Remark", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t.cell(4, 0), "F2F2F2")
    _shade_cell(c_rmk_h, "F2F2F2")

    _set_cell_text(t.cell(5, 0), "{{ evidence_no_range }}", 10.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    c_rmk = t.cell(5, 1).merge(t.cell(5, 2))
    _set_cell_lines(c_rmk, [
        [("The extracted data of evidence has been stored in a Working Copy, having details:", False)],
        [("Working Copy:", True)],
        [("Make: ", True), ("{{ working.make }}", False)],
        [("Model: ", True), ("{{ working.model }}", False)],
        [("Size: ", True), ("{{ working.size_gb }} GB", False)],
        [("Sr. No.: ", True), ("{{ working.serial_no }}", False)],
    ], 10)
    _set_col_widths(t, [2.35, 2.47, 2.47])

    _add_p(doc, "", 10, space_after=16)
    t_sig = doc.add_table(rows=2, cols=2)
    t_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t_sig)
    _set_cell_margins(t_sig, top=70, bottom=70, left=90, right=90)
    _set_cell_text(t_sig.cell(0, 0), "Examiner’s Signature", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t_sig.cell(0, 1), "Investigation Officer", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t_sig.cell(0, 0), "F2F2F2")
    _shade_cell(t_sig.cell(0, 1), "F2F2F2")
    _set_cell_lines(t_sig.cell(1, 0), [
        [("", False)], [("", False)],
        [("{{ examiner.salutation_name }}", True)],
        [("{{ examiner.designation }}", False)],
        [("{{ examiner.company }}", False)],
    ], 9.5, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_lines(t_sig.cell(1, 1), [
        [("", False)], [("", False)],
        [("{{ officer.salutation_name }}", True)],
        [("{{ officer.designation }},", False)],
        [("{{ officer.office }}", False)],
    ], 9.5, WD_ALIGN_PARAGRAPH.CENTER)
    _set_col_widths(t_sig, [3.64, 3.65])
    doc.save(OUT_DIR / "extraction_report.docx")


def _add_label_card(doc: Document, title: str, copy_var: str):
    t = doc.add_table(rows=5, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t, color="000000", sz="8")
    _set_cell_margins(t, top=80, bottom=80, left=140, right=140)
    _set_cell_text(t.cell(0, 0), title, 14, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t.cell(0, 0), "EAEAEA")
    _set_cell_text(
        t.cell(1, 0),
        f"{{{{ {copy_var}.make }}}} {{{{ {copy_var}.model }}}} ({{{{ {copy_var}.size_gb }}}} GB):  {{{{ {copy_var}.serial_no }}}}",
        11, True, WD_ALIGN_PARAGRAPH.CENTER,
    )
    _set_cell_text(t.cell(2, 0), "{{ case_premises }}.", 10, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t.cell(3, 0), "Particulars", 11, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t.cell(3, 0), "F2F2F2")

    c = t.cell(4, 0)
    c.text = ""
    p0 = c.paragraphs[0]
    p0.paragraph_format.space_after = Pt(0)
    _set_run_font(p0.add_run("{%p for e in evidence %}"), size=9.5)
    p1 = c.add_paragraph()
    p1.paragraph_format.space_before = Pt(1); p1.paragraph_format.space_after = Pt(1)
    _add_mixed(p1, [("Image of {{ e.short_label }} ({{ e.size_display }})", False)], 10)
    p2 = c.add_paragraph()
    p2.paragraph_format.space_before = Pt(0); p2.paragraph_format.space_after = Pt(0)
    _set_run_font(p2.add_run("{%p endfor %}"), size=9.5)
    p3 = c.add_paragraph()
    p3.paragraph_format.space_before = Pt(2); p3.paragraph_format.space_after = Pt(0)
    _set_run_font(p3.add_run("{%p if options.include_extraction_on_labels %}"), size=9.5)
    p4 = c.add_paragraph()
    p4.paragraph_format.space_before = Pt(0); p4.paragraph_format.space_after = Pt(0)
    _set_run_font(p4.add_run("{%p for e in evidence %}"), size=9.5)
    p5 = c.add_paragraph()
    p5.paragraph_format.space_before = Pt(1); p5.paragraph_format.space_after = Pt(1)
    _add_mixed(p5, [("Extraction of {{ e.short_label }} ({{ e.size_display }})", False)], 10)
    p6 = c.add_paragraph()
    p6.paragraph_format.space_before = Pt(0); p6.paragraph_format.space_after = Pt(0)
    _set_run_font(p6.add_run("{%p endfor %}"), size=9.5)
    p7 = c.add_paragraph()
    p7.paragraph_format.space_before = Pt(0); p7.paragraph_format.space_after = Pt(0)
    _set_run_font(p7.add_run("{%p endif %}"), size=9.5)

    _set_col_widths(t, [9.50])


def build_labels() -> None:
    # A4 Landscape matching original section 5
    doc = _new_doc(width=11.69, height=8.27, left=0.89, right=0.50, top=0.50, bottom=0.49, landscape=True)
    _add_label_card(doc, "Working Copy", "working")
    _add_p(doc, "", 12, space_after=18)
    _add_label_card(doc, "Master Copy", "master")
    doc.save(OUT_DIR / "labels.docx")


def build_service_call_report() -> None:
    # US Letter matching original standalone Service Call Report
    doc = _new_doc(width=8.50, height=11.00, left=0.75, right=0.75, top=0.35, bottom=0.38)
    _add_p(doc, "Service Call Report", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

    t1 = doc.add_table(rows=9, cols=5)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t1)
    _set_cell_margins(t1, top=50, bottom=50, left=80, right=80)

    def _row_kv(r: int, k: str, v: str):
        _set_cell_text(t1.cell(r, 0), k, 9.5, True)
        vc = t1.cell(r, 1).merge(t1.cell(r, 4))
        _set_cell_text(vc, v, 9.5)

    _row_kv(0, "Job Form No.", "{{ scr.job_form_no }}")
    _row_kv(1, "Case Name", "{{ case_name }}")

    _set_cell_text(t1.cell(2, 0), "Date & Time In", 9.5, True)
    _set_cell_text(t1.cell(2, 1), "{{ time_in_display }}", 9.5)
    _set_cell_text(t1.cell(2, 2), "Date & Time Out", 9.5, True)
    c_out = t1.cell(2, 3).merge(t1.cell(2, 4))
    _set_cell_text(c_out, "{{ time_out_display }}", 9.5)

    _row_kv(3, "Case Officer Name", "{{ case_officer.salutation_name }}")
    _row_kv(4, "Authorised Officer Name", "{{ officer.full_line }}")
    _row_kv(5, "Name of the Party", "{{ party.full_line }}")
    _row_kv(6, "Premises Address", "{{ case_premises }}")

    c_fw = t1.cell(7, 0).merge(t1.cell(8, 0))
    _set_cell_text(c_fw, "Forensic Works Performed", 9.5, True)
    for col, cb_key, label in [
        (1, "work_acquisition", "Data Acquisition"),
        (2, "work_extraction", "Data Extraction"),
        (3, "work_analysis", "Data Analysis"),
        (4, "work_recovery", "Data Recovery"),
    ]:
        _set_cell_lines(t1.cell(7, col), [[("{{ cb." + cb_key + " }}", False, SYM_FONT), (" " + label, False)]], 8.5)
    for col, cb_key, label in [
        (1, "work_raw_backup", "Data Raw Backup"),
        (2, "work_email_backup", "Email Backup"),
        (3, "work_cloud_acq", "Cloud Acquisition"),
        (4, "work_other", "Other Works"),
    ]:
        _set_cell_lines(t1.cell(8, col), [[("{{ cb." + cb_key + " }}", False, SYM_FONT), (" " + label, False)]], 8.5)
    _set_col_widths(t1, [1.55, 1.38, 1.35, 1.36, 1.36])

    _add_p(doc, "", 6, space_after=4)
    # Device table
    t2 = doc.add_table(rows=5, cols=4)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t2)
    _set_cell_margins(t2, top=45, bottom=45, left=80, right=80)
    c_hd = t2.cell(0, 0).merge(t2.cell(0, 3))
    _set_cell_text(c_hd, "BACKUP AND IMAGING DEVICE DETAILS", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(c_hd, "EAEAEA")
    for idx, h in enumerate(["Sr.No", "Category of Device", "Details of the Device", "Action Taken"]):
        _set_cell_text(t2.cell(1, idx), h, 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
        _shade_cell(t2.cell(1, idx), "F2F2F2")
    for idx in range(4):
        _set_cell_text(t2.cell(2, idx), "{%tr for e in evidence %}" if idx == 0 else "", 7.5)
        _set_cell_text(t2.cell(4, idx), "{%tr endfor %}" if idx == 0 else "", 7.5)
    _set_cell_text(t2.cell(3, 0), "{{ e.sr_no }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t2.cell(3, 1), "{{ e.description }}", 9.0)
    _set_cell_text(t2.cell(3, 2), "{{ e.identifier_line }}", 9.0)
    _set_cell_text(t2.cell(3, 3), "{{ e.action_taken }}", 9.0)
    _set_col_widths(t2, [0.65, 1.55, 2.85, 1.95])

    t2b = doc.add_table(rows=3, cols=2)
    t2b.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t2b)
    _set_cell_margins(t2b, top=45, bottom=45, left=80, right=80)
    _set_cell_text(t2b.cell(0, 0), "Nature of Work", 9.5, True)
    _set_cell_text(t2b.cell(0, 1), "No./Hrs", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t2b.cell(0, 0), "F2F2F2")
    _shade_cell(t2b.cell(0, 1), "F2F2F2")
    _set_cell_text(t2b.cell(1, 0), "Total No of Devices Imaged", 9.5, True)
    _set_cell_text(t2b.cell(1, 1), "{{ total_devices_imaged }}", 9.5, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t2b.cell(2, 0), "Total Working Hours", 9.5, True)
    _set_cell_text(t2b.cell(2, 1), "{{ total_hours_text }}", 9.5, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_col_widths(t2b, [5.05, 1.95])

    _add_p(doc, "", 6, space_after=4)
    # Pendrive table (fixes Cyrillic GВ -> Latin GB!)
    t3 = doc.add_table(rows=6, cols=4)
    t3.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t3)
    _set_cell_margins(t3, top=45, bottom=45, left=75, right=75)
    c_sd = t3.cell(0, 0).merge(t3.cell(0, 3))
    _set_cell_text(c_sd, "STORAGE DEVICE DETAILS", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(c_sd, "EAEAEA")
    for idx, h in enumerate([
        "Storage Capacity of Pendrive Utilized",
        "No of Pendrive Used",
        "No. of Pendrive Issued by KCyber Experts Pvt Ltd",
        "No. of Pendrive Issued by Department",
    ]):
        _set_cell_text(t3.cell(1, idx), h, 8.5, True, WD_ALIGN_PARAGRAPH.CENTER)
        _shade_cell(t3.cell(1, idx), "F2F2F2")
    for idx in range(4):
        _set_cell_text(t3.cell(2, idx), "{%tr for p in scr.pendrives %}" if idx == 0 else "", 7.5)
        _set_cell_text(t3.cell(4, idx), "{%tr endfor %}" if idx == 0 else "", 7.5)
    _set_cell_text(t3.cell(3, 0), "Size - {{ p.size_gb }} GB", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(3, 1), "{{ p.total_used }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(3, 2), "{{ p.issued_kcyber }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(3, 3), "{{ p.issued_dept_display }}", 9.0, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(5, 0), "Total", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(5, 1), "{{ scr.pd_total_used }}", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(5, 2), "{{ scr.pd_total_kcyber }}", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t3.cell(5, 3), "{{ scr.pd_total_dept }}", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_col_widths(t3, [2.05, 1.30, 1.95, 1.70])

    _add_p(doc, "", 6, space_after=4)
    # Examiners table
    t4 = doc.add_table(rows=5, cols=2)
    t4.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t4)
    _set_cell_margins(t4, top=45, bottom=45, left=80, right=80)
    c_ex = t4.cell(0, 0).merge(t4.cell(0, 1))
    _set_cell_text(c_ex, "Forensic Examiner Details with Time Stamp", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(c_ex, "EAEAEA")
    _set_cell_text(t4.cell(1, 0), "Forensic Examiner", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t4.cell(1, 1), "Time In & Time Out", 9.5, True, WD_ALIGN_PARAGRAPH.CENTER)
    _shade_cell(t4.cell(1, 0), "F2F2F2")
    _shade_cell(t4.cell(1, 1), "F2F2F2")
    _set_cell_text(t4.cell(2, 0), "{%tr for ex in scr.examiners %}", 7.5)
    _set_cell_text(t4.cell(2, 1), "", 7.5)
    _set_cell_text(t4.cell(3, 0), "{{ ex.name }}", 9.5, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t4.cell(3, 1), "{{ ex.time_range_display }}", 9.5, False, WD_ALIGN_PARAGRAPH.CENTER)
    _set_cell_text(t4.cell(4, 0), "{%tr endfor %}", 7.5)
    _set_cell_text(t4.cell(4, 1), "", 7.5)
    _set_col_widths(t4, [2.75, 4.25])

    _add_p(doc, "", 6, space_after=4)
    t5 = doc.add_table(rows=4, cols=2)
    t5.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(t5)
    _set_cell_margins(t5, top=60, bottom=60, left=80, right=80)
    _set_cell_text(t5.cell(0, 0), "Lead Forensic Examiner Name", 9.5, True)
    _set_cell_text(t5.cell(0, 1), "{{ examiner.salutation_name }}, {{ examiner.designation }}", 9.5)
    _set_cell_text(t5.cell(1, 0), "Signature with date", 9.5, True)
    _set_cell_text(t5.cell(1, 1), "\n", 9.5)
    _set_cell_text(t5.cell(2, 0), "Authorized Officer Name", 9.5, True)
    _set_cell_text(t5.cell(2, 1), "{{ officer.full_line }}", 9.5)
    _set_cell_text(t5.cell(3, 0), "Authorized Officer Signature Seal with date", 9.5, True)
    _set_cell_text(t5.cell(3, 1), "\n", 9.5)
    _set_col_widths(t5, [2.75, 4.25])

    doc.save(OUT_DIR / "service_call_report.docx")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_part_b()
    build_chain_of_custody()
    build_decf()
    build_part_a()
    build_extraction_report()
    build_labels()
    build_service_call_report()
    print(f"Generated 7 templates in {OUT_DIR}")


if __name__ == "__main__":
    main()

