#!/usr/bin/env python3
"""My Style Format, terminal-proof module: ONE scripted terminal session makes everything.

    python terminal-proof/session.py examples/pss-bca-s114/config.yaml --out capture/

In one run, on a private virtual display, it
  1. opens a real terminal with the branded prompt (user@host, real time zone),
  2. starts a 1080p screen recording,
  3. types the commands like a person: clone, ls, git log, date, then for every program
     `clear`, `date`, `make NAME`, `./NAME` and the inputs from the config,
  4. takes the screenshot of each program from that same run,
  5. stops, adds a title card, and writes outputs.mp4,
  6. crops the empty lower part of every screenshot for the PDF.
So the screenshots and the video can never disagree, and the capture costs one pass, not two.

Needs: Xvfb, xfwm4, xfce4-terminal, xdotool, ffmpeg, git, gcc, make.  Python: PyYAML, Pillow, numpy.
Config: `terminal:` block and each program's `runs:` (a list of runs, each a list of typed inputs).
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml


class Session:
    def __init__(self, cfg: dict, out: Path, display: str, speed: float, home: Path):
        self.cfg, self.out, self.display, self.speed, self.home = cfg, out, display, speed, home
        self.tm = cfg.get("terminal", {})
        self.env = dict(os.environ, DISPLAY=display)
        self.procs: list[subprocess.Popen] = []
        self.win = None
        self.rec: subprocess.Popen | None = None
        self.title = f"{self.tm.get('user', 'user')}@{self.tm.get('host', 'linux')}"

    # ------------------------------------------------------------ plumbing
    def sh(self, *cmd, **kw):
        return subprocess.run(cmd, env=self.env, capture_output=True, text=True, **kw)

    def pause(self, s: float):
        time.sleep(s / self.speed)

    def start_display(self):
        if self.sh("xdpyinfo").returncode == 0:
            return
        self.procs.append(subprocess.Popen(["Xvfb", self.display, "-screen", "0", "1920x1080x24", "-ac", "-nolisten", "tcp"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for _ in range(50):
            time.sleep(0.2)
            if self.sh("xdpyinfo").returncode == 0:
                break
        else:
            raise SystemExit(f"could not start Xvfb on {self.display}")
        wm = ["dbus-launch", "--exit-with-session", "xfwm4", "--compositor=off"] if shutil.which("dbus-launch") \
            else ["xfwm4", "--compositor=off"]
        self.procs.append(subprocess.Popen(wm, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(1.5)

    def start_terminal(self):
        self.home.mkdir(parents=True, exist_ok=True)
        rc = (Path(__file__).parent / "prompt.bashrc").read_text()
        for k, v in {"@HOME@": str(self.home), "@TZ@": self.tm.get("timezone", "UTC"),
                     "@USER@": self.tm.get("user", "user"), "@HOST@": self.tm.get("host", "linux")}.items():
            rc = rc.replace(k, v)
        (self.home / ".bashrc").write_text(rc)
        repo_dir = self.repo_dir()
        title = f"{self.title}: ~/{repo_dir}"
        self.procs.append(subprocess.Popen(
            ["xfce4-terminal", "--disable-server", "--maximize", "--hide-menubar", "--hide-toolbar", "--hide-scrollbar",
             f"--font={self.tm.get('font', 'DejaVu Sans Mono 19')}", "--color-bg=#fdfdfb", "--color-text=#1b1b1b",
             f"--title={title}", "--dynamic-title-mode=none", "-x", "bash", "--rcfile", str(self.home / ".bashrc"), "-i"],
            env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for _ in range(60):
            time.sleep(0.25)
            r = self.sh("xdotool", "search", "--name", self.title)
            if r.stdout.split():
                self.win = r.stdout.split()[0]
                break
        else:
            raise SystemExit("terminal window did not appear")
        time.sleep(1.0)
        self.sh("xdotool", "mousemove", "1915", "1075")
        self.sh("xdotool", "windowfocus", "--sync", self.win)

    def repo_dir(self) -> str:
        return self.tm.get("clone_dir") or self.cfg["repo"]["url"].rstrip("/").split("/")[-1]

    # ------------------------------------------------------------ typing
    def type(self, text: str, wait: float = 0.8, delay: int = 45):
        self.sh("xdotool", "type", "--delay", str(delay), "--", text)
        self.pause(0.25)
        self.sh("xdotool", "key", "Return")
        self.pause(wait)

    def answer(self, text: str):
        self.pause(0.5)
        self.sh("xdotool", "type", "--delay", "110", "--", text)
        self.pause(0.2)
        self.sh("xdotool", "key", "Return")
        self.pause(0.6)

    def shot(self, name: str):
        self.pause(1.2)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "x11grab", "-video_size", "1920x1080",
                        "-i", self.display, "-frames:v", "1", str(self.out / "screenshots" / f"{name}.png")],
                       env=self.env, check=True)
        self.pause(1.5)

    # ------------------------------------------------------------ recording
    def start_record(self):
        self.rec = subprocess.Popen(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "x11grab", "-framerate", "30", "-video_size", "1920x1080",
             "-i", self.display, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
             str(self.out / "raw.mp4")], env=self.env, stdin=subprocess.PIPE)
        time.sleep(1.5)

    def stop_record(self):
        if self.rec:
            self.rec.stdin.write(b"q")
            self.rec.stdin.flush()
            self.rec.wait(timeout=60)

    # ------------------------------------------------------------ the script
    def run(self):
        tm, repo = self.tm, self.cfg["repo"]
        (self.out / "screenshots").mkdir(parents=True, exist_ok=True)
        self.start_display()
        self.start_terminal()
        self.start_record()
        self.type("clear", 0.5)
        d = self.repo_dir()
        if tm.get("clone", True):
            self.type(f"git clone {repo['url']}.git {d}", 3)
        self.type(f"cd {d}", 0.5)
        for c in tm.get("intro", ["ls", "git log --oneline", "date"]):
            self.type(c, 1.5)
        if tm.get("show_uname", False):
            self.type("uname -a", 2.5)
        for pr in self.cfg["programs"]:
            name = Path(pr["source"]).stem
            self.type("clear", 0.5)
            self.type("date", 0.6)
            self.type(f"make {name}", 1.2)
            for run in pr.get("runs", [[]]):
                self.type(f"./{name}", 0.4)
                for v in run:
                    self.answer(v)
                self.pause(0.6)
            self.shot(name)
        self.type("clear", 0.5)
        for c in tm.get("outro", ["ls", "git log --oneline -3", "date"]):
            self.type(c, 1.5)
        self.pause(3)
        self.stop_record()

    def close(self):
        for p in reversed(self.procs):
            try:
                p.send_signal(signal.SIGTERM)
            except Exception:
                pass


def title_card(lines: list[str], out: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1920, 1080), "#fdfdfb")
    d = ImageDraw.Draw(im)
    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    fr = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    sizes = [74, 50, 40]
    y = 380
    for i, t in enumerate(lines[:3]):
        f = ImageFont.truetype(fp if i == 0 else fr, sizes[i])
        w = d.textlength(t, font=f)
        d.text(((1920 - w) / 2, y), t, font=f, fill="#1b1b1b" if i < 2 else "#1d4ed8")
        y += sizes[i] + 40
    d.rectangle([860, 340, 1060, 344], fill="#1d4ed8")
    im.save(out)


def finish_video(cfg: dict, out: Path, card_seconds: float = 4.0) -> Path:
    tm = cfg.get("terminal", {})
    card = out / "title_card.png"
    title_card(tm.get("title_card", [cfg["course"]["title"], "Practical Outputs", cfg["student"]["name"]]), card)
    final = out / "outputs.mp4"
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30"]
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-t", str(card_seconds), "-i", str(card),
                    *enc, str(tmp / "card.mp4")], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(out / "raw.mp4"), *enc, str(tmp / "body.mp4")], check=True)
    (tmp / "l.txt").write_text(f"file '{tmp / 'card.mp4'}'\nfile '{tmp / 'body.mp4'}'\n")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"),
                    "-c", "copy", str(final)], check=True)
    return final


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--out", default="capture")
    ap.add_argument("--display", default=":78")
    ap.add_argument("--speed", type=float, default=1.0, help="2.0 runs the script twice as fast (for tests)")
    ap.add_argument("--home", default=None, help="home folder of the terminal (default: a temp folder)")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(a.config).read_text())
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    home = Path(a.home) if a.home else Path(tempfile.mkdtemp(prefix="msf-term-"))
    t0 = time.time()
    s = Session(cfg, out, a.display, a.speed, home)
    try:
        s.run()
    finally:
        s.close()
    t1 = time.time()
    final = finish_video(cfg, out)
    sys.path.insert(0, str(Path(__file__).parent))
    import crop
    (out / "screenshots-crop").mkdir(exist_ok=True)
    for f in sorted((out / "screenshots").glob("*.png")):
        crop.crop(f, out / "screenshots-crop" / f.name)
    print(f"session {t1 - t0:.0f}s, encode {time.time() - t1:.0f}s")
    print("video", final)
    print("screenshots", out / "screenshots", "and", out / "screenshots-crop")
    print("Next: python terminal-proof/scrub.py check", final, "<hostname>   (look for text you want private)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
