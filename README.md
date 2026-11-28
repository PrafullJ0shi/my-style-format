# My Style Format

A reusable pipeline for turning a programming assignment into a practical file that a reader can check.
One YAML file describes the assignment. The pipeline captures the real terminal output, writes the aims and
code in your own handwriting, hashes every source file, and assembles a DOCX and a PDF in which every page can
be traced back to a public commit and a public video.

![Pipeline: config.yaml, terminal-proof, handwriting, integrity, page modules, assemble, PDF, publish](docs/pipeline.svg)

It started as the practical file for one course (Problem Solving Skills - I, BCA-S114). That file is the
worked example in [`examples/pss-bca-s114`](examples/pss-bca-s114), and the whole example rebuilds with one
command.

```
make all          # first run about 10 s (creates .venv), then about 3 s: DOCX + PDF in examples/pss-bca-s114/build/
```

## What it gives you

A practical file in which each claim of authorship is something a reader can test, not something they have to trust:

| A reader asks | Where the file answers |
| --- | --- |
| Did this person write the code? | The repo is public and every commit is under one name. Page IDs and hashes tie each page to a commit. |
| Was it really run? | Every program prints the author, the course and a build stamp (date, time, commit) compiled in with `gcc -D`. The screenshots show the real prompt and date. A public video shows the whole run. |
| Is it really their handwriting? | The aims and the code of chosen programs are drawn in the writer's own style, page by page. |
| Was it changed after the commit? | The verification table lists the SHA-256 of every source file. Each page ID contains the first 8 digits of its file's hash. |
| How was it made? | A "How I did it" page after the proof page shows the workflow, step by step. |

## Modules

Each module is a folder with its own script, and each has one job. They share the config and the DOCX helpers in `common/`.

| Module | What it does | What it adds to the proof |
| --- | --- | --- |
| [`handwriting/`](handwriting) | Wraps the Ductus handwriting engine. Tokenises text and code, draws words with the writer's model and symbols with glyph templates, composes ruled pages. Keeps a **persistent word cache** and renders **in parallel**. The private style is loaded from `--style` or `$MSF_STYLE` and is never part of this repo. | Aims and code in the writer's own hand. |
| [`terminal-proof/`](terminal-proof) | `identity.h` (the header every program prints), a `Makefile` pattern with `-D BUILD_STAMP`, a branded prompt, and `session.py`: **one** scripted terminal session that records the 1080p video and takes every screenshot. `crop.py` trims the screenshots, `scrub.py` checks a recording for text you want private. | Real output with a real date, and a video of the same run. |
| [`integrity/`](integrity) | SHA-256 of every source file, page IDs `PREFIX-COURSE-Pnn-COMMIT-HASH8`, and the verification table. | Tamper evidence for every page. |
| [`watermark/`](watermark) | PDF metadata (author, title, subject, keywords), always. A light diagonal watermark with name and repo, **off by default** (`watermark: true` to switch it on). | Author metadata inside the PDF. |
| [`proof-page/`](proof-page) | The "Proof of Work" page: repo and video links with QR codes, commit hash, date and message, "how you can tell this work is mine", "how to check it", and the declaration. | The page a checker starts from. |
| [`cover/`](cover) | A configurable college cover from the `cover:` block. The example uses placeholders. The student signature is **off by default** and the cover shows a blank line to sign by hand. | None. It is the school's format. |
| [`architecture/`](architecture) | The "How I did it" page: an eight-step workflow diagram and a few plain lines per step, generated from the config. **On by default.** | Shows the reader the method. |
| [`youtube/`](youtube) | Title, description and upload checklist for the proof video. It does not upload anything. | Public, dated video. |
| [`assemble/`](assemble) | `build.py`: reads the config and runs every stage to a DOCX and a PDF. | One command, same result every time. |

Defaults that matter: **watermark off**, **student signature off**, **architecture page on**. The first two
are opt-in because a plain, quiet document is usually what a college expects. Switch them on in the config.

## Example output

The proof page and the "How I did it" page of the example:

![Proof of Work page and How I did it page](docs/example-proof-and-workflow.png)

Cover, index, a practical page with the aim in handwriting, and its output page:

![Cover, index, practical page, output page](docs/example-pages.png)

## Quick start

```
git clone <this repo> && cd my-style-format
make all                       # creates .venv, builds the worked example
open examples/pss-bca-s114/build/*.pdf
```

You need Python 3.10+, LibreOffice (`soffice`), poppler-utils (`pdftotext`, `pdfinfo`) and either
`librsvg2-bin` (`rsvg-convert`) or the `cairosvg` package for the diagram.
To record a session you also need Xvfb, xfwm4, xfce4-terminal, xdotool, ffmpeg, git, gcc and make.

## Walkthrough: a new assignment, from config to final PDF

1. **Copy the example.** `cp -r examples/pss-bca-s114 mine/ && cd mine`. Delete `build/`.
2. **Write the config** (`config.yaml`). Set `student`, `course`, `document`, the `cover` block, and one entry
   per program with `num`, `unit`, `title`, `source`, `scenario`, `aim`, `algorithm`, `result`, `runs` (the inputs
   the session will type, one list per run) and `handwritten: true` for the programs whose code you want in your hand.
