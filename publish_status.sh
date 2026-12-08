#!/bin/bash
# usage: ./publish_status.sh   (Mon-Sun status deck for the week ending 2026-12-07; numbers come from /workspace/aletto-sales-weekly-status)
# (raw/ pulls + Fathom list are refreshed first by pull.py and the Fathom list_meetings call) compute -> verify (independent recount, blocks on any mismatch) -> story -> build -> PII scan -> commit + push. Never posts anywhere else.
set -e; cd /workspace/aletto-sales-weekly-status
python3 compute.py >/dev/null && python3 verify.py && python3 make_story.py
cd /workspace/aletto-sales-weekly && python3 build_status.py status-weeks/2026-12-07 && python3 build.py --index-only
(cd /workspace/aletto-sales-weekly-status && python3 verify_deck.py) || { echo 'DECK VERIFY FAILED: not publishing'; exit 1; }
python3 /workspace/aletto-sales-weekly-status/pii_scan.py 2026-12-07 archive/index.html index.html
git add README.md build.py build_status.py publish_status.sh status-weeks 2026-12-07 index.html archive/index.html
git commit -qm "Sales status deck 2026-12-07 (Mon 1 - Sun 7 Dec 2026)" && git push -q origin main && echo "published https://jaketub16.github.io/aletto-sales-weekly/2026-12-07/"
