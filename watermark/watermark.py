#!/usr/bin/env python3
"""My Style Format, watermark module.

Two jobs on the finished PDF:
  1. PDF metadata (Author, Title, Subject, Keywords, Creator). Always on.
  2. A light diagonal watermark with your name and repo on every page. OFF by default.
     Turn it on with `watermark: true` in the config (or `watermark: {text: "...", opacity: 0.07}`).

Standalone:   python watermark/watermark.py in.pdf out.pdf config.yaml
"""
from __future__ import annotations

import io
import sys
from pathlib import Path


def settings(cfg: dict) -> dict | None:
    w = cfg.get("watermark", False)
    if not w:
        return None
    base = {"text": f"{cfg['student']['name']} | {repo_short(cfg)}", "opacity": 0.07, "angle": 52, "size": 25}
    return {**base, **(w if isinstance(w, dict) else {})}


def repo_short(cfg: dict) -> str:
    return cfg["repo"]["url"].replace("https://", "").replace("http://", "")


def metadata(cfg: dict) -> dict:
    name = cfg["student"]["name"]
    return {"/Author": name, "/Title": cfg["document"]["file_title"],
            "/Subject": f"{cfg['course']['title']} ({cfg['course']['code']}) practical file",
            "/Keywords": f"{name}, {cfg['course']['code']}, {cfg['repo']['url']}", "/Creator": name}


def finish_pdf(raw: Path, out: Path, cfg: dict) -> None:
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=str(raw))
    ws = settings(cfg)
    if ws:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.saveState()
        c.setFillColorRGB(0.35, 0.40, 0.60, alpha=ws["opacity"])
        c.translate(A4[0] / 2, A4[1] / 2)
        c.rotate(ws["angle"])
        c.setFont("Helvetica-Bold", ws["size"])
        c.drawCentredString(0, 0, ws["text"])
        c.restoreState()
        c.showPage()
        c.save()
        mark = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
        for pg in w.pages:
            pg.merge_page(mark)
    w.add_metadata(metadata(cfg))
    with open(out, "wb") as f:
        w.write(f)


def main(argv=None) -> int:
    import yaml
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    finish_pdf(Path(sys.argv[1]), Path(sys.argv[2]), yaml.safe_load(Path(sys.argv[3]).read_text()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
