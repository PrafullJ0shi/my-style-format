#!/usr/bin/env python3
"""My Style Format, handwriting module.

Turns text, aims or code into ruled-page PNGs written in a personal handwriting style, using
Ductus (any checkout that provides the `ductus` package) for the words.

Why a composer and not the plain Ductus page writer: the page writer garbles code. It drops
braces, turns # into letters and mangles strings. So this module splits every line into tokens.

  * plain words (two or more letters, not all capitals) come from the Ductus RNN writer
  * digits, symbols, single letters, capitals-only tokens and format specifiers (%d, \\n)
    come from Ductus print glyphs, drawn with the writer's own shapes where they read well
    and with built-in fallback shapes elsewhere

Everything is laid out on a ruled notebook page. Words are cached by (word, seed), so a second
run is fast and a bad word can be re-rolled on its own.

The style folder is private. Give its path with --style or the MSF_STYLE environment variable.
Nothing in this repo ever contains one.

Commands
  jobs        render every job listed in a YAML file
  text        one aim or sentence
  code        one source file
  signature   a signature image with a transparent background
  candidates  try several seeds for some words and write a contact sheet to choose from
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DEFAULT_SEEDS = [7, 21, 34, 55]
DEFAULT_INK = (22, 46, 128)           # blue ballpoint, RGB
ENV_STYLE = "MSF_STYLE"
ENV_DUCTUS = "DUCTUS_SRC"
ENV_CACHE = "MSF_CACHE"
ENV_WORKERS = "MSF_WORKERS"
CHUNK = 24                      # words per write_lines call. Fixed, so results do not depend on worker count
VERSION = "1"                   # bump when the layout code changes, to invalidate composed pages


def style_fingerprint(style: Path) -> str:
    """Short id of a style from its contents, so a cache is never shared between two styles."""
    h = hashlib.sha256()
    for p in sorted(style.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(style)).encode())
            h.update(str(p.stat().st_size).encode())
            if p.suffix == ".json" and p.stat().st_size < 5_000_000:
                h.update(p.read_bytes())
    return h.hexdigest()[:12]


def default_cache(style: Path) -> Path:
    """One persistent word cache per style, shared by every assignment on this machine."""
    root = Path(os.environ.get(ENV_CACHE) or Path.home() / ".cache" / "my-style-format")
    return root / style_fingerprint(style) / "words"


def auto_workers() -> int:
    env = os.environ.get(ENV_WORKERS)
    if env:
        return max(1, int(env))
    return max(1, min(4, (os.cpu_count() or 2) // 2))

# ---------------------------------------------------------------- lazy heavy imports


class Lib:
    """Holds the modules that need numpy, OpenCV and Ductus, loaded on first use."""
    np = cv2 = PG = Writer = Options = write_lines = baseline_and_xheight = stroke_width = None
    table = None
    loaded = False


def load_libs(style: Path, ductus_src: str | None, keep: str) -> None:
    if Lib.loaded:
        return
    import numpy as np
    import cv2
    src = ductus_src or os.environ.get(ENV_DUCTUS)
    if src:
        os.environ[ENV_DUCTUS] = str(Path(src).expanduser())      # workers inherit it
        sys.path.insert(0, str(Path(src).expanduser()))
    try:
        from ductus.page import Writer, Options, write_lines
        from ductus import printglyphs as PG
        from ductus.segment import baseline_and_xheight, stroke_width
    except ImportError as e:
        raise SystemExit(
            f"Cannot import Ductus ({e}). Install it, or point {ENV_DUCTUS} (or --ductus-src) at the folder "
            "that contains the 'ductus' package, and run this with the Python that has its dependencies.")
    Lib.np, Lib.cv2, Lib.PG = np, cv2, PG
    Lib.Writer, Lib.Options, Lib.write_lines = Writer, Options, write_lines
    Lib.baseline_and_xheight, Lib.stroke_width = baseline_and_xheight, stroke_width
    add_fallback_glyphs(PG)
    personal = PG.load_personal(str(style)) or {}
    if keep.strip().lower() != "all":
        personal = {k: v for k, v in personal.items() if k in set(keep)}
    Lib.table = personal
    Lib.loaded = True


def add_fallback_glyphs(PG) -> None:
    """Shapes the base Ductus table lacks, plus plain letters used when a single letter is drawn."""
    PG.T.update({
        "{": [("s", [(0.42, -1.52), (0.24, -1.42), (0.22, -1.0), (0.18, -0.72), (0.02, -0.62), (0.18, -0.52),
                     (0.22, -0.22), (0.24, 0.18), (0.42, 0.28)])],
        "}": [("s", [(0.02, -1.52), (0.20, -1.42), (0.22, -1.0), (0.26, -0.72), (0.42, -0.62), (0.26, -0.52),
                     (0.22, -0.22), (0.20, 0.18), (0.02, 0.28)])],
        "<": [("c", [(0.58, -1.02), (0.04, -0.60), (0.58, -0.18)])],
        ">": [("c", [(0.04, -1.02), (0.58, -0.60), (0.04, -0.18)])],
        "_": [("c", [(0.0, 0.10), (0.72, 0.11)])],
        "\\": [("c", [(0.02, -1.48), (0.56, 0.10)])],
        "[": [("c", [(0.30, -1.50), (0.06, -1.50), (0.06, 0.26), (0.30, 0.26)])],
        "]": [("c", [(0.02, -1.50), (0.26, -1.50), (0.26, 0.26), (0.02, 0.26)])],
        "\u00b7": [("d", [(0.10, -0.03)])],            # dot that does not pull back under a %
        ";": [("d", [(0.08, -0.72)]), ("c", [(0.10, -0.06), (0.0, 0.34)])],
        "t": [("c", [(0.22, -1.38), (0.22, -0.14), (0.30, 0.0), (0.48, -0.06)]), ("c", [(0.0, -0.95), (0.50, -0.95)])],
        "a": [("s", PG._oval(0.30, -0.5, 0.28, 0.5, start=0.08, turn=1.0)), ("c", [(0.60, -1.0), (0.60, 0.0)])],
        "d": [("s", PG._oval(0.30, -0.5, 0.28, 0.5, start=0.08, turn=1.0)), ("c", [(0.60, -1.5), (0.60, 0.0)])],
        "b": [("c", [(0.04, -1.5), (0.04, 0.0)]), ("s", PG._oval(0.32, -0.5, 0.28, 0.5, start=0.55, turn=1.0))],
        "f": [("s", [(0.62, -1.36), (0.46, -1.50), (0.28, -1.40), (0.22, -1.0), (0.22, 0.0)]),
              ("c", [(0.0, -0.92), (0.50, -0.92)])],
        "l": [("s", [(0.08, -1.5), (0.07, -0.5), (0.10, -0.08), (0.20, 0.0)])],
        "p": [("c", [(0.04, -1.0), (0.04, 0.5)]), ("s", PG._oval(0.32, -0.5, 0.28, 0.5, start=0.55, turn=1.0))],
        "j": [("s", [(0.30, -1.0), (0.30, 0.3), (0.20, 0.5), (0.02, 0.42)]), ("d", [(0.30, -1.32)])],
        "s": [("s", [(0.50, -0.86), (0.34, -1.0), (0.10, -0.92), (0.08, -0.68), (0.30, -0.52), (0.50, -0.34),
                     (0.48, -0.08), (0.26, 0.0), (0.02, -0.10)])],
    })


# ---------------------------------------------------------------- tokens

TOK = re.compile(r"%[.0-9]*l*[dfu]|\\n|[A-Za-z]+|[0-9]+|\S")


class Tokenizer:
    def __init__(self, force_glyph: set[str]):
        self.force = force_glyph

    def is_rnn(self, t: str) -> bool:
        return t not in self.force and len(t) >= 2 and t.isalpha() and not t.isupper()

    def tokenize(self, line: str):
        """Return (indent in spaces, [(text, space_before)]). Adjacent glyph tokens are merged."""
        ind = len(line) - len(line.lstrip(" "))
        out, pos = [], ind
        for m in TOK.finditer(line):
            t = m.group()
            sp = m.start() > pos
            pos = m.end()
            if out and not sp and not self.is_rnn(t) and not self.is_rnn(out[-1][0]):
                out[-1] = (out[-1][0] + t, out[-1][1])
            else:
                out.append((t, sp))
        return ind, out


# ---------------------------------------------------------------- word cache and rendering


def safe(word: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "_", word)


def render_tasks(style: Path, cache: Path, tasks: list, writer=None) -> None:
    """Render [[seed, [words]], ...] and save each crop into the cache. Runs in a worker or in-process."""
    cache.mkdir(parents=True, exist_ok=True)
    if writer is None or getattr(writer, "writer", None) is None:
        w = Lib.Writer(verify=True)
        if writer is not None:
            writer.writer = w
    else:
        w = writer.writer
    for seed, chunk in tasks:
        print(f"  rendering {len(chunk)} word(s) with seed {seed}", flush=True)
        o = Lib.Options(style=str(style), look="profile", seed=int(seed), log=lambda *a: None)
        imgs, _ = Lib.write_lines(w, chunk, o)
        for word, im in zip(chunk, imgs):
            Lib.cv2.imwrite(str(cache / f"{safe(word)}__{seed}.png"), im)


class Words:
    """Cache of rendered word crops keyed by (word, seed)."""

    def __init__(self, cache: Path, style: Path, splits: dict[str, list[str]], picks: dict[str, list[int]]):
        self.dir = cache
        self.dir.mkdir(parents=True, exist_ok=True)
        self.style, self.splits, self.picks = style, splits, picks
        self.writer = None
        self.used: set[Path] = set()

    def path(self, word: str, seed: int) -> Path:
        return self.dir / f"{safe(word)}__{seed}.png"

    def seeds_for(self, word: str) -> list[int]:
        return [int(s) for s in self.picks.get(word, DEFAULT_SEEDS)]

    def need(self, wanted: set[tuple[str, int]], redo: set[tuple[str, int]], workers: int = 1) -> dict:
        """Render missing crops (split words as parts). Returns counts for the timing report."""
        parts: set[tuple[str, int]] = set()
        for w, s in wanted:
            for p in self.splits.get(w, [w]):
                parts.add((p, s))
        todo = [(w, s) for w, s in sorted(parts) if not self.path(w, s).exists() or (w, s) in redo]
        stats = {"wanted": len(parts), "rendered": len(todo), "cached": len(parts) - len(todo), "workers": 0}
        if not todo:
            return stats
        by_seed: dict[int, list[str]] = {}
        for w, s in todo:
            by_seed.setdefault(s, []).append(w)
        tasks = []
        for seed in sorted(by_seed):
            words = sorted(by_seed[seed])
            for c in range(0, len(words), CHUNK):
                tasks.append([seed, words[c:c + CHUNK]])
        workers = max(1, min(workers, len(tasks)))
        stats["workers"] = workers
        if workers == 1:
            render_tasks(self.style, self.dir, tasks, writer=self)
            return stats
        threads = str(max(1, (os.cpu_count() or 2) // workers))
        env = dict(os.environ, OMP_NUM_THREADS=threads, MKL_NUM_THREADS=threads, OPENBLAS_NUM_THREADS=threads)
        procs, files = [], []
        for i in range(workers):
            mine = tasks[i::workers]
            f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
            json.dump(mine, f)
            f.close()
            files.append(f.name)
            cmd = [sys.executable, str(Path(__file__).resolve()), "_render", "--style", str(self.style),
                   "--cache", str(self.dir), "--tasks", f.name, "--keep-glyphs", "all"]
            if os.environ.get(ENV_DUCTUS):
                cmd += ["--ductus-src", os.environ[ENV_DUCTUS]]
            procs.append(subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True))
        failed = False
        for p in procs:
            _, err = p.communicate()
            if p.returncode != 0:
                failed = True
                print(err[-2000:], file=sys.stderr)
        for f in files:
            os.unlink(f)
        if failed:
            raise SystemExit("A handwriting worker failed (see the message above).")
        return stats

    def get(self, word: str, seed: int):
        """Alpha array of the word (0..1, ink = 1). Split words are joined from their parts."""
        parts = self.splits.get(word)
        if not parts:
            p = self.path(word, seed)
            self.used.add(p)
            return alpha_of(Lib.cv2.imread(str(p), 0))
        ims = []
        for part in parts:
            p = self.path(part, seed)
            self.used.add(p)
            a = alpha_of(Lib.cv2.imread(str(p), 0))
            ims.append((a, base_of(a)))
        up = max(b for _, b in ims)
        down = max(a.shape[0] - b for a, b in ims)
        W = int(sum(a.shape[1] for a, _ in ims) - 4 * (len(ims) - 1)) + 2
        canvas = Lib.np.zeros((int(up + down) + 2, W), Lib.np.float32)
        x = 0
        for a, b in ims:
            y = int(up - b)
            sub = canvas[y:y + a.shape[0], x:x + a.shape[1]]
            canvas[y:y + a.shape[0], x:x + a.shape[1]] = Lib.np.maximum(sub, a)
            x += a.shape[1] - 4
        return canvas


def alpha_of(gray):
    np = Lib.np
    a = (255 - gray.astype(np.float32)) / 255.0
    a = np.clip((a - 0.06) / 0.94, 0, 1)
    ys, xs = np.where(a > 0.1)
    return a[:, xs.min():xs.max() + 1]


def base_of(a) -> float:
    """Baseline row of a word: the most common column bottom in the lower half of the ink."""
    np = Lib.np
    m = a > 0.3
    cols = np.where(m.any(0))[0]
    bottoms = np.array([np.where(m[:, c])[0].max() for c in cols])
    rows = np.where(m.any(1))[0]
    bottoms = bottoms[bottoms >= rows.min() + 0.45 * (rows.max() - rows.min())]
    bw = max(3, int(a.shape[0] * 0.04))
    h, e = np.histogram(bottoms, bins=np.arange(0, a.shape[0] + bw, bw))
    sm = np.convolve(h, [1, 2, 3, 2, 1], "same")
    i = int(np.argmax(sm))
    sel = bottoms[(bottoms >= e[max(0, i - 1)]) & (bottoms < e[min(len(e) - 1, i + 2)])]
    return float(np.median(sel) + 1)


NARROW, WIDE = set("iljtfr"), set("mwMW")


def wlen(t: str) -> float:
    return sum(0.55 if c in NARROW else 1.45 if c in WIDE else 1.15 if c.isupper() else 1.0 for c in t)


def xh_mode(a) -> float:
    np = Lib.np
    m = a > 0.3
    cols = np.where(m.any(0))[0]
    ext = np.array([np.ptp(np.where(m[:, c])[0]) for c in cols])
    ext = ext[ext > 0.18 * ext.max()]
    h, e = np.histogram(ext, bins=np.arange(0, ext.max() + 6, 4))
    sm = np.convolve(h, [1, 2, 1], "same")
    i = sm.argmax()
    return (e[i] + e[i + 1]) / 2


def norm_word(a, t: str, char_px: float, rng):
    """Even out word sizes. The writer returns each word at a different scale."""
    np, cv2 = Lib.np, Lib.cv2
    f2 = char_px / (a.shape[1] / wlen(t))
    f3 = 46.0 / max(10.0, xh_mode(a))
    f = float(np.median([1.0, f2, f3]))
    f = float(np.clip(f, 0.72, 1.45)) * rng.uniform(0.97, 1.03)
    return cv2.resize(a, (max(1, int(a.shape[1] * f)), max(1, int(a.shape[0] * f))), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- jobs


class Job:
    def __init__(self, name: str, kind: str, lines: list[str]):
        self.name, self.kind, self.lines = name, kind, lines


def load_job_lines(spec: dict, base: Path) -> list[str]:
    if "text" in spec:
        return str(spec["text"]).strip("\n").splitlines()
    src = (base / spec["file"]).read_text().splitlines()
    start = spec.get("from")
    if start:
        idx = next((i for i, l in enumerate(src) if l.startswith(start)), None)
        if idx is None:
            raise SystemExit(f"'from' marker {start!r} not found in {spec['file']}")
        src = src[idx:]
    return src


def plan(jobs: list[Job], tk: Tokenizer, words: Words, sig_seeds: list[int]):
    """Decide which (word, seed) each RNN token uses. Returns the assignment and the set to render."""
    assign: dict[tuple[str, int, int, str], int] = {}
    count: dict[str, int] = {}
    wanted: set[tuple[str, int]] = set()
    for j in jobs:
        if j.kind == "sig":
            for s in sig_seeds:
                wanted.add((j.lines[0], s))
            continue
        for li, line in enumerate(j.lines):
            _, toks = tk.tokenize(line)
            for ti, (t, _) in enumerate(toks):
                if tk.is_rnn(t):
                    seeds = words.seeds_for(t)
                    k = count.get(t, 0)
                    count[t] = k + 1
                    seed = seeds[k % len(seeds)]
                    assign[(j.name, li, ti, t)] = seed
                    wanted.add((t, seed))
    return assign, wanted


def measure(words: Words):
    np = Lib.np
    xs, sws, cpw = [], [], []
    for p in sorted(words.used):
        a = alpha_of(Lib.cv2.imread(str(p), 0))
        _, xh = Lib.baseline_and_xheight(a)
        xs.append(xh)
        sws.append(Lib.stroke_width(a))
    return float(np.median(xs)), float(np.median(sws))


def compose_page(job: Job, tk: Tokenizer, words: Words, assign, XH, SW, char_px, out: Path, rng,
                 target_xh=27.0, wrap_px=1780, ink=DEFAULT_INK, rules=True):
    np, cv2, PG = Lib.np, Lib.cv2, Lib.PG
    s = target_xh / XH
    placed = []
    line_no = 0
    for li, line in enumerate(job.lines):
        ind, toks = tk.tokenize(line)
        x = ind * 0.55 * XH
        if not toks:
            line_no += 1
            continue
        for ti, (t, sp) in enumerate(toks):
            if tk.is_rnn(t):
                a = norm_word(words.get(t, assign[(job.name, li, ti, t)]), t, char_px, rng)
                b = base_of(a)
            else:
                a, b, _ = PG.render(t.replace("%.", "%\u00b7"), rng, xh=XH, pen_px=SW, mess=0.25, table=Lib.table)
                ys, xs_ = np.where(a > 0.05)
                a = a[:, xs_.min():xs_.max() + 1]
            if ti > 0:
                x += (1.05 if sp else 0.14) * XH
            if job.kind == "aim" and x + a.shape[1] > wrap_px / s and ti > 0 and sp:
                line_no += 1
                x = 0
            placed.append((a, x, line_no, b + rng.normal(0, 0.03 * XH)))
            x += a.shape[1]
        line_no += 1
    nlines = max(1, line_no)
    pitch = 3.1 * target_xh
    left, top = 150, int(2.5 * target_xh)
    W = int(left + wrap_px + 60) if job.kind == "aim" else int(left + max(px + a.shape[1] for a, px, _, _ in placed) * s + 70)
    H = int(top + nlines * pitch + 0.9 * target_xh)
    paper = np.full((H, W, 3), (244, 249, 251), np.float32)           # off-white, BGR
    paper += np.random.default_rng(1).normal(0, 1.6, (H, W, 1))
    if rules:
        for k in range(-1, nlines + 2):
            y = int(top + k * pitch)
            if 0 <= y < H:
                cv2.line(paper, (0, y), (W, y), (222, 196, 168), 2, cv2.LINE_AA)
        cv2.line(paper, (left - 40, 0), (left - 40, H), (150, 150, 226), 2, cv2.LINE_AA)
    alpha = np.zeros((H, W), np.float32)
    for a, px, ln, b in placed:
        aw, ah = max(1, int(round(a.shape[1] * s))), max(1, int(round(a.shape[0] * s)))
        r = cv2.resize(a, (aw, ah), interpolation=cv2.INTER_AREA)
        x0 = int(left + px * s)
        y0 = int(top + ln * pitch - b * s - 0.10 * target_xh)
        y1, x1 = y0 + ah, x0 + aw
        ys0, xs0 = max(0, -y0), max(0, -x0)
        y0c, x0c, y1c, x1c = max(0, y0), max(0, x0), min(H, y1), min(W, x1)
        sub = r[ys0:ys0 + y1c - y0c, xs0:xs0 + x1c - x0c]
        alpha[y0c:y1c, x0c:x1c] = np.maximum(alpha[y0c:y1c, x0c:x1c], sub)
    alpha = np.clip(alpha * 1.15, 0, 1)[..., None]
    inkbgr = np.array(ink[::-1], np.float32)
    img = paper * (1 - alpha) + inkbgr * alpha
    cv2.imwrite(str(out / f"{job.name}.png"), np.clip(img, 0, 255).astype(np.uint8))


def make_signature(words: Words, text: str, seeds: list[int], variant: int, XH: float, out: Path):
    np, cv2 = Lib.np, Lib.cv2
    for v, seed in enumerate(seeds):
        a = words.get(text, seed)
        s = 46.0 / XH
        a = cv2.resize(a, (int(a.shape[1] * s), int(a.shape[0] * s)), interpolation=cv2.INTER_AREA)
        pad = 20
        A = np.zeros((a.shape[0] + 2 * pad + 30, a.shape[1] + 2 * pad), np.float32)
        A[pad:pad + a.shape[0], pad:pad + a.shape[1]] = a
        h, w = A.shape
        u = np.linspace(0, 1, 60)
        pts = np.c_[pad + 10 + u * (w - 2 * pad - 10), h - 24 - 10 * u + 6 * np.sin(u * np.pi)].astype(np.int32)
        tmp = np.zeros((h * 4, w * 4), np.uint8)
        cv2.polylines(tmp, [pts * 4], False, 255, 12, cv2.LINE_AA)
        A = np.maximum(A, cv2.resize(tmp, (w, h), interpolation=cv2.INTER_AREA) / 255.0 * 0.9)
        rgba = np.zeros((h, w, 4), np.uint8)
        rgba[..., 0], rgba[..., 1], rgba[..., 2] = 120, 35, 15
        rgba[..., 3] = np.clip(A * 1.2 * 255, 0, 255).astype(np.uint8)
        cv2.imwrite(str(out / f"signature_v{v}.png"), rgba)
        if v == variant:
            cv2.imwrite(str(out / "signature.png"), rgba)


def render_jobs(jobs: list[Job], *, style: Path, out: Path, cache: Path | None = None, ductus_src=None,
                keep="all", force_glyph=(), splits=None, picks=None, redo=None, ink=DEFAULT_INK, rules=True,
                sig_variant=0, workers: int | None = None) -> list[Path]:
    t0 = time.time()
    load_libs(style, ductus_src, keep)
    cache = cache or default_cache(style)
    out.mkdir(parents=True, exist_ok=True)
    tk = Tokenizer(set(force_glyph))
    words = Words(cache, style, splits or {}, picks or {})
    sig_seeds = [100, 101, 102, 103]
    assign, wanted = plan(jobs, tk, words, sig_seeds)
    redo_set = {(w, int(s)) for w, s in (redo or {}).items()}
    stats = words.need(wanted, redo_set, workers if workers else auto_workers())
    t1 = time.time()
    for (j, li, ti, t), seed in assign.items():
        words.get(t, seed)
    XH, SW = measure(words)
    cpw = [words.get(t, seed).shape[1] / wlen(t) for (j, li, ti, t), seed in assign.items() if len(t) >= 4]
    char_px = float(Lib.np.median(cpw)) if cpw else 60.0
    manifest_path = out / ".manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    global_key = [VERSION, style_fingerprint(style), keep, sorted(force_glyph), list(ink), rules, round(XH, 1),
                  round(SW, 2), round(char_px, 1)]
    made, skipped = [], 0
    for job in jobs:
        key = hashlib.sha256(json.dumps([global_key, job.kind, job.lines, sig_variant],
                                        sort_keys=True).encode()).hexdigest()[:16]
        target = out / ("signature.png" if job.kind == "sig" else f"{job.name}.png")
        if manifest.get(job.name) == key and target.exists():
            skipped += 1
            made.append(target)
            continue
        if job.kind == "sig":
            make_signature(words, job.lines[0], sig_seeds, sig_variant, XH, out)
        else:
            rng = Lib.np.random.default_rng(sum(map(ord, job.name)) % 1000 + 3)
            compose_page(job, tk, words, assign, XH, SW, char_px, out, rng, ink=ink, rules=rules)
        manifest[job.name] = key
        made.append(target)
    manifest_path.write_text(json.dumps(manifest, indent=1))
    t2 = time.time()
    print(f"composed {len(made)} file(s) in {out}  [words: {stats['wanted']} needed, {stats['cached']} from cache, "
          f"{stats['rendered']} rendered with {stats['workers']} worker(s) in {t1 - t0:.1f}s; "
          f"pages: {len(made) - skipped} composed, {skipped} unchanged; total {t2 - t0:.1f}s]")
    return made


# ---------------------------------------------------------------- command line


def resolve_style(arg: str | None) -> Path:
    p = arg or os.environ.get(ENV_STYLE)
    if not p:
        raise SystemExit(f"No handwriting style. Pass --style PATH or set {ENV_STYLE}. "
                         "The style folder is private and is never part of this repo.")
    p = Path(p).expanduser()
    if not p.is_dir():
        raise SystemExit(f"Style folder not found: {p}")
    return p


def add_common(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--style", help=f"private style folder (or set {ENV_STYLE})")
    ap.add_argument("--out", default="handwriting-out", help="folder for the PNGs")
    ap.add_argument("--cache", default=None,
                    help=f"word cache folder (default: per-style folder under $%s or ~/.cache/my-style-format)" % ENV_CACHE)
    ap.add_argument("--workers", type=int, default=None,
                    help=f"parallel Ductus workers (default: auto, or ${ENV_WORKERS})")
    ap.add_argument("--ductus-src", help=f"folder that contains the ductus package (or set {ENV_DUCTUS})")
    ap.add_argument("--keep-glyphs", default="all",
                    help="characters drawn in the writer's own shape. 'all' or a string such as 0123")
    ap.add_argument("--force-glyph", default="", help="comma list of words always drawn with glyph shapes")
    ap.add_argument("--splits", help="JSON file: word -> parts, for long words the writer drops letters from")
    ap.add_argument("--picks", help="JSON file: word -> list of seeds to use, from the candidates command")
    ap.add_argument("--redo", help="JSON file: word -> seed to render again")
    ap.add_argument("--ink", default="22,46,128", help="ink colour as R,G,B")
    ap.add_argument("--no-rules", action="store_true", help="plain paper without ruled lines")
    ap.add_argument("--sig-variant", type=int, default=0, help="which signature variant becomes signature.png")


def jload(p):
    return json.loads(Path(p).read_text()) if p else {}


def common_kwargs(a) -> dict:
    return dict(style=resolve_style(a.style), out=Path(a.out), cache=Path(a.cache) if a.cache else None,
                workers=a.workers, ductus_src=a.ductus_src,
                keep=a.keep_glyphs, force_glyph=[w for w in a.force_glyph.split(",") if w],
                splits=jload(a.splits), picks=jload(a.picks), redo=jload(a.redo),
                ink=tuple(int(x) for x in a.ink.split(",")), rules=not a.no_rules, sig_variant=a.sig_variant)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("jobs", help="render every job in a YAML file")
    p.add_argument("jobs_file")
    add_common(p)

    p = sub.add_parser("text", help="render one aim or sentence")
    p.add_argument("text")
    p.add_argument("--name", default="text")
    add_common(p)

    p = sub.add_parser("code", help="render one source file")
    p.add_argument("file")
    p.add_argument("--from", dest="start", help="start at the first line that begins with this text")
    p.add_argument("--name", default="code")
    add_common(p)

    p = sub.add_parser("signature", help="render a signature image")
    p.add_argument("--text", required=True)
    add_common(p)

    p = sub.add_parser("candidates", help="try several seeds for words and write a contact sheet")
    p.add_argument("--words", required=True, help="comma list")
    p.add_argument("--seeds", default="21 34 55 89 144 233")
    add_common(p)

    p = sub.add_parser("_render", help=argparse.SUPPRESS)       # internal: one parallel worker
    p.add_argument("--style", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--tasks", required=True)
    p.add_argument("--ductus-src")
    p.add_argument("--keep-glyphs", default="all")

    a = ap.parse_args(argv)
    if a.cmd == "_render":
        load_libs(Path(a.style), a.ductus_src, "all")
        render_tasks(Path(a.style), Path(a.cache), json.loads(Path(a.tasks).read_text()))
        return 0
    kw = common_kwargs(a) if a.cmd != "candidates" else None

    if a.cmd == "jobs":
        import yaml
        base = Path(a.jobs_file).resolve().parent
        spec = yaml.safe_load(Path(a.jobs_file).read_text())
        jobs = [Job(s["name"], s.get("kind", "aim"), load_job_lines(s, base)) for s in spec["jobs"]]
        render_jobs(jobs, **kw)
    elif a.cmd == "text":
        render_jobs([Job(a.name, "aim", [a.text])], **kw)
    elif a.cmd == "code":
        src = (Path(a.file).read_text()).splitlines()
        if a.start:
            i = next((k for k, l in enumerate(src) if l.startswith(a.start)), None)
            if i is None:
                raise SystemExit(f"marker {a.start!r} not found")
            src = src[i:]
        render_jobs([Job(a.name, "code", src)], **kw)
    elif a.cmd == "signature":
        render_jobs([Job("sig", "sig", [a.text])], **kw)
    elif a.cmd == "candidates":
        style = resolve_style(a.style)
        load_libs(style, a.ductus_src, a.keep_glyphs)
        np, cv2 = Lib.np, Lib.cv2
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        words = [w for w in a.words.split(",") if w]
        seeds = [int(s) for s in a.seeds.split()]
        writer = Lib.Writer(verify=True)
        rows = []
        crops = {}
        for s in seeds:
            o = Lib.Options(style=str(style), look="profile", seed=s, log=lambda *x: None)
            imgs, _ = Lib.write_lines(writer, words, o)
            for w, im in zip(words, imgs):
                crops[(w, s)] = alpha_of(im)
        for w in words:
            row = []
            for s in seeds:
                al = crops[(w, s)]
                al = cv2.resize(al, (int(al.shape[1] * 0.5), int(al.shape[0] * 0.5)))
                tile = np.zeros((90, 330), np.float32)
                h, ww = min(90, al.shape[0]), min(330, al.shape[1])
                tile[:h, :ww] = al[:h, :ww]
                row.append(tile)
            rows.append(np.hstack(row))
        sheet = 255 - (np.vstack(rows) * 255).astype(np.uint8)
        for i, s in enumerate(seeds):
            cv2.putText(sheet, str(s), (i * 330 + 270, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 0, 1)
        cv2.imwrite(str(out / "candidates.png"), sheet)
        print(f"wrote {out / 'candidates.png'}  rows: {', '.join(words)}  columns (seeds): {seeds}")
        print("Choose seeds and save them as picks.json, for example {\"program\": [377, 987]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
