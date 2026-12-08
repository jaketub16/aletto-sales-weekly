# Aletto · Friday sales deck

Live, branded HTML deck of the weekly sales pack (Fri–Thu New York days vs the week before). Same Apple-glass system and rules as the
marketing deck (`/workspace/aletto-tof-weekly`): 16 slides, one idea each, every headline is the takeaway with its number, one chart or small
table plus 2–3 bullets, week over week, exact numbers on hover.

- Latest week: `/` · each week: `/<Friday YYYY-MM-DD>/` · archive: `/archive/`
- Arrow keys / space / swipe, **N** speaker notes, `?static` no animation, `#5` jumps to slide 5.
- PUBLIC site: numbers and rep first names only. No prospect names, emails, phones or companies (they stay in the private portal).

## Slide order
1 title · 2 week verdict + the number and gap · 3 cash and closes · 4 funnel step by step · 5 show rate by who booked · 6 Scope booked on the
Strat (BAMFAM) and how far out · 7 Scopes and Alignments held · 8 dials and connects vs floors · 9 speed to lead + net-new book rate ·
10 sets vs the 12-a-week target · 11 per-rep table (Rian, Saloumeh, Jabron; Jake is the only closer and stays off) · 12 cook & clean, Fathom, BAMFAM ·
13 keep / stop / start · 14 pipeline by stage + what can close in December (amounts only) · 15 recommended moves (each waiting on Jake's go) · 16 data gaps.

## Weekly rebuild (Friday)
1. Run the concise weekly first (`/workspace/sales-site/weekly-concise-1204/README.md`): fresh GHL pulls (read-only), `prep_concise.py`, and
   `verify_concise.py` must print 0 mismatches. The scorecard weekly `report.json` for this and last week must exist in `/workspace/sales-site/data/`.
   Cook & clean comes from `/workspace/portal-dashboard/blobs/salesintel.json` (refreshed by the portal push).
2. Copy last week's `weeks/<date>/story.json` and rewrite the words from the new `data.json` (headlines, bullets, keep/stop/start, moves, gaps).
3. If headline wording changes, update the `lit` checks in verify.py (they are built from the recount, not from data.json).
4. `./publish.sh <Fri> <this Fri> <this Thu> <prior Fri> <prior Thu>` → extract → build → verify (blocks on any mismatch or PII hit) → commit + push.
5. Screenshots: `./shoot.sh <date>` → `/workspace/aletto-sales-weekly-notes/shots/<date>/`.

Files: `extract.py` (sources → data.json, numbers only), `build.py` (data + story → HTML), `verify.py` (runs verify_concise.py, then its own
recount from raw pulls + deck literal checks + chart JSON checks + PII scan of files and git history), `assets/` (CSS, Chart.js, logo, sales.js), `weeks/<date>/`.

## Definitions
- Show rate = showed ÷ (showed + no-show + cancelled), from GHL outcome; invalid out. Fathom-recorded "invalid" Strats count as held.
- Scope booked on the Strat (BAMFAM) = non-invalid Scope created from 1 h before the Strat. Wait = Strat start → Scope start; the rule is 24–48 h after the Strat (Jake, 5 Dec 2026; same as the handbook).
- Set = valid Strat a rep created in the week (booking date), any channel. Target 12 / week per apprentice (Jake, 4 Dec 2026).
- Net-new book rate = new leads (≤7 days in GHL) who booked within 24 h of a 60 s+ call. Connect = completed call > 59 s.
- Net new closed = cash received from a new client by paid date; repeat and upsell excluded. December list = likely (invoiced), possible, at risk, long shot.
- Last week is restated from the latest read where raw data exists (calendars, dialer); otherwise as published on the prior Friday (labelled on slide 16).

## Mon–Sun status deck (added 8 Dec 2026)
Weekly status deck for the Tuesday status meeting (Mon–Sun New York week vs the week before), merged by Masterman into the combined deck for Yona. 11 slides, numbers only.
- Live: `/<Sunday YYYY-MM-DD>/` (first one: `/2026-12-07/`); the root `/` and `/archive/` show the newest deck of either kind.
- Code: `build_status.py` (HTML from `status-weeks/<date>/data.json` + `meta.json`), `publish_status.sh`. Numbers are made by `/workspace/aletto-sales-weekly-status/` (`pull.py` REST GETs, `compute.py`, independent recount `verify.py`, deck-literal check `verify_deck.py`, `make_story.py`, `pii_scan.py`); that folder holds raw GHL pulls with personal data, so it is NOT in this repo.
- Definitions: real show rate = showed ÷ (showed + no-show + cancelled); raw = showed ÷ all Strats booked; outcome from the GHL appointment status (Fathom recording lifts an invalid / no-outcome Strat to held). Dials = outbound calls from the full GHL call-log export (not comparable with the Friday decks). Cash = net-new client payments by paid date (GHL + paid ledger + Gmail); partials labelled; repeat clients out. Scope standard 24–48 h.
- `python3 build.py --index-only` refreshes the root and archive without rebuilding or republishing any deck.
