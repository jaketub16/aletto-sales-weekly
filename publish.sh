#!/bin/bash
# usage: ./publish.sh <Friday YYYY-MM-DD> <this Fri> <this Thu> <prior Fri> <prior Thu>
# Rebuilds, verifies (blocks on ANY mismatch or PII hit), then commits and pushes to GitHub Pages. Never posts anywhere else.
set -e; cd "$(dirname "$0")"
d=$1; python3 extract.py --date $d --this $2 $3 --prior $4 $5
python3 build.py weeks/$d
git add -A
python3 verify.py --date $d --this $2 $3 --prior $4 $5 || { echo "VERIFY FAILED: not publishing"; git reset -q; exit 1; }
git commit -qm "Sales deck $d" && git push -q origin main && echo "published https://jaketub16.github.io/aletto-sales-weekly/$d/"
