# Design

This file is written first. Every other file in the repo follows it.

## Intent

My Style Format turns a plain assignment (programs, an aim for each, a few sample runs) into one
practical file that a teacher can check in minutes: handwriting in my own hand, real terminal output,
a public repo, a public video, and a table of hashes that ties every page to a commit.

The repo is a toolkit, not a template. Each part does one job, works on its own, and chains with the others.

## Principles

1. **One job per module.** A module has its own folder, its own README and its own command line. It never imports another module.
2. **Config in, files out.** Everything is driven by one YAML file. No hidden state, no global settings.
3. **Private data stays local.** The handwriting style is loaded from a path on the user's machine (`MSF_STYLE` or `--style`). Nothing from a style folder, and no personal photos, are ever committed. A pre-rendered fallback keeps the examples buildable without it.
4. **Verifiable, not decorative.** Every claim in the output (a hash, a page ID, a build stamp, a commit) can be recomputed by the reader with a standard tool.
5. **Plain words.** Output text for a student file uses short sentences and no dashes used as punctuation.
6. **Fail loudly.** A missing input stops the build with a clear message. It never writes a half-correct file.

## Writing and docs

- Professional and research-grade. Short paragraphs, concrete commands, no marketing language.
- No emoji anywhere.
- One banner at the top of the README.
- Three to five badges, each one meaningful (license, language, output formats).
- Tables for reference material (modules, options). Prose for reasoning.

## Visual tokens

One accent colour. Everything else is neutral. No shadows. Radius 6 px or less.

| Role | Light | Dark | Use |
|---|---|---|---|
| `paper` | `#fafaf8` | `#16181d` | Background |
| `paper-2` | `#f0f0ec` | `#1f2229` | Secondary fill |
| `ink` | `#1f2328` | `#e8eaed` | Text and strokes |
| `muted` | `#57606a` | `#a0a8b3` | Secondary text, default connectors |
| `rule` | `#d0d4d9` | `#363b45` | Hairlines |
| `accent` | `#1d4ed8` | `#7aa2ff` | One or two focal items per figure |
| `accent-tint` | `rgba(29,78,216,0.08)` | `rgba(122,162,255,0.12)` | Fill behind an accent item |

The accent is a pen blue, because the handwriting is blue ink.

Type: Geist (or the system sans) for names, Geist Mono (or the system mono) for commands, paths and hashes.
The SVGs here use system fonts so they render the same everywhere.

## Figures

- Editorial SVG, light and dark from one file (`prefers-color-scheme`).
- At most 9 nodes and 12 connectors per figure.
- Right-angle connectors only. Labels sit on an opaque mask, away from their line.
- Accent on one or two elements. No shadows. No gradients.
- Every figure has a title and a one-sentence description for screen readers.

## Code

- Python 3.10+, standard library first. Third-party packages are listed in `requirements.txt`.
- Each module is one file you can read top to bottom, with a `main()` and `--help`.
- Shell scripts are POSIX-friendly bash, `set -euo pipefail`, and print what they do.
- No network calls in any module. Uploading the video is a manual step (see `youtube/`).

## Module contract

| Rule | Detail |
|---|---|
| Standalone | `python <module>/<file>.py --help` works with only its own inputs. |
| Chainable | The same functions are importable by `assemble/build.py`. |
| Deterministic | Same config and same inputs give the same hashes and page IDs. |
| Documented | Each module folder has a README with inputs, outputs and one example. |

## Naming

- Page ID: `PREFIX-COURSE-Pxx-commit-hash8`, for example `AB-C101-P03-1a2b3c4-9f8e7d6c`.
- Build stamp: `DD-MM-YYYY HH:MM:SS TZ commit <short hash>`, added with `-DBUILD_STAMP`.
- Program header: `== NAME | COURSE | Pxx ==`.

## Privacy rules for this repo

- No institution name, city, enrollment number or roll number. Config examples use placeholders.
- No handwriting style files, no sample photos, no personal documents.
- Commits are authored and committed by the owner only.
