#!/bin/bash
# usage: WE=<week-ending Sunday YYYY-MM-DD> CASH_EXPECT='{"prior":N,"this":N}' ./publish_status.sh   (DRY=1 builds and checks without pushing)
# Mon-Sun status deck. raw/ pulls + Fathom list are refreshed first by pull.py and the Fathom list_meetings call. compute -> verify (independent recount, blocks on any mismatch) -> story -> build -> deck verify -> PII scan -> commit + push. Never posts anywhere else.
set -eo pipefail; : "${WE:?set WE}"; : "${CASH_EXPECT:?set CASH_EXPECT}"; export WE CASH_EXPECT
cd /workspace/aletto-sales-weekly-status
python3 compute.py >/dev/null && python3 verify.py | grep -v '^  ' && python3 make_story.py
cd /workspace/aletto-sales-weekly && python3 build_status.py status-weeks/$WE && python3 build.py --index-only
(cd /workspace/aletto-sales-weekly-status && python3 verify_deck.py) || { echo 'DECK VERIFY FAILED: not publishing'; exit 1; }
python3 /workspace/aletto-sales-weekly-status/pii_scan.py $WE archive/index.html index.html
if [ "${DRY:-}" = 1 ]; then echo 'dry run: built and checked, not pushed'; exit 0; fi
git add README.md build.py build_status.py publish_status.sh status-weeks $WE index.html archive/index.html
git commit -qm "Sales status deck $WE (Mon-Sun NY week ending $WE)" && git push -q origin main && echo "published https://jaketub16.github.io/aletto-sales-weekly/$WE/"
