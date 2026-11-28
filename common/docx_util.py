"""Shared python-docx helpers used by cover, proof-page, integrity and assemble.

Plain Word-style fonts. Times New Roman and Courier New are used by name. LibreOffice
substitutes Liberation Serif and Liberation Mono, which embed in the PDF.
"""
from __future__ import annotations

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

FONT = "Times New Roman"
FONT_ALT = "Liberation Serif"
MONO = "Courier New"
MONO_ALT = "Liberation Mono"
INK = RGBColor(0x00, 0x00, 0x00)
GREY = RGBColor(0x55, 0x55, 0x55)

def set_run_font(run, name, size_pt, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    # Hint both Times and Liberation so Word and LibreOffice resolve cleanly.
    alt = FONT_ALT if name in (FONT, FONT_ALT) else (MONO_ALT if name in (MONO, MONO_ALT) else name)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:cs"), name)
    rFonts.set(qn("w:eastAsia"), alt)


def set_paragraph_spacing(p, before=0, after=0, line=None, exact=False, align=None):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if line is not None:
        if exact:
            pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            pf.line_spacing = Pt(line)
        else:
            pf.line_spacing = line
    if align is not None:
        p.alignment = align


def add_p(doc, text, size=12, *, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.LEFT,
          before=0, after=0, line=None, exact=False, font=FONT, color=None):
    p = doc.add_paragraph()
    set_paragraph_spacing(p, before, after, line, exact, align)
    run = p.add_run(text)
    set_run_font(run, font, size, bold=bold, italic=italic, color=color or INK)
    return p


def shade_cell(cell, hex_color):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_borders(cell, color="000000", sz="4", sides=None):
    if sides is None:
        sides = ("top", "left", "bottom", "right")
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        if edge in sides:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), sz)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        else:
            el.set(qn("w:val"), "nil")
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_cell_margins(cell, top, bottom, left, right):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for name, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{name}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_table_width(table, width_dxa):
    tbl = table._tbl
    tblPr = tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(int(width_dxa)))
    tblW.set(qn("w:type"), "dxa")
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    table.autofit = False
    table.allow_autofit = False


def set_col_widths(table, widths):
    tbl = table._tbl
    grid = tbl.find(qn("w:tblGrid"))
    if grid is None:
        grid = OxmlElement("w:tblGrid")
        tbl.tblPr.addnext(grid)
    else:
        for child in list(grid):
            grid.remove(child)
    for w in widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(w.twips)))
        grid.append(gc)
    for row in table.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = w


def no_table_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    # Drop the default "Table Grid" style, which LibreOffice would otherwise
    # draw as a visible box even after borders are set to nil.
    for child in list(tblPr):
        if child.tag == qn("w:tblStyle"):
            tblPr.remove(child)
        if child.tag == qn("w:tblBorders"):
            tblPr.remove(child)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def set_table_borders(table, color="000000", sz="4"):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def disable_table_indent(table):
    tbl = table._tbl
    ind = OxmlElement("w:tblInd")
    ind.set(qn("w:w"), "0")
    ind.set(qn("w:type"), "dxa")
    table._tbl.tblPr.append(ind)


def set_page_a4(section, left=20, right=20, top=18, bottom=18):
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Mm(left)
    section.right_margin = Mm(right)
    section.top_margin = Mm(top)
    section.bottom_margin = Mm(bottom)
    section.header_distance = Mm(8)
    section.footer_distance = Mm(10)


def add_double_page_border(section, sz="18", space="14"):
    """Black double-line border around the page, offset from the page edge."""
    sectPr = section._sectPr
    # Remove any existing pgBorders
    for child in list(sectPr):
        if child.tag == qn("w:pgBorders"):
            sectPr.remove(child)
    pgBorders = OxmlElement("w:pgBorders")
    pgBorders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "double")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), space)
        el.set(qn("w:color"), "000000")
        pgBorders.append(el)
    sectPr.append(pgBorders)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fc1 = OxmlElement("w:fldChar")
    fc1.set(qn("w:fldCharType"), "begin")
    run._r.append(fc1)
    run2 = paragraph.add_run()
    inst = OxmlElement("w:instrText")
    inst.set(qn("xml:space"), "preserve")
    inst.text = " PAGE "
    run2._r.append(inst)
    set_run_font(run2, FONT, 11, color=INK)
    run3 = paragraph.add_run()
    fc2 = OxmlElement("w:fldChar")
    fc2.set(qn("w:fldCharType"), "end")
    run3._r.append(fc2)
    set_run_font(run, FONT, 11, color=INK)
    set_run_font(run3, FONT, 11, color=INK)

