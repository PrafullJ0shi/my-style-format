#!/usr/bin/env python3
"""Draws docs/pipeline.svg (the README diagram) with the same renderer as the architecture module."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "architecture"))
import architecture as A  # noqa: E402

STEPS = [
    dict(name="config.yaml", sub="one file per assignment", acc=True, edge="RUN", text=""),
    dict(name="terminal-proof", sub="one session: shots + video", acc=False, edge="SHOTS", text=""),
    dict(name="handwriting", sub="Ductus, word cache", acc=False, edge="PNGS", text=""),
    dict(name="integrity", sub="SHA-256, page IDs", acc=False, edge="HASHES", text=""),
    dict(name="page modules", sub="cover, proof, how-I-did-it", acc=False, edge="PAGES", text=""),
    dict(name="assemble", sub="DOCX, one LibreOffice pass", acc=False, edge="DOCX", text=""),
    dict(name="PDF", sub="metadata, watermark opt-in", acc=True, edge="UPLOAD", text=""),
    dict(name="publish", sub="GitHub + YouTube link", acc=False, edge="", text=""),
]
svg = A.draw(STEPS, "MY STYLE FORMAT  |  PIPELINE", "My Style Format pipeline",
             "A config file drives terminal capture, handwriting and integrity hashes, which assemble into a "
             "DOCX and a PDF, and the video link goes back into the config.",
             "Accent: the input you write and the file you hand in", slug="pipeline")
(ROOT / "docs" / "pipeline.svg").write_text(svg)
print("wrote docs/pipeline.svg")
