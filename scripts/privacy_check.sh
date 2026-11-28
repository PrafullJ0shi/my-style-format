#!/bin/sh
# Fails if the repo holds anything that must stay private: a university name or location, long
# ID-like numbers, the private style folder, or hints of the machine it was built on.
# Run it before every push:  make privacy
cd "$(dirname "$0")/.." || exit 2
PAT='uttaranchal|dehradun|naac|ductus-private|ductus-styles|grok-bot|/workspace/|/home/box|\b[0-9]{9,}\b'
if git ls-files -z | xargs -0 grep -I -n -i -E "$PAT" -- 2>/dev/null | grep -v '^scripts/privacy_check.sh'; then
    echo "privacy check FAILED: see the lines above" >&2
    exit 1
fi
if git ls-files | grep -i -E '(^|/)(styles?|private)/|\.npz$|\.pt$|\.ckpt$' ; then
    echo "privacy check FAILED: style or model files are tracked" >&2
    exit 1
fi
echo "privacy check passed"
