#!/usr/bin/env python3
"""My Style Format, assemble module: one YAML config in, DOCX and PDF out.

    python assemble/build.py examples/pss-bca-s114/config.yaml

Stages (each is timed with --timings):
  handwriting   use the pre-rendered images in paths.handwriting, or render them with the private style
                (--style PATH or $MSF_STYLE, with --rerender). Words are cached, so the next run is fast.
  qr            repo, video and per-program QR codes
  docx          cover, index, proof page, verification table, architecture page, one section per program
  pdf           LibreOffice converts the DOCX once. The index uses PAGEREF fields, so page numbers are
                right in that single pass. A second pass only runs if the check below finds a mismatch.
  finish        PDF metadata, and the diagonal watermark when `watermark: true`
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for d in ("common", "cover", "proof-page", "integrity", "watermark", "architecture"):
    sys.path.insert(0, str(ROOT / d))

import yaml  # noqa: E402
from docx.enum.section import WD_SECTION  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Mm  # noqa: E402

import architecture as arch  # noqa: E402
import cover as cover_mod  # noqa: E402
import integrity as integ  # noqa: E402
import proof_page as proof  # noqa: E402
import watermark as wm  # noqa: E402
from docx_util import (FONT, GREY, INK, MONO, add_bookmark, add_body, add_double_page_border, add_label,  # noqa: E402
                       add_p, add_page_field, add_pageref, cell_text, convert_to_pdf, disable_table_indent,
                       new_document, picture, set_cell_borders, set_cell_margins, set_col_widths,
                       set_page_a4, set_paragraph_spacing, set_run_font, set_table_borders, set_table_width,
                       shade_cell)

C = WD_ALIGN_PARAGRAPH.CENTER


class Timer:
    def __init__(self):
        self.t = {}

    def run(self, name, fn, *a, **k):
        t0 = time.time()
        r = fn(*a, **k)
        self.t[name] = self.t.get(name, 0) + time.time() - t0
        return r

    def report(self):
        tot = sum(self.t.values())
        return "  ".join(f"{k} {v:.1f}s" for k, v in self.t.items()) + f"  | total {tot:.1f}s"


# ---------------------------------------------------------------- handwriting stage

def handwriting_jobs(cfg: dict, base: Path) -> list[dict]:
    """The jobs file for handwriting/compose.py: one aim per program, the code of the handwritten ones."""
    hw, src = cfg.get("handwriting", {}), (base / cfg["paths"]["src"]).resolve()
    jobs = []
    if hw.get("aims", True):
        jobs += [{"name": f"aim_{p['num']:02d}", "kind": "aim", "text": p["aim"]} for p in cfg["programs"]]
    for p in cfg["programs"]:
        if p.get("handwritten"):
            j = {"name": f"code_{p['num']:02d}", "kind": "code", "file": str(src / p["source"])}
            if hw.get("code_from"):
                j["from"] = hw["code_from"]
            jobs.append(j)
    if cfg.get("student", {}).get("signature"):
        jobs.append({"name": "sig", "kind": "sig", "text": cfg["student"]["name"]})
    return jobs


def handwriting_stage(cfg: dict, base: Path, out_dir: Path, args) -> Path:
    """Use the shipped images, or render them with handwriting/compose.py in its own Python.

    The writer needs heavy libraries (the Ductus environment), so it runs as a separate process:
    set $MSF_PYTHON to the interpreter that has them. Words are cached between runs."""
    shipped = base / cfg["paths"]["handwriting"]
    style = args.style or os.environ.get("MSF_STYLE")
    hw = cfg.get("handwriting", {})
    needed = [f"aim_{p['num']:02d}.png" for p in cfg["programs"]] if hw.get("aims", True) else []
    needed += [f"code_{p['num']:02d}.png" for p in cfg["programs"] if p.get("handwritten")]
    if cfg.get("student", {}).get("signature") and not cfg["cover"]["submitted_by"].get("signature_image"):
        needed.append("signature.png")
    missing = [n for n in needed if not (shipped / n).exists()]
    if not (args.rerender or missing):
        return shipped
    if not style:
        raise SystemExit("Handwriting images are missing (" + ", ".join(missing[:3]) + " ...) and no style is set.\n"
                         "Pass --style PATH (or set MSF_STYLE) to render them with your private style folder.")
    out = out_dir / "handwriting"
    out.mkdir(parents=True, exist_ok=True)
    jf = out_dir / "handwriting-jobs.yaml"
    jf.write_text(yaml.safe_dump({"jobs": handwriting_jobs(cfg, base)}, sort_keys=False, allow_unicode=True))
    cmd = [os.environ.get("MSF_PYTHON", sys.executable), str(ROOT / "handwriting" / "compose.py"), "jobs", str(jf),
           "--style", str(Path(style).expanduser()), "--out", str(out),
           "--keep-glyphs", str(hw.get("keep_glyphs", "all")), "--force-glyph", ",".join(hw.get("force_glyph", []))]
    if hw.get("splits"):
        (out_dir / "splits.json").write_text(json.dumps(hw["splits"]))
        cmd += ["--splits", str(out_dir / "splits.json")]
    if hw.get("picks"):
        cmd += ["--picks", str((base / hw["picks"]).resolve())]
    if args.cache:
        cmd += ["--cache", args.cache]
    if args.workers:
        cmd += ["--workers", str(args.workers)]
    if args.ductus_src:
        cmd += ["--ductus-src", args.ductus_src]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("handwriting render failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    print([l for l in r.stdout.splitlines() if l.startswith("composed")][-1])
    return out


# ---------------------------------------------------------------- page chrome

def short_repo(cfg):
    return wm.repo_short(cfg)


def set_footer(cfg, section, pid, numbered=True, first_body=False):
    section.footer.is_linked_to_previous = False
    section.header.is_linked_to_previous = False
    for p in section.header.paragraphs:
        p.text = ""
    fp = section.footer.paragraphs[0]
    fp.text = ""
    set_paragraph_spacing(fp, 0, 0, align=C)
    set_run_font(fp.add_run(f"{cfg['student']['name']} | {short_repo(cfg)}"), FONT, 9, color=GREY)
    fp2 = section.footer.add_paragraph()
    set_paragraph_spacing(fp2, 0, 0, align=C)
    set_run_font(fp2.add_run(f"Page ID: {pid}" + ("   |   Page " if numbered else "")), MONO, 7.5, color=GREY)
    if numbered:
        add_page_field(fp2)
        for run in fp2.runs[1:]:
            set_run_font(run, MONO, 7.5, color=GREY)
    sp = section._sectPr
    for c in list(sp):
        if c.tag == qn("w:pgNumType"):
            sp.remove(c)
    if first_body:
        n = OxmlElement("w:pgNumType")
        n.set(qn("w:start"), "2")
        sp.append(n)


def new_section(doc, cfg, pid, first_body=False):
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    set_page_a4(s, left=20, right=20, top=16, bottom=14)
    s.footer_distance = Mm(7)
    set_footer(cfg, s, pid, first_body=first_body)
    return s


# ---------------------------------------------------------------- content

def add_index(doc, cfg, pagemap, has_arch):
    add_p(doc, "Index", size=18, bold=True, after=8, align=C)
    add_p(doc, f"{cfg['course']['title']}  ({cfg['course']['code']})", size=12, align=C, after=12)
    progs = cfg["programs"]
    t = doc.add_table(rows=1 + len(progs), cols=6)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width(t, int(Mm(170)))
    set_col_widths(t, (Mm(14), Mm(76), Mm(14), Mm(20), Mm(22), Mm(24)))
    disable_table_indent(t)
    set_table_borders(t, sz="8")
    for i, h in enumerate(["S.No.", "Practical", "Unit", "Page No.", "Date", "Signature"]):
        c = t.rows[0].cells[i]
        set_cell_margins(c, 60, 60, 60, 60)
        shade_cell(c, "D9D9D9")
        cell_text(c, h, size=11, bold=True, center=i != 1)
    for k, pr in enumerate(progs, 1):
        row = t.rows[k]
        for i, v in enumerate([str(pr["num"]), pr["title"], pr["unit"], None, "", ""]):
            c = row.cells[i]
            set_cell_margins(c, 70, 70, 60, 60)
            p = cell_text(c, v or "", size=11, bold=i == 0, center=i != 1)
            if v is None:
                add_pageref(p, f"prog{pr['num']}", pagemap.get(f"prog{pr['num']}", 1))
    for label, key in [("Proof of Work (GitHub, video and verification table)", "proof"),
                       ("How I did it (my workflow for this file)", "arch")]:
        if key == "arch" and not has_arch:
            continue
        p = add_p(doc, f"{label}: page ", size=11, before=10 if key == "proof" else 2, after=0)
        add_pageref(p, key, pagemap.get(key, 1))


def add_algorithm(doc, steps):
    for i, step in enumerate(steps, 1):
        p = doc.add_paragraph()
        set_paragraph_spacing(p, 0, 2, line=16, exact=True)
        p.paragraph_format.left_indent = Mm(7)
        p.paragraph_format.first_line_indent = Mm(-7)
        set_run_font(p.add_run(f"{i}.  {step}"), FONT, 12, color=INK)


def code_block(doc, src):
    t = doc.add_table(rows=1, cols=1)
    set_table_width(t, int(Mm(170)))
    set_col_widths(t, (Mm(170),))
    disable_table_indent(t)
    c = t.cell(0, 0)
    shade_cell(c, "F2F2F2")
    set_cell_borders(c, color="666666", sz="8")
    set_cell_margins(c, 60, 60, 100, 100)
    p = c.paragraphs[0]
    set_paragraph_spacing(p, 0, 0, line=9.4, exact=True)
    set_run_font(p.add_run(src.rstrip()), MONO, 7.8, color=INK)


def add_practical(doc, cfg, base, pr, row, hand: Path, qr_dir: Path):
    from PIL import Image
    n, repo = pr["num"], cfg["repo"]
    src_dir = base / cfg["paths"]["src"]
    shots = base / cfg["paths"]["screenshots"]
    h = add_p(doc, f"Unit {pr['unit']}  |  Practical {n}", size=12, bold=True, after=2)
    add_bookmark(h, f"prog{n}", 100 + n)
    add_p(doc, pr["title"], size=16, bold=True, after=6)
    add_label(doc, "Scenario")
    add_body(doc, pr["scenario"])
    aims = cfg.get("handwriting", {}).get("aims", True)
    if aims:
        add_label(doc, "Aim  (in my handwriting)")
        picture(doc, hand / f"aim_{n:02d}.png", 150, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=2)
    else:
        add_label(doc, "Aim")
        add_body(doc, pr["aim"])
    add_label(doc, "Algorithm")
    add_algorithm(doc, pr["algorithm"])
    if pr.get("handwritten"):
        lab = add_label(doc, "Program  (written by hand)")
        lab.paragraph_format.page_break_before = True
        w, hh = Image.open(hand / f"code_{n:02d}.png").size
        picture(doc, hand / f"code_{n:02d}.png", min(170, 235 * w / hh), align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=4)
        add_body(doc, f"The same code is in {pr['source']} in my GitHub repo (with a comment block on top).", after=0)
    else:
        add_label(doc, "Program")
        code_block(doc, (src_dir / pr["source"]).read_text())
    hd = add_p(doc, f"Practical {n}  |  Output", size=14, bold=True, after=4)
    hd.paragraph_format.page_break_before = True
    runs = len(pr.get("runs", [])) or 1
    add_body(doc, "Screenshot of my Linux terminal. The program was built with make (gcc -Wall -Wextra) and run "
                  f"{'once' if runs == 1 else str(runs) + ' times with different inputs'}. No warnings. (The empty "
                  "lower part of the window is cut off here. The full screenshot is in the screenshots folder of "
                  "my repo.)", after=6)
    picture(doc, shots / (Path(pr["source"]).stem + ".png"), 170, before=0, after=6)
    t = doc.add_table(rows=1, cols=2)
    set_table_width(t, int(Mm(170)))
    set_col_widths(t, (Mm(28), Mm(142)))
    disable_table_indent(t)
    set_table_borders(t, color="999999", sz="4")
    a, b = t.rows[0].cells
    set_cell_margins(a, 40, 40, 40, 40)
    set_cell_margins(b, 60, 60, 120, 60)
    p = a.paragraphs[0]
    set_paragraph_spacing(p, 0, 0, align=C)
    p.add_run().add_picture(str(qr_dir / f"{n:02d}.png"), width=Mm(24))
    cell_text(b, "Source file on GitHub (scan the QR code):", size=10, bold=True)
    cell_text(b, f"{short_repo(cfg)}/blob/main/{pr['source']}", size=8.5, mono=True, first=False)
    cell_text(b, f"SHA-256: {row['sha']}", size=7, mono=True, first=False)
    cell_text(b, f"Build stamp in output: commit {repo['commit']}   |   Page ID: {row['pid']}", size=8, mono=True,
              first=False)
    add_label(doc, "Result")
    add_body(doc, pr["result"], after=0)


def build_docx(cfg, base, pagemap, hand, qr_dir, rows, arch_png, signature, out_docx):
    doc = new_document()
    cs = doc.sections[0]
    set_page_a4(cs, left=22, right=22, top=20, bottom=18)
    add_double_page_border(cs, sz="18", space="14")
    cs.footer_distance = Mm(6)
    set_footer(cfg, cs, integ.page_id(cfg, "COVER"), numbered=False)
    cover_mod.add_cover(doc, cfg, base, signature)
    new_section(doc, cfg, integ.page_id(cfg, "INDEX"), first_body=True)
    add_index(doc, cfg, pagemap, arch_png is not None)
    new_section(doc, cfg, integ.page_id(cfg, "PROOF"))
    proof.add_proof(doc, cfg, qr_dir)
    integ.add_verification_table(doc, cfg, rows)
    proof.add_declaration(doc, cfg, signature)
    bm = doc.paragraphs[[p.text for p in doc.paragraphs].index("Proof of Work")]
    add_bookmark(bm, "proof", 90)
    if arch_png is not None:
        new_section(doc, cfg, integ.page_id(cfg, "ARCH"))
        arch.add_architecture_page(doc, cfg, arch_png)
        ah = doc.paragraphs[[p.text for p in doc.paragraphs].index(
            cfg.get("architecture", {}).get("title", "How I did it") if isinstance(cfg.get("architecture"), dict)
            else "How I did it")]
        add_bookmark(ah, "arch", 91)
    by_num = {r["num"]: r for r in rows if r["num"]}
    for pr in cfg["programs"]:
        new_section(doc, cfg, by_num[pr["num"]]["pid"])
        add_practical(doc, cfg, base, pr, by_num[pr["num"]], hand, qr_dir)
    cp = doc.core_properties
    cp.author = cp.last_modified_by = cfg["student"]["name"]
    cp.title = cfg["document"]["file_title"]
    cp.subject = f"{cfg['course']['code']} practical file"
    cp.keywords = cfg["repo"]["url"]
    cp.comments = ""
    doc.save(str(out_docx))


# ---------------------------------------------------------------- PDF checks

def pdf_pages(pdf: Path) -> list[str]:
    txt = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    pages = txt.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def discover(pages: list[str], cfg: dict) -> dict:
    found = {}
    arch_title = cfg.get("architecture", {}).get("title", "How I did it") if isinstance(cfg.get("architecture"), dict) \
        else "How I did it"
    for i, t in enumerate(pages, 1):
        if "Proof of Work" in t and "YouTube" in t and "proof" not in found:
            found["proof"] = i
        if arch_title in t and "Build with stamp" in t and "arch" not in found:
            found["arch"] = i
        if "Scenario" in t:
            m = re.search(r"Practical\s+(\d+)", t)
            if m and f"prog{m.group(1)}" not in found:
                found[f"prog{m.group(1)}"] = i
    return found


def index_ok(pages, found, cfg) -> bool:
    """True when the index page (page 2) shows the page numbers that discover() found."""
    idx = pages[1]
    nums = re.findall(r"^\d+$", idx, re.M)
    shown = [int(x) for x in nums]
    want = [found[f"prog{p['num']}"] for p in cfg["programs"]]
    return all(w in shown for w in want) and str(found.get("proof", "")) in idx


# ---------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--style", help="private handwriting style folder (or $MSF_STYLE)")
    ap.add_argument("--rerender", action="store_true", help="render the handwriting again instead of using the shipped images")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--cache", default=None)
    ap.add_argument("--ductus-src", default=None)
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--legacy-passes", action="store_true", help="always run 3 layout passes (the old way, for timing)")
    ap.add_argument("--timings", action="store_true")
    ap.add_argument("--out", help="output folder (default: config document.output_dir next to the config)")
    a = ap.parse_args(argv)

    cp = Path(a.config).resolve()
    base = cp.parent
    cfg = yaml.safe_load(cp.read_text())
    out_dir = Path(a.out).resolve() if a.out else base / cfg["document"].get("output_dir", "build")
    out_dir.mkdir(parents=True, exist_ok=True)
    name = cfg["document"]["output_name"]
    docx_path, pdf_path = out_dir / f"{name}.docx", out_dir / f"{name}.pdf"
    T = Timer()

    hand = T.run("handwriting", handwriting_stage, cfg, base, out_dir, a)

    qr_dir = out_dir / "qr"
    qr_dir.mkdir(exist_ok=True)

    def make_qrs():
        proof.make_qr(cfg["repo"]["url"], qr_dir / "repo.png")
        proof.make_qr(cfg["video"]["url"], qr_dir / "youtube.png")
        for p in cfg["programs"]:
            proof.make_qr(f"{cfg['repo']['url']}/blob/main/{p['source']}", qr_dir / f"{p['num']:02d}.png")
    T.run("qr", make_qrs)

    rows = T.run("integrity", integ.collect, cfg, base)
    arch_png = None
    arch_cfg = cfg.get("architecture", {"enabled": True})
    if arch_cfg is True or (isinstance(arch_cfg, dict) and arch_cfg.get("enabled", True)):
        _, arch_png = T.run("architecture", arch.make_assets, cfg, out_dir / "architecture")
        if arch_png is None:
            print("warning: no SVG renderer (rsvg-convert or cairosvg), so the architecture page is skipped",
                  file=sys.stderr)
    signature = cover_mod.student_signature_image(cfg, base, hand)

    pm_file = out_dir / ".pagemap.json"
    pagemap = json.loads(pm_file.read_text()) if pm_file.exists() else {}
    passes = 0
    while True:
        passes += 1
        T.run("docx", build_docx, cfg, base, pagemap, hand, qr_dir, rows, arch_png, signature, docx_path)
        if a.no_pdf:
            print("wrote", docx_path)
            print(T.report())
            return 0
        raw = T.run("pdf", convert_to_pdf, docx_path, out_dir / "raw")
        pages = pdf_pages(raw)
        found = discover(pages, cfg)
        ok = index_ok(pages, found, cfg)
        if (ok and not (a.legacy_passes and passes < 3)) or passes >= 3:
            break
        pagemap = found
    pm_file.write_text(json.dumps(found))
    T.run("finish", wm.finish_pdf, raw, pdf_path, cfg)
    print(f"wrote {docx_path}\nwrote {pdf_path}  ({len(pages)} pages, {passes} layout pass{'es' if passes > 1 else ''}"
          f"{'' if ok else ', INDEX MAY BE STALE'})")
    print(T.report())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
