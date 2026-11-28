#!/usr/bin/env python3
"""My Style Format, proof-page module.

Builds the 'Proof of Work' page and the declaration from the config:
  - repo URL with a QR code, the source commit with date and message, other commits
  - the public video URL with a QR code and a one-line caption
  - 'How you can tell this work is mine'  (the evidence a reader can see in the file)
  - 'How to check it'                      (the steps a reader can follow in two minutes)
  - the verification table (from the integrity module) and the declaration

Standalone helper:  python proof-page/proof_page.py URL out.png   makes a QR code
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrity"))

from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Mm  # noqa: E402
from docx_util import (FONT, GREY, INK, add_body, add_label, add_p, cell_text, disable_table_indent,  # noqa: E402
                       set_cell_margins, set_col_widths, set_paragraph_spacing, set_run_font, set_table_borders,
                       set_table_width)


def make_qr(url: str, out: Path) -> Path:
    import qrcode
    img = qrcode.QRCode(border=2, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    img.add_data(url)
    img.make(fit=True)
    img.make_image(fill_color="black", back_color="white").save(str(out))
    return out


def number_list(nums: list[int]) -> str:
    s = [str(n) for n in nums]
    return ", ".join(s[:-1]) + " and " + s[-1] if len(s) > 1 else (s[0] if s else "")


def link_box(doc, qr: Path, qr_caption: str, title: str, url: str, lines: list[tuple[str, dict]]) -> None:
    t = doc.add_table(rows=1, cols=2)
    set_table_width(t, int(Mm(170)))
    set_col_widths(t, (Mm(48), Mm(122)))
    disable_table_indent(t)
    set_table_borders(t, color="888888", sz="6")
    q, info = t.rows[0].cells
    set_cell_margins(q, 80, 80, 80, 80)
    set_cell_margins(info, 80, 80, 140, 100)
    p = q.paragraphs[0]
    set_paragraph_spacing(p, 0, 2, align=WD_ALIGN_PARAGRAPH.CENTER)
    p.add_run().add_picture(str(qr), width=Mm(40))
    cell_text(q, qr_caption, size=9, center=True, first=False)
    cell_text(info, title, size=12, bold=True)
    cell_text(info, url, size=10, mono=True, first=False)
    cell_text(info, "", size=6, first=False)
    for text, kw in lines:
        cell_text(info, text, first=False, **kw)


def hand_line(cfg: dict) -> str:
    hw = [p["num"] for p in cfg["programs"] if p.get("handwritten")]
    aims = cfg.get("handwriting", {}).get("aims", True)
    if aims and hw:
        return (f"The aim of every program, and the full code of program{'s' if len(hw) > 1 else ''} "
                f"{number_list(hw)}, are in my own handwriting.")
    if aims:
        return "The aim of every program is in my own handwriting."
    return ""


def add_proof(doc, cfg: dict, qr_dir: Path) -> None:
    name, code = cfg["student"]["name"], cfg["course"]["code"]
    repo, video, tm = cfg["repo"], cfg["video"], cfg.get("terminal", {})
    n = len(cfg["programs"])
    add_p(doc, "Proof of Work", size=18, bold=True, after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p(doc, f"Every program in this file was written, compiled and run by me, {name}. "
               "Anyone can check it using the links and codes on this page.", size=12, after=8,
          align=WD_ALIGN_PARAGRAPH.CENTER)
    lines = [(f"Source commit: {repo['commit']}   ({repo['commit_date']})", dict(size=11)),
             (f"\"{repo['commit_message']}\"", dict(size=10, color=GREY))]
    for oc in repo.get("other_commits", []):
        lines.append((f"{oc['label']}: {oc['hash']}   ({oc['date']})", dict(size=11)))
    lines += [("", dict(size=6)), (f"All commits are made by me: {name}.", dict(size=11))]
    link_box(doc, qr_dir / "repo.png", "Scan to open my GitHub repo", "My GitHub repository", repo["url"], lines)
    add_p(doc, "", size=6, after=0)
    link_box(doc, qr_dir / "youtube.png", "Scan to watch the video", "Output video (YouTube)", video["url"],
             [(video["caption"], dict(size=11))])

    user, host = tm.get("user", "user"), tm.get("host", "linux")
    tell = [
        f"Every program prints my name and course code first: == {name} | {code} | P01 ==",
        "Every program also prints a build stamp (date, time and git commit). It is added at compile "
        "time with gcc -D BUILD_STAMP, so a copied file shows a different stamp.",
        f"The output screenshots come from my own Linux terminal (prompt {user}@{host}) and show the real date.",
        hand_line(cfg),
        "Each page has its own Page ID in the footer. It is made from the commit and the SHA-256 hash of "
        "that program's file, as listed in the table on the next page.",
    ]
    add_label(doc, "How you can tell this work is mine")
    for s in filter(None, tell):
        p = doc.add_paragraph()
        set_paragraph_spacing(p, 0, 2, line=15, exact=True)
        p.paragraph_format.left_indent = Mm(6)
        p.paragraph_format.first_line_indent = Mm(-4)
        set_run_font(p.add_run("-  " + s), FONT, 11, color=INK)

    first = cfg["programs"][0]["source"]
    check = [
        "Scan the QR code above, or open the repo link.",
        f"Open the commit history. Every commit is by {name}.",
        "Pick any page of this file and read the Page ID in its footer. It matches the verification table.",
        "Open any program on GitHub and compare it with the code in this file.",
        f"Optional: run make and then ./{first[:first.rfind('.')]}. It prints my name, the course code and a build stamp.",
    ]
    add_label(doc, "How to check it (2 minutes)")
    for i, s in enumerate(check, 1):
        p = doc.add_paragraph()
        set_paragraph_spacing(p, 0, 2, line=15, exact=True)
        p.paragraph_format.left_indent = Mm(7)
        p.paragraph_format.first_line_indent = Mm(-5)
        set_run_font(p.add_run(f"{i}.  " + s), FONT, 11, color=INK)


def add_declaration(doc, cfg: dict, signature: Path | None = None) -> None:
    add_label(doc, "Declaration")
    add_body(doc, "I declare that the programs and the outputs in this file are my own work"
                  + (", including the handwriting." if cfg.get("handwriting", {}).get("aims", True) else "."),
             after=2)
    if signature:
        p = doc.add_paragraph()
        set_paragraph_spacing(p, 2, 0)
        p.add_run().add_picture(str(signature), width=Mm(44))
    add_body(doc, cfg["student"]["name"], after=0)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    print("wrote", make_qr(sys.argv[1], Path(sys.argv[2])))