3. **Write the programs** in `src/`. Copy `terminal-proof/identity.h` and `terminal-proof/Makefile.template`
   next to them. Each program calls `msf_header(n)` first. Set `NAME`, `COURSE` and `PROGRAMS` in the Makefile.
4. **Commit and push.** Make a public repo, commit as yourself, push. Put the short commit hash and date in
   `repo:` in the config. This commit is the one the build stamps and the page IDs point to.
5. **Capture.** `python terminal-proof/session.py config.yaml --out capture`. About three minutes later you have
   `capture/outputs.mp4`, `capture/screenshots/` and `capture/screenshots-crop/`. Copy the crops to `paths.screenshots`
   and the full screenshots to the repo's `screenshots/` folder. Run `scrub.py check` on the video.
6. **Upload the video** with the title and description from `python youtube/youtube.py config.yaml`.
   Public, not made for kids. Put the link in `video.url` and `video.caption`.
7. **Handwriting.** `MSF_STYLE=/path/to/your/style make rerender` (or `python assemble/build.py config.yaml --rerender`).
   The first run draws every word. The next runs reuse the cache. Look at the pages. If a word is badly formed,
   list it in `handwriting.picks` or `handwriting.splits` and run again. Only that word is drawn again.
8. **Build.** `python assemble/build.py config.yaml`. You get the DOCX and the PDF in `build/`.
9. **Check and publish.** `make privacy` must pass before you push. Print or submit the PDF.

### What the config holds

| Key | Meaning |
| --- | --- |
| `student`, `course`, `document` | Name, course title and code, output file names. |
| `cover` | School, university, session, optional logo, the two "Submitted" boxes. Placeholders in the example. |
| `repo`, `video` | Public repo URL, source commit, date, message, the video URL and a caption. |
| `integrity` | Page ID prefix, short course code, extra files to hash (for example the header). |
| `handwriting` | Which pages are in your hand, glyph rules, word splits, optional picks. |
| `terminal` | Prompt user and host, time zone, intro and outro commands, title card, `show_uname`. |
| `architecture` | `enabled: true` (default) and the page title. |
| `watermark` | `false` (default) or `true`, or `{text, opacity, angle, size}`. |
| `student.signature` | `false` (default). `true` draws your signature in the handwriting style. |

## Speed

Measured on an 8-core machine, 14 handwriting pages (10 aims and 4 code pages, 204 distinct words) and the 29-page PDF of the example.
Handwriting rows are wall-clock times of `assemble/build.py --rerender`.

| Stage | Before | After |
| --- | --- | --- |
| Handwriting, cold cache | 208 s (one process, nothing cached) | **31 s** with 4 parallel workers (6.7 times faster) |
| Handwriting, warm cache, pages composed again | not possible, every word was drawn again | **4 s** (all 204 words from the cache) |
| Handwriting, nothing changed | not possible | **3 s** (the composed pages are skipped, 0.8 s of work) |
| A different assignment, 85 words | every word drawn | 53 words (62 per cent) reused from the cache, 50 s for the 32 new ones |
| DOCX to PDF, whole build with shipped handwriting | 8.4 s (three layout passes) | **3.2 s** (one pass). Mean of three runs: 3.2 s against 8.4 s |
| Whole example, handwriting cold | about 216 s | about 34 s |
| Whole example, handwriting warm | about 216 s | about 7 s |
| Capture | | one session of about 3 minutes (165 s typing and running, 12 s encoding) |

What changed:

* **Word cache.** Each rendered word is stored on disk under a fingerprint of the style, so a word drawn for one
  assignment is reused in the next. A manifest skips pages whose text and settings did not change.
* **Parallel renders.** Words are split into fixed chunks and drawn by several workers. The chunks do not depend on the
  worker count, so the images are identical for 1, 4 or 8 workers (checked by hash).
* **One layout pass.** The index uses `PAGEREF` fields, so LibreOffice fills the page numbers itself. The old build
  converted three times to settle them. The build still checks the index against the real pages and only
  repeats the pass if they disagree. `--legacy-passes` brings the old behaviour back for timing.
* **One capture session.** Screenshots and the video come from the same scripted terminal run, so they cannot
  disagree, and you record once. `--speed 2` runs the script twice as fast for a test.
* **One command.** `make all`.

Rendering a small batch of new words does not parallelise as well as the cold run. Each worker loads the model first.
Run `./scripts/bench.sh` to measure on your own machine.

## Privacy

The handwriting style is a private model of your hand. It is loaded from `--style` or `$MSF_STYLE`, kept out of the repo by
`.gitignore`, and `make privacy` fails if one is tracked. The same check fails on a university name, long ID-like numbers
and hints of the machine the files were built on. The shipped example has placeholders for the enrollment and roll numbers.
Put the real ones in your own copy of the config, and keep that copy out of any public repo.

## What this does and does not prove

It makes copying visible and checking cheap: a different file has a different hash, a different page ID and a different
build stamp, and the video and commits are public and dated. It does not prove who sat at the keyboard. Treat it as strong
evidence, not as a signature.

## Layout of the repo

```
architecture/   assemble/   cover/   handwriting/   integrity/   proof-page/
terminal-proof/ watermark/  youtube/ common/        docs/        scripts/
examples/pss-bca-s114/   config.yaml, src/, screenshots/, handwriting/ (pre-rendered)
```

Design rules for the diagrams and the page are in [`DESIGN.md`](DESIGN.md). Licence: MIT.