def cell_text(cell, text, *, size=10, bold=False, mono=False, center=False, color=INK, first=True):
    """Write one line into a table cell. first=True reuses the empty first paragraph."""
    p = cell.paragraphs[0] if first else cell.add_paragraph()
    set_paragraph_spacing(p, 0, 1, align=WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT)
    set_run_font(p.add_run(text), MONO if mono else FONT, size, bold=bold, color=color)
    return p


def picture(doc, path, width_mm, align=WD_ALIGN_PARAGRAPH.CENTER, before=2, after=4):
    p = doc.add_paragraph()
    set_paragraph_spacing(p, before=before, after=after, align=align)
    p.add_run().add_picture(str(path), width=Mm(width_mm))
    return p


def add_label(doc, text):
    p = add_p(doc, text, size=13, bold=True, before=8, after=2)
    p.paragraph_format.keep_with_next = True
    return p


def add_body(doc, text, *, before=0, after=4, size=12):
    p = doc.add_paragraph()
    set_paragraph_spacing(p, before, after, line=size + 4, exact=True)
    set_run_font(p.add_run(text), FONT, size, color=INK)
    return p


def bullet(doc, text, *, marker="-", size=11, indent=6, hang=4):
    p = doc.add_paragraph()
    set_paragraph_spacing(p, 0, 2, line=15, exact=True)
    p.paragraph_format.left_indent = Mm(indent)
    p.paragraph_format.first_line_indent = Mm(-hang)
    set_run_font(p.add_run(f"{marker}  {text}"), FONT, size, color=INK)
    return p


def new_document():
    """A blank A4 document with the Normal style set to the house font."""
    from docx import Document
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(12)
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    rf.set(qn("w:ascii"), FONT)
    rf.set(qn("w:hAnsi"), FONT)
    return doc


def convert_to_pdf(docx_path, out_dir):
    """DOCX to PDF with LibreOffice. Returns the PDF path."""
    import subprocess
    from pathlib import Path
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["soffice", "--headless", "--norestore", "--convert-to", "pdf:writer_pdf_Export",
                        "--outdir", str(out_dir), str(docx_path)], capture_output=True, text=True)
    pdf = out_dir / (Path(docx_path).stem + ".pdf")
    if r.returncode != 0 or not pdf.exists():
        raise SystemExit("LibreOffice conversion failed (is 'soffice' installed?)\n" + r.stdout + r.stderr)
    return pdf


def add_bookmark(paragraph, name, bid):
    """Wrap the paragraph's runs in a bookmark so a PAGEREF field can find the page."""
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bid))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bid))
    p = paragraph._p
    first_run = p.find(qn("w:r"))
    if first_run is not None:
        first_run.addprevious(start)
    else:
        p.append(start)
    p.append(end)


def add_pageref(paragraph, bookmark, cached="1", font=FONT, size=11, bold=False):
    """A PAGEREF field. Word and LibreOffice recompute it, so the index needs no second layout pass."""
    def run_with(child):
        r = paragraph.add_run()
        r._r.append(child)
        set_run_font(r, font, size, bold=bold, color=INK)
        return r
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    run_with(b)
    ins = OxmlElement("w:instrText")
    ins.set(qn("xml:space"), "preserve")
    ins.text = f" PAGEREF {bookmark} \\h "
    run_with(ins)
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run_with(sep)
    r = paragraph.add_run(str(cached))
    set_run_font(r, font, size, bold=bold, color=INK)
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    run_with(e)
