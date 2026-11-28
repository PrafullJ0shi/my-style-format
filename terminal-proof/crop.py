#!/usr/bin/env python3
"""Cut the empty lower part off terminal screenshots, keeping the full width.

    python terminal-proof/crop.py IN_DIR OUT_DIR [--pad 28]

The full screenshots stay in the repo. The cropped ones go in the PDF, so the page is not
mostly blank paper.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def crop(src: Path, dst: Path, pad: int = 28, bg_tol: int = 10) -> None:
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(int)
    bg = np.median(a[-300:-100, 100:400].reshape(-1, 3), axis=0)      # the window background
    ink = (np.abs(a[:, :-80] - bg).sum(axis=2) > bg_tol).any(axis=1)   # ignore the mouse pointer in the corner
    rows = np.where(ink)[0]
    bottom = min(a.shape[0], (rows.max() if len(rows) else a.shape[0]) + pad)
    im.crop((0, 0, im.width, int(bottom))).save(dst, optimize=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--pad", type=int, default=28)
    a = ap.parse_args(argv)
    Path(a.dst).mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(Path(a.src).glob("*.png")):
        crop(f, Path(a.dst) / f.name, a.pad)
        n += 1
    print(f"cropped {n} screenshot(s) into {a.dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
