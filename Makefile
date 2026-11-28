# My Style Format. `make all` builds the worked example end to end: PDF and DOCX.
PY      ?= .venv/bin/python
CONFIG  ?= examples/pss-bca-s114/config.yaml
OUT     ?= build

.PHONY: all venv build capture rerender diagram privacy bench clean

all: venv diagram build

venv: .venv/.ok
.venv/.ok: requirements.txt
	python3 -m venv .venv
	.venv/bin/pip install -q -r requirements.txt
	touch .venv/.ok

build: venv
	$(PY) assemble/build.py $(CONFIG) --timings

diagram: venv
	$(PY) docs/make_pipeline.py

# Needs a private handwriting style: make rerender MSF_STYLE=/path/to/style DUCTUS_SRC=/path/to/ductus/src
rerender: venv
	$(PY) assemble/build.py $(CONFIG) --rerender --timings

# One scripted terminal session: screenshots, video, crops. Needs Xvfb, xfwm4, xfce4-terminal, xdotool, ffmpeg.
capture: venv
	$(PY) terminal-proof/session.py $(CONFIG) --out capture

privacy:
	./scripts/privacy_check.sh

bench: venv
	./scripts/bench.sh

clean:
	rm -rf examples/*/build capture
