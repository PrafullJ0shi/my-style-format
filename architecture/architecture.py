#!/usr/bin/env python3
"""My Style Format, architecture module.

Draws the 'How I did it' page: an editorial diagram of the workflow behind one assignment,
generated from the same YAML config as the rest of the build. Eight nodes, right-angle connectors,
the accent on the two steps that anchor the proof (the commit and the publish step), no shadows.

Outputs
  how-i-did-it.svg   light and dark from one file (prefers-color-scheme)
  how-i-did-it.png   light version, used inside the DOCX and PDF

PNG needs one of: rsvg-convert (package librsvg2-bin) or the cairosvg Python package.

Standalone:   python architecture/architecture.py config.yaml -o out/
Chained:      assemble/build.py calls add_architecture_page(doc, cfg, png_path)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

COLS = 3
W, H = 960, 506
NODE_W, NODE_H, GAP = 236, 88, 96
LEFT = 30
ROW0, PITCH = 52, 150                 # y of the first row, distance between rows
R = 8                                     # connector corner radius

CSS = """
  .paper{fill:#fafaf8} .box{fill:#fafaf8;stroke:#57606a} .ink{fill:#1f2328}
  .muted{fill:#57606a} .soft{fill:#57606a} .rule{stroke:#d0d4d9}
  .acc-box{fill:rgba(29,78,216,0.08);stroke:#1d4ed8} .acc{fill:#1d4ed8}
  .line{stroke:#57606a;fill:none} .tag{fill:none;stroke:#57606a}
  .head{fill:#1d4ed8}
  @media (prefers-color-scheme: dark){
    .paper{fill:#16181d} .box{fill:#16181d;stroke:#a0a8b3} .ink{fill:#e8eaed}
    .muted{fill:#a0a8b3} .soft{fill:#a0a8b3} .rule{stroke:#363b45}
    .acc-box{fill:rgba(122,162,255,0.12);stroke:#7aa2ff} .acc{fill:#7aa2ff}
    .line{stroke:#a0a8b3} .tag{stroke:#a0a8b3} .head{fill:#7aa2ff}
    .mk{fill:#a0a8b3} .mk-acc{fill:#7aa2ff}
  }
  .mk{fill:#57606a} .mk-acc{fill:#1d4ed8}
"""
SANS = "Geist, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', 'DejaVu Sans', sans-serif"
MONO = "'Geist Mono', ui-monospace, Menlo, Consolas, 'DejaVu Sans Mono', monospace"


def steps_from_config(cfg: dict) -> list[dict]:
    """The eight steps, with names, sublabels and plain explanations filled from the config."""
    progs = cfg.get("programs", [])
    n = len(progs)
    commit = cfg.get("repo", {}).get("commit", "")
    name = cfg.get("student", {}).get("name", "me")
    hw = [p for p in progs if p.get("handwritten")]
    hw_nums = ", ".join(str(p["num"]) for p in hw)
    ext = Path(progs[0]["source"]).suffix if progs else ".c"
    lang = {".c": "C", ".py": "Python", ".java": "Java", ".cpp": "C++"}.get(ext, "code")
    aims = cfg.get("handwriting", {}).get("aims", True)
    if aims and hw:
        hand_text = (f"The aim of every program, and the full code of program{'s' if len(hw) > 1 else ''} "
                     f"{hw_nums}, are written in my own handwriting on ruled pages.")
        hand_sub = f"aims + code of {len(hw)}"
    elif aims:
        hand_text = "The aim of every program is written in my own handwriting on ruled pages."
        hand_sub = "aims in my hand"
    else:
        hand_text = "Handwriting is not used in this file."
        hand_sub = "not used"
    return [
        dict(name="Write code", sub=f"{n} {lang} programs", acc=False, edge="SAVE",
             text=f"I write each program as one {lang} file and keep all the sources in one folder. "
                  f"This file has {n} programs."),
        dict(name="Git commit", sub=f"commit {commit}"[:26] if commit else "signed by me", acc=True, edge="HASH",
             text=f"I commit the sources under my own name ({name}). The commit"
                  f"{' ' + commit if commit else ''} is the one every build stamp and page ID points to."),
        dict(name="Build with stamp", sub="make, -DBUILD_STAMP", acc=False, edge="STAMP",
             text="make compiles each program with gcc -Wall -Wextra. The Makefile puts the date, time and "
                  "commit hash into the program with -DBUILD_STAMP."),
        dict(name="Run in terminal", sub="real inputs, my prompt", acc=False, edge="OUTPUT",
             text="I run each program in my Linux terminal with real inputs. The program prints my name, "
                  "the course code and its build stamp first."),
        dict(name="Screenshots + video", sub="one scripted session", acc=False, edge="FILES",
             text="One scripted terminal session takes a screenshot of every program and records a screen "
                  "video of the same run."),
        dict(name="Handwriting", sub=hand_sub, acc=False, edge="IMAGES",
             text=hand_text),
        dict(name="Assemble PDF", sub="one YAML, DOCX, PDF", acc=False, edge="PUSH",
             text="One config file builds the cover, index, proof page, practical pages and the table of "
                  "SHA-256 hashes into a DOCX, then a PDF."),
        dict(name="Publish", sub="GitHub + YouTube", acc=True, edge="",
             text="The repo is public on GitHub and the video is public on YouTube. "
                  "Their links and QR codes are on the proof page."),
    ]


def node_xy(i: int) -> tuple[int, int]:
    return LEFT + (i % COLS) * (NODE_W + GAP), ROW0 + (i // COLS) * PITCH


def build_svg(cfg: dict) -> str:
    course = cfg.get("course", {}).get("code", "")
    return draw(steps_from_config(cfg), f"WORKFLOW  |  {course.upper()}",
                f"How I did it: workflow for {course or 'this assignment'}",
                "Eight steps in order: write code, git commit, build with stamp, run in the terminal, "
                "screenshots and video, handwriting, assemble the PDF, publish to GitHub and YouTube.",
                "Accent: the two steps that anchor the proof (the commit and the public links)")


def draw(steps: list[dict], eyebrow: str, title: str, desc: str, legend: str, slug: str = "how-i-did-it") -> str:
    """Draw up to 9 steps in rows of 3, joined by right-angle connectors. Reused by docs/make_pipeline.py."""
    assert len(steps) <= 9, "a diagram holds at most nine nodes"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'role="img" aria-labelledby="{slug}-title {slug}-desc" font-family="{SANS}">',
           f'<title id="{slug}-title">{escape(title)}</title>',
           f'<desc id="{slug}-desc">{escape(desc)}</desc>',
           f'<style>{CSS}</style>',
           '<defs>'
           '<marker id="ar" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">'
           '<polygon points="0 0, 8 3, 0 6" class="mk"/></marker></defs>',
           f'<rect class="paper" width="{W}" height="{H}"/>',
           f'<text x="{LEFT}" y="30" class="head" font-size="12" font-family="{MONO}" letter-spacing="0.14em">'
           f'{escape(eyebrow)}</text>']

    def label(mx, ys, text):
        w = len(text) * 7 + 14
        return (f'<rect class="paper" x="{mx - w // 2}" y="{ys - 24}" width="{w}" height="16" rx="2"/>'
                f'<text class="soft" x="{mx}" y="{ys - 12}" font-size="10.5" font-family="{MONO}" '
                f'text-anchor="middle" letter-spacing="0.06em">{text}</text>')

    # connectors first, so they sit behind the boxes
    for i in range(len(steps) - 1):
        x, y = node_xy(i)
        nx, ny = node_xy(i + 1)
        lab = steps[i]["edge"]
        if ny == y:                                   # same row: straight arrow
            ys = y + NODE_H // 2
            x1, x2 = x + NODE_W, nx
            out.append(f'<line class="line" x1="{x1}" y1="{ys}" x2="{x2}" y2="{ys}" stroke-width="1.4" '
                       f'marker-end="url(#ar)"/>')
            if lab:
                out.append(label((x1 + x2) // 2, ys, lab))
        else:                                         # row change: down, left, down, with rounded corners
            sx, sy = x + NODE_W // 2, y + NODE_H
            ex, ey = nx + NODE_W // 2, ny
            ym = (sy + ey) // 2
            out.append(f'<path class="line" stroke-width="1.4" marker-end="url(#ar)" '
                       f'd="M{sx} {sy} V{ym - R} Q{sx} {ym} {sx - R} {ym} H{ex + R} Q{ex} {ym} {ex} {ym + R} V{ey}"/>')
            if lab:
                out.append(label((sx + ex) // 2, ym, lab))
    # nodes
    for i, s in enumerate(steps):
        x, y = node_xy(i)
        box = "acc-box" if s["acc"] else "box"
        out.append(f'<rect class="paper" x="{x}" y="{y}" width="{NODE_W}" height="{NODE_H}" rx="6"/>'
                   f'<rect class="{box}" x="{x}" y="{y}" width="{NODE_W}" height="{NODE_H}" rx="6" stroke-width="1.2"/>'
                   f'<rect class="tag" x="{x + 10}" y="{y + 10}" width="30" height="16" rx="2" stroke-width="1" opacity="0.6"/>'
                   f'<text class="{"acc" if s["acc"] else "muted"}" x="{x + 25}" y="{y + 22}" font-size="10.5" '
                   f'font-family="{MONO}" text-anchor="middle" letter-spacing="0.08em">{i + 1:02d}</text>'
                   f'<text class="ink" x="{x + NODE_W // 2}" y="{y + 52}" font-size="19" font-weight="600" '
                   f'text-anchor="middle">{escape(s["name"])}</text>'
                   f'<text class="muted" x="{x + NODE_W // 2}" y="{y + 74}" font-size="12.5" font-family="{MONO}" '
                   f'text-anchor="middle">{escape(s["sub"][:26])}</text>')
    ly = H - 36
    out.append(f'<line class="rule" x1="{LEFT}" y1="{ly - 12}" x2="{W - LEFT}" y2="{ly - 12}" stroke-width="1"/>'
               f'<rect class="acc-box" x="{LEFT}" y="{ly}" width="18" height="12" rx="2" stroke-width="1.2"/>'
               f'<text class="muted" x="{LEFT + 28}" y="{ly + 11}" font-size="12" font-family="{MONO}">'
               f'{escape(legend)}</text>')
    out.append('</svg>')
    return "\n".join(out)


def render_png(svg_path: Path, png_path: Path, width: int = 1920) -> bool:
    """Light-theme PNG for the DOCX. Returns False when no renderer is installed."""
    rs = shutil.which("rsvg-convert")
    if rs:
        subprocess.run([rs, "-w", str(width), "-b", "#fafaf8", "-o", str(png_path), str(svg_path)], check=True)
        return True
    try:
        import cairosvg
        cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), output_width=width, background_color="#fafaf8")
        return True
    except ImportError:
        return False


def make_assets(cfg: dict, out_dir: Path) -> tuple[Path, Path | None]:
    out_dir.mkdir(parents=True, exist_ok=True)
    svg = out_dir / "how-i-did-it.svg"
    svg.write_text(build_svg(cfg))
    png = out_dir / "how-i-did-it.png"
    return svg, (png if render_png(svg, png) else None)


def add_architecture_page(doc, cfg: dict, png: Path) -> None:
    """Append the page content to an open python-docx document (the caller starts the section)."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Mm
    from docx_util import add_p, add_body, picture, set_paragraph_spacing, set_run_font, FONT, INK
    title = cfg.get("architecture", {}).get("title", "How I did it") if isinstance(cfg.get("architecture"), dict) \
        else "How I did it"
    add_p(doc, title, size=18, bold=True, after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_p(doc, "The steps I followed for this assignment, from the first line of code to the public links.",
          size=11, after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
    picture(doc, png, 170, before=0, after=6)
    for i, s in enumerate(steps_from_config(cfg), 1):
        p = doc.add_paragraph()
        set_paragraph_spacing(p, 0, 3, line=13.5, exact=True)
        p.paragraph_format.left_indent = Mm(7)
        p.paragraph_format.first_line_indent = Mm(-7)
        set_run_font(p.add_run(f"{i}.  {s['name']}.  "), FONT, 10.5, bold=True, color=INK)
        set_run_font(p.add_run(s["text"]), FONT, 10.5, color=INK)


def main(argv=None) -> int:
    import yaml
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="assignment YAML (the same file assemble/build.py uses)")
    ap.add_argument("-o", "--out", default="architecture-out")
    ap.add_argument("--docx", action="store_true", help="also write a one-page DOCX")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(a.config).read_text())
    svg, png = make_assets(cfg, Path(a.out))
    print("wrote", svg)
    if png is None:
        print("no PNG: install rsvg-convert (librsvg2-bin) or cairosvg", file=sys.stderr)
        return 1
    print("wrote", png)
    if a.docx:
        from docx_util import new_document, set_page_a4
        doc = new_document()
        set_page_a4(doc.sections[0])
        add_architecture_page(doc, cfg, png)
        d = Path(a.out) / "how-i-did-it.docx"
        doc.save(str(d))
        print("wrote", d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
