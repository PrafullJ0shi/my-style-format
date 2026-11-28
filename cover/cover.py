#!/usr/bin/env python3
"""My Style Format, cover module.

A configurable college cover page: course title, document title, course code, school, optional logo,
university, session, and two boxes (Submitted by / Submitted to) with their signature lines.
Every text comes from the `cover:` block of the YAML. The shipped example holds placeholders only.

Student signature: OFF by default. The cover shows a blank line to sign by hand.
Turn it on with `student.signature: true` (drawn in your handwriting style) or point
`cover.submitted_by.signature_image` at an image of your own.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Mm  # noqa: E402
from docx_util import (FONT, INK, add_p, disable_table_indent, no_table_borders, picture, set_cell_borders,  # noqa: E402
                       set_cell_margins, set_col_widths, set_paragraph_spacing, set_run_font, set_table_width)

C = WD_ALIGN_PARAGRAPH.CENTER


def student_signature_image(cfg: dict, base: Path, hand_dir: Path | None) -> Path | None:
    """Path of the signature image, or None when the signature is off (the default)."""
    if not cfg.get("student", {}).get("signature", False):
        return None
    given = cfg["cover"]["submitted_by"].get("signature_image")
    if given:
        return (base / given).resolve()
    if hand_dir and (hand_dir / "signature.png").exists():
        return hand_dir / "signature.png"
    raise SystemExit("student.signature is true but there is no signature image. "
                     "Set cover.submitted_by.signature_image, or render one with handwriting/compose.py signature.")


def add_cover(doc, cfg: dict, base: Path, signature: Path | None = None) -> None:
    c = cfg["cover"]
    add_p(doc, "", size=12, line=10, exact=True, align=C)
    add_p(doc, cfg["course"]["title"], size=28, bold=True, align=C, before=6, after=8)
    add_p(doc, cfg["document"]["title"], size=20, bold=True, align=C, before=4, after=8)
    add_p(doc, "Course Code: " + cfg["course"]["code"], size=14, align=C, before=2, after=8)
    add_p(doc, c["school"], size=16, bold=True, align=C, before=6, after=10)
    if c.get("logo"):
        picture(doc, (base / c["logo"]).resolve(), c.get("logo_width_mm", 148), before=6, after=8)
    else:
        add_p(doc, "", size=12, line=40, exact=True)
    add_p(doc, c["university"], size=14, bold=True, align=C, before=8, after=4)
    add_p(doc, c["session"], size=14, bold=True, align=C, before=2, after=4)
    add_p(doc, "", size=12, line=14, exact=True)

    def line(cell, text, *, bold=False, before=0, after=2, first=False):
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        set_paragraph_spacing(p, before, after, line=17, exact=True)
        if text:
            set_run_font(p.add_run(text), FONT, 12, bold=bold, color=INK)
        return p

    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width(t, int(Mm(162)))
    set_col_widths(t, (Mm(96), Mm(66)))
    disable_table_indent(t)
    no_table_borders(t)
    left, right = t.rows[0].cells
    set_cell_margins(left, 40, 40, 80, 120)
    set_cell_margins(right, 40, 40, 80, 40)
    set_cell_borders(left, sides=())
    set_cell_borders(right, sides=())

    by, to = c["submitted_by"], c["submitted_to"]
    line(left, by["heading"], bold=True, after=6, first=True)
    for l in by["lines"]:
        line(left, l)
    line(left, by["signature_label"], before=8, after=0)
    if signature:
        p = left.add_paragraph()
        set_paragraph_spacing(p, 2, 0)
        p.add_run().add_picture(str(signature), width=Mm(48))
    else:
        line(left, "_" * 30, before=10, after=0)
    line(right, to["heading"], bold=True, after=6, first=True)
    for l in to["lines"]:
        line(right, l)
    line(right, to["signature_label"], before=8, after=2)
    p = right.add_paragraph()
    set_paragraph_spacing(p, 0, 0, line=37, exact=True)
    line(right, "_" * 30, after=0)
