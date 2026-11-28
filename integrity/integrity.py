#!/usr/bin/env python3
"""My Style Format, integrity module.

Gives every page of the assignment an ID that is tied to the source it shows:

    PREFIX-COURSE-Pnn-COMMIT-HASH8      e.g.  PJ-S114-P03-a9f00d0-52f1c0de

  PREFIX   your initials (config: integrity.prefix)
  COURSE   short course code (integrity.course_short)
  Pnn      program number
  COMMIT   the git commit that the build stamp in the program output points to (repo.commit)
  HASH8    first 8 hex digits of the SHA-256 of that program's source file

Change one byte of the program and its page ID no longer matches the verification table.
The table lists the full SHA-256 of every source file, so anyone can run `sha256sum file.c`.

Standalone:   python integrity/integrity.py config.yaml [--write hashes.txt] [--check hashes.txt]
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def ids(cfg: dict) -> tuple[str, str, str]:
    i = cfg.get("integrity", {})
    prefix = i.get("prefix", "".join(w[0] for w in cfg["student"]["name"].split()).upper())
    course = i.get("course_short", cfg["course"].get("short", cfg["course"]["code"]))
    return prefix, course, cfg["repo"]["commit"]


def page_id(cfg: dict, kind: str, sha: str | None = None) -> str:
    """kind: 'COVER', 'INDEX', 'PROOF', 'ARCH' or a program number (int)."""
    prefix, course, commit = ids(cfg)
    if isinstance(kind, int):
        return f"{prefix}-{course}-P{kind:02d}-{commit}-{sha[:8]}"
    return f"{prefix}-{course}-{kind}-{commit}"


def collect(cfg: dict, base: Path) -> list[dict]:
    """One row per source file: file, sha256, page id. Extra files (headers) get no page ID."""
    src = base / cfg["paths"]["src"]
    rows = []
    for pr in cfg["programs"]:
        f = src / pr["source"]
        if not f.exists():
            raise SystemExit(f"source file missing: {f}")
        sha = sha256_file(f)
        rows.append(dict(file=pr["source"], sha=sha, pid=page_id(cfg, pr["num"], sha), num=pr["num"]))
    for extra in cfg.get("integrity", {}).get("extra_files", []):
        rows.append(dict(file=extra, sha=sha256_file(src / extra), pid="(header)", num=None))
    return rows


def write_hashes(rows: list[dict], path: Path) -> None:
    path.write_text("".join(f"{r['sha']}  {r['file']}\n" for r in rows))


def check_hashes(rows: list[dict], path: Path) -> list[str]:
    want = {l.split()[1]: l.split()[0] for l in path.read_text().splitlines() if l.strip()}
    return [r["file"] for r in rows if want.get(r["file"]) != r["sha"]]


def add_verification_table(doc, cfg: dict, rows: list[dict], page_break: bool = True) -> None:
    from docx.shared import Mm
    from docx_util import (add_label, add_p, cell_text, disable_table_indent, set_cell_margins, set_col_widths,
                           set_table_borders, set_table_width, shade_cell, GREY)
    lab = add_label(doc, "Verification table")
    lab.paragraph_format.page_break_before = page_break
    first = rows[0]["file"] if rows else "file.c"
    add_p(doc, f"SHA-256 of each source file in commit {cfg['repo']['commit']}. "
               f"Anyone can check it with: sha256sum {first}", size=10, after=4, color=GREY)
    t = doc.add_table(rows=1 + len(rows), cols=3)
    set_table_width(t, int(Mm(174)))
    set_col_widths(t, (Mm(38), Mm(86), Mm(50)))
    disable_table_indent(t)
    set_table_borders(t, color="000000", sz="4")
    for i, h in enumerate(["File", "SHA-256", "Page ID (in the footer)"]):
        c = t.rows[0].cells[i]
        shade_cell(c, "D9D9D9")
        set_cell_margins(c, 40, 40, 60, 60)
        cell_text(c, h, size=10, bold=True)
    for ri, r in enumerate(rows, 1):
        for i, val in enumerate([r["file"], r["sha"], r["pid"]]):
            c = t.rows[ri].cells[i]
            set_cell_margins(c, 30, 30, 60, 60)
            cell_text(c, val, size=6.1 if i == 1 else (7.2 if i == 2 else 9), mono=i > 0)


def main(argv=None) -> int:
    import yaml
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--write", help="write a sha256sum-style file")
    ap.add_argument("--check", help="compare with a sha256sum-style file, exit 1 on any difference")
    a = ap.parse_args(argv)
    cp = Path(a.config).resolve()
    cfg = yaml.safe_load(cp.read_text())
    rows = collect(cfg, cp.parent)
    for r in rows:
        print(f"{r['sha']}  {r['file']:28s} {r['pid']}")
    if a.write:
        write_hashes(rows, Path(a.write))
    if a.check:
        bad = check_hashes(rows, Path(a.check))
        if bad:
            print("MISMATCH:", ", ".join(bad), file=sys.stderr)
            return 1
        print("all hashes match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
