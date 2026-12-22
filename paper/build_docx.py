"""Build manuscript.docx from manuscript.md (headings, paragraphs, lists, pipe tables, figures)."""
import re, sys
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

here = Path(__file__).resolve().parent
lines = (here / "manuscript.md").read_text(encoding="utf-8").splitlines()
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
sec.left_margin = sec.right_margin = Inches(0.95); sec.top_margin = sec.bottom_margin = Inches(0.9)
# Continuous line numbers (requested by Advances in Space Research). lnNumType must follow pgMar in sectPr.
ln_num = OxmlElement("w:lnNumType"); ln_num.set(qn("w:countBy"), "1"); ln_num.set(qn("w:restart"), "continuous")
sec._sectPr.find(qn("w:pgMar")).addnext(ln_num)
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.15
for name, size in [("Heading 1", 15), ("Heading 2", 13), ("Heading 3", 11.5)]:
    h = doc.styles[name]; h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True
    h.font.color.rgb = RGBColor(0x19, 0x19, 0x19); h.paragraph_format.space_before = Pt(12); h.paragraph_format.space_after = Pt(4)

TOK = re.compile(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)")
def runs(par, text, size=None, bold=None):
    for part in TOK.split(text):
        if not part: continue
        if part.startswith("**") and part.endswith("**"): r = par.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`"): r = par.add_run(part[1:-1]); r.font.name = "Consolas"; r.font.size = Pt((size or 10.5) - 1)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2: r = par.add_run(part[1:-1]); r.italic = True
        else: r = par.add_run(part)
        if size and not (part.startswith("`")): r.font.size = Pt(size)
        if bold: r.bold = True

def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcol); tcPr.append(sh)

def table(rows):
    hdr = [c.strip() for c in rows[0].strip("|").split("|")]
    body = [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]
    t = doc.add_table(rows=1 + len(body), cols=len(hdr)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    fs = 7.5 if len(hdr) >= 8 else 8.5
    for j, h in enumerate(hdr):
        c = t.rows[0].cells[j]; c.text = ""; runs(c.paragraphs[0], h, fs, bold=True); shade(c, "E8EEF7")
    for i, r in enumerate(body, 1):
        for j, v in enumerate(r):
            c = t.rows[i].cells[j]; c.text = ""; runs(c.paragraphs[0], v, fs)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs: p.paragraph_format.space_after = Pt(1); p.paragraph_format.line_spacing = 1.0
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

i = 0; first_h1 = True; in_refs = False
while i < len(lines):
    ln = lines[i]
    if not ln.strip(): i += 1; continue
    if ln.startswith("# "):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = p.add_run(ln[2:]); r.bold = True; r.font.size = Pt(19)
        p.paragraph_format.space_after = Pt(10)
    elif ln.startswith("## "):
        in_refs = ln[3:].strip() == "References"; doc.add_heading(ln[3:], 1)
    elif ln.startswith("### "): doc.add_heading(ln[4:], 2)
    elif ln.startswith("!["):
        m = re.match(r"!\[(.*)\]\((.*)\)", ln); cap, path = m.group(1), m.group(2)
        pic = doc.add_paragraph(); pic.alignment = WD_ALIGN_PARAGRAPH.CENTER; pic.paragraph_format.keep_with_next = True
        pic.add_run().add_picture(str(here / path), width=Inches(6.3))
        c = doc.add_paragraph(); runs(c, cap, 9); c.paragraph_format.space_after = Pt(10)
    elif ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"): rows.append(lines[i]); i += 1
        table(rows); continue
    elif re.match(r"^(\d+\.|-) ", ln):
        style = "List Number" if re.match(r"^\d+\.", ln) else "List Bullet"
        p = doc.add_paragraph(style=style); runs(p, re.sub(r"^(\d+\.|-) ", "", ln)); p.paragraph_format.space_after = Pt(3)
    else:
        p = doc.add_paragraph()
        if in_refs: p.paragraph_format.left_indent = Inches(0.3); p.paragraph_format.first_line_indent = Inches(-0.3)
        if i < 8 and not ln.startswith("**Jay"): p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(p, ln, 9.5 if in_refs else None)
        if ln.startswith("**Jayabrata") : p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    i += 1
out = here / "manuscript.docx"; doc.save(out); print("saved", out)
