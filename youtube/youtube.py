#!/usr/bin/env python3
"""My Style Format, youtube module: the title and description for the proof video, and a checklist.

    python youtube/youtube.py config.yaml

Prints the title and description to paste into YouTube Studio, plus the upload checklist.
Nothing is uploaded by this script: you upload the video yourself, from your own account.
After the upload, put the link in `video.url` and `video.caption` in the config and build again.
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml


def title(cfg: dict) -> str:
    return f"{cfg['course']['title']} ({cfg['course']['code']}) | Practical Outputs | {cfg['student']['name']}"


def description(cfg: dict) -> str:
    n = len(cfg["programs"])
    lines = [f"Practical outputs for {cfg['course']['title']} ({cfg['course']['code']}) by {cfg['student']['name']}.",
             "",
             f"I compile and run all {n} programs on my own Linux terminal. The prompt, the date and the build "
             "stamp (date, time and git commit) are real.",
             "",
             f"Source code and screenshots: {cfg['repo']['url']}",
             f"Commit used for the build stamp: {cfg['repo']['commit']}",
             "", "Programs:"]
    lines += [f"{p['num']:02d}  {p['title']}" for p in cfg["programs"]]
    return "\n".join(lines)


CHECKLIST = """\
Before you upload
  [ ] Watch the video once. No hostname, path or account name you do not want public (scrub.py check).
  [ ] 1080p, H.264, about 2-4 minutes.
After you click Upload
  [ ] Title and description: paste the text above.
  [ ] Audience: "No, it's not made for kids".
  [ ] Visibility: Public (so anyone with the QR code can watch).
  [ ] Copy the youtu.be link.
Then
  [ ] Put the link in the config: video.url, and one line in video.caption.
  [ ] Run the build again. The proof page and its QR code now carry the link.
  [ ] Add the link to the repo README and commit it. Keep the build-stamp commit as it is."""


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    cfg = yaml.safe_load(Path(sys.argv[1]).read_text())
    print("TITLE\n" + title(cfg) + "\n\nDESCRIPTION\n" + description(cfg) + "\n\nCHECKLIST\n" + CHECKLIST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
