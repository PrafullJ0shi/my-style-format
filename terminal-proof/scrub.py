#!/usr/bin/env python3
"""Check a recording for text you do not want public (a hostname, a path), and cut a section out.

    python terminal-proof/scrub.py check VIDEO TEXT [TEXT ...]    look at one frame per second
    python terminal-proof/scrub.py cut VIDEO START END OUT        remove START..END (seconds)

`check` uses OCR when `tesseract` is installed. Without it, it writes a contact sheet of the
sampled frames (VIDEO.sheet.png) and tells you to look at it, because no tool can promise there
is no match. The simplest protection is to not type the command at all: session.py leaves
`uname -a` out unless terminal.show_uname is true.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def check(video: Path, needles: list[str]) -> int:
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vf", "fps=1,scale=1920:-1",
                    str(tmp / "f%04d.png")], check=True)
    frames = sorted(tmp.glob("f*.png"))
    if shutil.which("tesseract"):
        hits = []
        for i, f in enumerate(frames):
            txt = subprocess.run(["tesseract", str(f), "-", "--psm", "6"], capture_output=True, text=True).stdout.lower()
            hits += [(i, n) for n in needles if n.lower() in txt]
        for sec, n in hits:
            print(f"FOUND '{n}' at about {sec}s")
        print(f"checked {len(frames)} frames with OCR: {'found text' if hits else 'no match'}")
        return 1 if hits else 0
    from PIL import Image
    thumbs = [Image.open(f).resize((480, 270)) for f in frames]
    cols = 6
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 480, rows * 270), "white")
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 480, (i // cols) * 270))
    out = video.with_suffix(".sheet.png")
    sheet.save(out)
    print(f"tesseract is not installed, so no automatic check was possible. Review {out} yourself.")
    return 2


def cut(video: Path, start: float, end: float, out: Path) -> None:
    tmp = Path(tempfile.mkdtemp())
    a, b = tmp / "a.mp4", tmp / "b.mp4"
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an"]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-t", str(start), *enc, str(a)], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(end), "-i", str(video), *enc, str(b)], check=True)
    (tmp / "l.txt").write_text(f"file '{a}'\nfile '{b}'\n")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"),
                    "-c", "copy", str(out)], check=True)
    print("wrote", out)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "check":
        sys.exit(check(Path(sys.argv[2]), sys.argv[3:]))
    if len(sys.argv) == 6 and sys.argv[1] == "cut":
        cut(Path(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), Path(sys.argv[5]))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
