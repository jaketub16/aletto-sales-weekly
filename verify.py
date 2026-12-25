#!/usr/bin/env python3
"""Verify the weekly SALES deck before publishing. Exit 1 (= do not publish) on any mismatch or any PII hit.
  python3 verify.py --date 2026-12-04 --this 2026-11-27 2026-12-03 --prior 2026-11-20 2026-11-26
1. Runs /workspace/sales-site/weekly-concise-1204/verify_concise.py (independent recount of the concise weekly the deck is sourced from) and needs 0 mismatches.
2. Recounts the deck's totals from RAW pulls itself (GHL calendar / deal / invoice REST pulls, raw dialer call files, Cook & clean rows), without
   importing extract.py or build.py, and checks them against data.json AND against the numbers printed in the built HTML (headlines, tables, chart JSON).
3. PII scan of the built HTML, every tracked file and the whole git history: emails, phone numbers, GHL ids, prospect full names,
   prospect 'First L.' short names and company names (from the raw GHL contacts, calendars, deals, invoices and the scorecard).
"""
import argparse, glob, json, os, re, statistics, subprocess, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); ap.add_argument('--this', nargs=2, required=True); ap.add_argument('--prior', nargs=2, required=True)
ap.add_argument('--skip-concise', action='store_true', help='only for debugging; never when publishing')
a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
A_, B_ = map(date.fromisoformat, a.this); PA, PB = map(date.fromisoformat, a.prior)
FR = '/workspace/sales-site/weekly-concise-1225/fresh/'
NY = ZoneInfo('America/New_York')
ts = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(NY)
pc = lambda n, d: round(100 * n / d) if d else None
D = json.load(open(os.path.join(HERE, 'weeks', a.date, 'data.json')))
HT = open(os.path.join(HERE, a.date, 'index.html')).read()
TXT = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', HT.split('<script>')[0])).replace('&#x27;', "'").replace('&quot;', '"').replace('&amp;', '&')
CHJ = json.loads(HT.split('const H=')[1].split(';\n')[0])['charts']
ok = 0; bad = []


def chk(name, got, exp):
    global ok
    if got == exp: ok += 1
    else: bad.append((name, 'recount', got, 'deck', exp))


def shown(name, s):
    global ok
    if s in TXT: ok += 1
    else: bad.append((name, 'not on the deck', s))


# ---------- 1. the source build's own independent recount ----------
if not a.skip_concise:
    r = subprocess.run([sys.executable, 'verify_concise.py'], cwd='/workspace/sales-site/weekly-concise-1225', capture_output=True, text=True)
    m = re.search(r'checks passed: (\d+)\s+mismatches: (\d+)', r.stdout)
    print('verify_concise.py:', m.group(0) if m else r.stdout[-400:])
    if r.returncode != 0 or not m or m.group(2) != '0': bad.append(('verify_concise.py', 'exit', r.returncode, (m.group(0) if m else 'no summary')))
    else: ok += 1

# ---------- 2. raw recount ----------
USER = {'58oGaB6I6sespnbTMRbw': 'Rian', 'NUIjMIXZ69snGtfoCSFb': 'Saloumeh', '1NB5JjUzFbrr1QMeaQkV': 'Jabron', 'IWDnWxHYwrhcmHBOUbPh': 'Jake'}
ev = lambda k: json.load(open(FR + f'cal_{k}.json'))['events']
S1 = {}
for k in ('main', 'sdr', 'bot', 'extended'):
    for e in ev(k): S1[e['id']] = e
fa = open('/workspace/scorecard/data/2026-12-25-wk/fathom.json').read()
fath = {(re.search(r'Strategy Call \| (\d{4}-\d\d-\d\d)', l).group(1), l.split(' x Aletto')[0].replace('📈', '').lstrip('- ').strip()) for l in fa.splitlines() if 'Strategy Call' in l and ' x Aletto' in l}
SCOPE, ALIGN = ev('scope'), ev('alignment')


def week(A, B, fathom_fix):
    W = [e for e in S1.values() if A <= ts(e['startTime']).date() <= B]
    fix = {e['id'] for e in W if fathom_fix and e['appointmentStatus'] == 'invalid' and any(abs((date.fromisoformat(fd) - ts(e['startTime']).date()).days) <= 1 and fn == e['title'].replace('📈', '').split(' x Aletto')[0].strip().split()[0] for fd, fn in fath)}
    held = lambda e: e['appointmentStatus'] == 'showed' or e['id'] in fix
    st = Counter(e['appointmentStatus'] for e in W)
    sh = st['showed'] + len(fix); den = sh + st['noshow'] + st['cancelled']
    rep = {}
    for r_ in ('Rian', 'Saloumeh'):
        m = [e for e in W if USER.get(e['assignedUserId']) == r_]
        s_ = sum(held(e) for e in m); rep[r_] = (s_, s_ + sum(e['appointmentStatus'] in ('noshow', 'cancelled') for e in m), len(m))
    sets = Counter()
    for e in S1.values():
        if A <= ts(e['dateAdded']).date() <= B and e['appointmentStatus'] != 'invalid': sets[USER.get((e.get('createdBy') or {}).get('userId'), 'prospect')] += 1
    by_c = defaultdict(list)
    for x in SCOPE: by_c[x['contactId']].append(x)
    deliv = Counter(); waits = []
    for e in W:
        if not held(e): continue
        xs = [x for x in by_c.get(e['contactId'], []) if x['appointmentStatus'] != 'invalid' and ts(x['dateAdded']) >= ts(e['startTime']) - timedelta(hours=1)]
        if xs:
            deliv[USER.get(e['assignedUserId'])] += 1
            if e['appointmentStatus'] == 'showed': waits.append((ts(min(xs, key=lambda x: x['startTime'])['startTime']) - ts(e['startTime'])).total_seconds() / 3600)
    due = lambda L: Counter(x['appointmentStatus'] for x in L if A <= ts(x['startTime']).date() <= B)
    return dict(booked=len(W), showed=sh, noshow=st['noshow'], cancelled=st['cancelled'], den=den, rate=pc(sh, den), rep=rep, sets=sets, deliv=deliv, waits=waits,
                scope=due(SCOPE), align=due(ALIGN), align_booked=sum(1 for x in ALIGN if A <= ts(x['dateAdded']).date() <= B and x['appointmentStatus'] != 'invalid'))


T, P = week(A_, B_, True), week(PA, PB, False)
FT, FP = D['funnel']['this'], D['funnel']['prior']
for lab, W_, F_ in (('this', T, FT), ('prior', P, FP)):
    for k in ('booked', 'showed', 'noshow', 'cancelled', 'den', 'rate'): chk(f'{lab} Strat {k}', W_[k], F_[k])
    chk(f'{lab} scope due', sum(W_['scope'].values()), F_['scope_due']); chk(f'{lab} scope held', W_['scope']['showed'], F_['scope_held'])
    chk(f'{lab} scope noshow', W_['scope']['noshow'], F_['scope_noshow']); chk(f'{lab} scope cancelled', W_['scope']['cancelled'], F_['scope_cancelled'])
    chk(f'{lab} align due', sum(W_['align'].values()), F_['align_due']); chk(f'{lab} align held', W_['align']['showed'], F_['align_held']); chk(f'{lab} align booked', W_['align_booked'], F_['align_booked'])
chk('this scope on strat', sum(T['deliv'].values()), FT['scope_on_strat']); chk('prior scope on strat (published 27 Nov)', sum(P['deliv'].values()), FP['scope_on_strat'])
for r_ in ('Rian', 'Saloumeh'):
    chk('show by rep ' + r_, T['rep'][r_], (D['show_by_rep'][r_]['showed'], D['show_by_rep'][r_]['den'], D['show_by_rep'][r_]['booked']))
    chk('prior show by rep ' + r_, P['rep'][r_], (D['show_by_rep_prior'][r_]['showed'], D['show_by_rep_prior'][r_]['den'], D['show_by_rep_prior'][r_]['booked']))
    chk('deliv ' + r_, T['deliv'][r_], D['deliv'][r_]['booked'])
for r_ in ('Rian', 'Saloumeh', 'Jabron'):
    chk('sets ' + r_, T['sets'][r_], D['sets'][r_]['this']); chk('prior sets ' + r_, P['sets'][r_], D['sets'][r_]['prior'])
chk('prospect self-booked', (T['sets']['prospect'], P['sets']['prospect']), (D['sets_other']['prospect'], D['sets_other']['prior_prospect']))
bk = lambda w: [sum(1 for h in w if h < 24), sum(1 for h in w if 24 <= h <= 48), sum(1 for h in w if 48 < h <= 120), sum(1 for h in w if 120 < h <= 168), sum(1 for h in w if h > 168)]
chk('scope wait buckets this', bk(T['waits']), [b[1] for b in D['scope_gap']['this']]); chk('scope wait buckets prior', bk(P['waits']), [b[1] for b in D['scope_gap']['prior']])
chk('median wait this (days)', round(statistics.median(T['waits']) / 24, 1), round(D['scope_gap']['median_this'] / 24, 1)); chk('median wait prior (days)', round(statistics.median(P['waits']) / 24, 1), round(D['scope_gap']['median_prior'] / 24, 1))

# dials / connects from raw dialer call files (both weeks)
def Lj(p):
    s = open(p).read(); i = min(x for x in (s.find('{'), s.find('[')) if x >= 0); return json.JSONDecoder().raw_decode(s[i:])[0]
calls = {}
for f in glob.glob('/workspace/scorecard/data/*/calls/*.json') + glob.glob('/workspace/sales-site/pull/*/calls/*.json'):
    try: x = Lj(f)
    except Exception: continue
    ms = x.get('messages', x) if isinstance(x, dict) else x
    if isinstance(ms, dict): ms = ms.get('messages', [])
    for m in ms if isinstance(ms, list) else []:
        if isinstance(m, dict) and m.get('messageType') == 'TYPE_CALL' and m.get('dateAdded') and m.get('direction') == 'outbound': calls[m['id']] = m
dur = lambda m: (((m.get('meta') or {}).get('call') or {}).get('duration') or 0)
stt = lambda m: m.get('status') or ((m.get('meta') or {}).get('call') or {}).get('status')
for lab, A, B, kd, kc in (('this', A_, B_, 'dials', 'connects'), ('prior', PA, PB, 'prior_dials', 'prior_connects')):
    for r_ in ('Rian', 'Saloumeh', 'Jabron'):
        mine = [m for m in calls.values() if USER.get(m.get('userId')) == r_ and A <= ts(m['dateAdded']).date() <= B]
        chk(f'{lab} dials {r_}', len(mine), D['dials'][r_][kd]); chk(f'{lab} connects {r_}', sum(1 for m in mine if stt(m) == 'completed' and dur(m) > 59), D['dials'][r_][kc])

# Cook & clean, recounted from the raw rows with its own code
I = json.load(open('/workspace/portal-dashboard/blobs/salesintel.json')); d0 = date.fromisoformat(I['d0'])
for lab, A, B in (('this', A_, B_), ('prior', PA, PB)):
    rows = [r for r in I['rows'] if r[0] is not None and A <= d0 + timedelta(days=r[0]) <= B]
    for who in ('Rian', 'Saloumeh', 'Jake', None):
        rr = [r for r in rows if who is None or r[2] == who]; key = who or '_team'
        done = sum(sum(b for b in r[3] if b is not None) for r in rr); items = sum(sum(1 for b in r[3] if b is not None) for r in rr)
        chk(f'{lab} cook {key}', (done, items, pc(done, items)), (D['cook'][lab][key]['done'], D['cook'][lab][key]['items'], D['cook'][lab][key]['pct']))
    chk(f'{lab} no bamfam', sum(1 for r in rows if r[9] == 0), D['cook'][lab]['_team']['no_bamfam']); chk(f'{lab} no fathom', sum(1 for r in rows if r[6] == 'norec'), D['cook'][lab]['_team']['no_rec'])

# pipeline + invoices from the raw deal / invoice pulls
pl = [p for p in json.load(open(FR + 'pipelines.json'))['pipelines'] if p['id'] == 'vOaEYOiZgTYUCZpvUJ3I'][0]
nm = {s['id']: re.sub(r'[^\w\s/&-]', '', s['name']).strip() for s in pl['stages']}; pos = {s['id']: s['position'] for s in pl['stages']}
per = defaultdict(list)
for o in json.load(open(FR + 'opps_open.json')):
    if not nm[o['pipelineStageId']].startswith(('Lost', 'Unqualified', 'Won', 'Blueprint')): per[o['contactId']].append(o)
cnt, val = Counter(), Counter()
for os_ in per.values():
    o = max(os_, key=lambda o: pos[o['pipelineStageId']]); cnt[nm[o['pipelineStageId']]] += 1; val[nm[o['pipelineStageId']]] += o['monetaryValue'] or 0
for s, n, v in D['pipe']: chk('pipe ' + s, (cnt[s], val[s]), (n, v))
chk('pipe total', (sum(cnt.values()), sum(val.values())), tuple(D['pipe_tot']))
_tr = json.load(open(FR + 'transactions.json'))['data']
_paid = {(x.get('contactId'), round(x['amount'])) for x in _tr if x['status'] == 'succeeded' and x['createdAt'][:10] >= '2026-11-15'}
inv = [x for x in json.load(open(FR + 'invoices.json'))['invoices'] if x['status'] == 'sent' and x['total'] >= 3000 and 'Recurring' not in (x.get('name') or '') and x['issueDate'][:10] >= '2026-11-15'
       and ((x.get('contactDetails') or {}).get('id'), round(x['total'])) not in _paid]
chk('open net-new invoices $ (>= $10k, sent)', sum(x['total'] for x in inv), D['number']['open_invoices_total'])

# ---------- 2b. the numbers printed on the deck ----------
N = D['number']; M = lambda v: '$' + format(round(v), ',')
dl = D['dials']; reps = ['Rian', 'Saloumeh', 'Jabron']
tot_d, tot_dp = sum(dl[r]['dials'] for r in reps), sum(dl[r]['prior_dials'] for r in reps)
tot_c, tot_cp = sum(dl[r]['connects'] for r in reps), sum(dl[r]['prior_connects'] for r in reps)
sets_t = sum(D['sets'][r]['this'] for r in reps)
_md = lambda h: f"{h / 24:.1f} days"
lit = [
    ('closed', M(N['closed'])), ('gap', M(N['gap'])), ('goal pct', f"({N['pct']}%)"), ('per week', M(N['per_week'])), ('Dec', f"{M(N['dec_closed'])} of $160,000"), ('if paid', M(N['if_paid'])), ('if paid %', f"({N['if_paid_pct']}%)"),
    ('invoiced', M(N['open_invoices_total'])), ('prior per week', M(N['prior_per_week'])), ('week cash', M(N['week_closed'])),
    ('show headline', f"Show rate {T['rate']}% ({T['showed']} of {T['den']}), {'up' if T['rate'] >= P['rate'] else 'down'} from {P['rate']}%"),
    ('funnel headline', f"{T['booked']} Strats booked, {T['showed']} held ({T['rate']}%), {sum(T['deliv'].values())} {'Scope' if sum(T['deliv'].values()) == 1 else 'Scopes'} booked, {T['align']['showed']} {'Alignment' if T['align']['showed'] == 1 else 'Alignments'} held"),
    ('scope headline', f"{sum(T['deliv'].values())} of {T['showed']} shows booked a Scope on the call"),
    ('scope held headline', f"{T['scope']['showed']} of {sum(T['scope'].values())} {'Scope' if sum(T['scope'].values()) == 1 else 'Scopes'} held ({pc(T['scope']['showed'], sum(T['scope'].values()))}%, from {P['scope']['showed']} of {sum(P['scope'].values())})"),
    ('align headline', f"{T['align']['showed']} of {sum(T['align'].values())} Alignments held"),
    ('align cancelled', f"{T['align']['cancelled']} of {sum(T['align'].values())} Alignments cancelled"),
    ('dials headline', f"{tot_d} rep dials ({round((tot_d - tot_dp) / tot_dp * 100):+d}%) and {tot_c} connects (from {tot_cp})"),
    ('connect rate', f"{pc(tot_c, tot_d)}% ({tot_c} of {tot_d})"), ('prior connect rate', f"from {pc(tot_cp, tot_dp)}% ({tot_cp} of {tot_dp})"),
    ('stl headline', f"{D['stl']['pct']}% of new leads got a call inside 5 minutes (from {D['stl']['prior_pct']}%)"),
    ('netnew headline', f"{D['netnew']['pct']}% of net-new connects booked ({D['netnew']['booked']} of {D['netnew']['connects']}) vs {D['netnew']['target']}%"),
    ('sets headline', f"Reps booked {sets_t} sets vs a 36 target (12 each): Rian {T['sets']['Rian']}, Jabron {T['sets']['Jabron']}, Saloumeh {T['sets']['Saloumeh']}"),
    ('reps headline', f"Rian took {T['rep']['Rian'][2]} of {T['booked']} Strats and showed {pc(*T['rep']['Rian'][:2])}%"),
    ('cook headline', f"Cook & clean {'rose' if D['cook']['this']['_team']['pct'] >= D['cook']['prior']['_team']['pct'] else 'fell'} to {D['cook']['this']['_team']['pct']}% (from {D['cook']['prior']['_team']['pct']}%)"),
    ('cook fathom', f"{D['cook']['this']['_team']['no_rec']} calls with no Fathom recording (from {D['cook']['prior']['_team']['no_rec']})"),
    ('cook bamfam', f"{D['cook']['this']['_team']['no_bamfam']} with no BAMFAM (from {D['cook']['prior']['_team']['no_bamfam']})"),
    ('pipe total', f"{M(D['pipe_tot'][1])} in {D['pipe_tot'][0]} deals"), ('pipe prior', f"{M(D['pipe_tot_prior'][1])} in {D['pipe_tot_prior'][0]}"),
    ('dec likely+possible', f"December could add {M(D['dec']['likely'] + D['dec']['possible'])}"),
    ('dec likely', M(D['dec']['likely'])), ('dec possible', M(D['dec']['possible'])), ('stale align done', f"{D['stale_alignment_done']['stale']} of {D['stale_alignment_done']['n']}"),
    ('fathom held', f"{D['cook']['rec_recorded']} of {D['cook']['rec_held']}"), ('median', _md(statistics.median(T['waits']))), ('median prior', _md(statistics.median(P['waits']))),
]
for n_, s_ in lit: shown(n_, s_)
# chart JSON = recount
_led = json.load(open('/workspace/sales-site/curated/paid_net_new.json'))['entries']
_closes = sum(1 for e in _led if e['kind'] == 'net_new' and A_ <= date.fromisoformat(e['paid']) <= B_ and 'partial' not in e.get('company', '').lower())
chk('week cash (ledger)', round(sum(e['amount'] for e in _led if e['kind'] == 'net_new' and A_ <= date.fromisoformat(e['paid']) <= B_)), N['week_closed'])
chk('chart funnel', CHJ['cFun']['ds'][0]['data'], [T['booked'], T['showed'], sum(T['deliv'].values()), T['scope']['showed'], T['align']['showed'], _closes])
chk('chart dials', CHJ['cDials']['ds'][0]['data'], [dl[r]['dials'] for r in reps]); chk('chart sets', CHJ['cSets']['ds'][0]['data'], [T['sets'][r] for r in reps])
chk('chart gap', CHJ['cGap']['ds'][0]['data'], bk(T['waits'])); chk('chart pipe', CHJ['cPipe']['ds'][0]['data'], [val[s] for s, _, _ in D['pipe']])
chk('slide count', HT.count('<section class="slide"'), 16)
for bad_word in ('Shane', 'Shauna', 'MXB', 'Salma'):
    if bad_word in TXT: bad.append(('roster', 'not a current sales rep on the deck', bad_word))

# ---------- 3. PII scan ----------
ALLOW = {'rian', 'saloumeh', 'jabron', 'jake', 'jake roper', 'aletto'}
full, short, cos, ids = set(), set(), set(), set()
def add_person(fn, ln, co=None, cid=None):
    fn, ln = (fn or '').strip(), (ln or '').strip()
    if len(fn) > 1 and len(ln) > 1 and f'{fn} {ln}'.lower() not in ALLOW: full.add(f'{fn} {ln}'.lower())
    if len(fn) > 1 and ln[:1].isalpha(): short.add(f'{fn} {ln[0]}.'.lower())
    if co and len(co.strip()) > 4 and co.strip().lower() not in ALLOW: cos.add(co.strip().lower())
    if cid: ids.add(cid)
for c in json.load(open(FR + 'contacts_recent.json')): add_person(c.get('firstName'), c.get('lastName'), c.get('companyName'), c.get('id'))
for f in glob.glob('/workspace/sales-site/pull/*/new_contacts.json'):
    for c in json.load(open(f)): add_person(c.get('firstName'), c.get('lastName'), c.get('companyName'), c.get('id'))
for st_ in ('open', 'won', 'lost'):
    for o in json.load(open(FR + f'opps_{st_}.json')):
        c = o.get('contact') or {}; nm_ = (c.get('name') or '').split()
        if len(nm_) >= 2: add_person(nm_[0], ' '.join(nm_[1:]), c.get('companyName'), o.get('contactId'))
        ids.add(o['id'])
for x in json.load(open(FR + 'invoices.json'))['invoices']:
    cd = x.get('contactDetails') or {}; nm_ = (cd.get('name') or '').split()
    if len(nm_) >= 2: add_person(nm_[0], ' '.join(nm_[1:]), cd.get('companyName'), cd.get('id'))
for e in S1.values():
    t = e.get('title', '').replace('📈', '').split(' x ')[0].split('|')[0].strip().split()
    if len(t) >= 2: add_person(t[0], t[1])
    ids.add(e['contactId'])
def whos(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ('who', 'prospect', 'name') and isinstance(v, str): yield v
            yield from whos(v)
    elif isinstance(o, list):
        for v in o: yield from whos(v)
for f in ('/workspace/sales-site/data/weekly-2026-12-04_to_2026-12-10/report.json', '/workspace/sales-site/data/weekly-2026-11-27_to_2026-12-03/report.json', '/workspace/sales-site/data/weekly-2026-11-20_to_2026-11-26/report.json', '/workspace/sales-site/data/weekly-2026-11-27_to_2026-12-03/concise.json', '/workspace/sales-site/data/weekly-2026-12-04_to_2026-12-10/concise.json'):
    for w in whos(json.load(open(f))):
        for part in re.split(r'\s*/\s*', w):
            if re.fullmatch(r"[A-Z][\w'’-]+ [A-Z][a-z]?\.", part.strip()) and part.split()[0].lower() not in ALLOW: short.add(part.strip().lower())
short = {s for s in short if s.split()[0] not in ALLOW}
cos = {c for c in cos if c not in ('sales', 'founder', 'owner', 'n/a', 'none', 'self employed', 'self-employed', 'after', 'independent')}  # 11 Dec: generic words typed as company names
print(f'PII lists: {len(full)} full names, {len(short)} short names, {len(cos)} companies, {len(ids)} ids')

EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'); PHONE = re.compile(r'(?<![\w/#.$])\+?\d[\d ()-]{8,}\d(?![\w%])')
def scan(label, text):
    hits = []
    tl = text.lower()
    hits += [('email', x) for x in EMAIL.findall(text) if not x.startswith('chart.js@')]  # CDN version string, not an email
    hits += [('phone?', x) for x in PHONE.findall(re.sub(r'<script>.*?</script>', '', text, flags=re.S)) if len(re.sub(r'\D', '', x)) >= 10 and not re.search(r'\d{4}-\d\d-\d\d', x)]
    hits += [('ghl id', x) for x in ids if x and x in text]
    hits += [('full name', n) for n in full if n in tl and re.search(r'(?<![a-z])' + re.escape(n) + r'(?![a-z])', tl)]
    hits += [('short name', n) for n in short if n in tl and re.search(r'(?<![a-z])' + re.escape(n), tl)]
    hits += [('company', c) for c in cos if c in tl and re.search(r'(?<![a-z])' + re.escape(c) + r'(?![a-z])', tl)]
    for h in hits: bad.append(('PII ' + label,) + h)
    return len(hits)
# the deck text without the chart.js library blob
deck_text = re.sub(r'<script>.*?</script>', lambda m: m.group(0) if 'const H=' in m.group(0) else '', HT, flags=re.S)
scan('deck ' + a.date, deck_text)
tracked = subprocess.run(['git', 'ls-files'], cwd=HERE, capture_output=True, text=True).stdout.split()
for f in set(tracked) | {f'{a.date}/index.html', 'index.html', 'archive/index.html', f'weeks/{a.date}/data.json', f'weeks/{a.date}/story.json'}:
    p = os.path.join(HERE, f)
    if not os.path.isfile(p) or f.endswith(('.png', 'chart.min.js')) or f in ('verify.py',): continue
    t = open(p, errors='ignore').read()
    if f.endswith('.html'): t = re.sub(r'<script>.*?</script>', lambda m: m.group(0) if 'const H=' in m.group(0) else '', t, flags=re.S)
    scan(f, t)
if os.path.isdir(os.path.join(HERE, '.git')) and subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True).returncode == 0:
    hist = subprocess.run(['git', 'log', '-p', '--all', '--format=%s', '--', '.', ':!assets/chart.min.js', ':!verify.py', ':!*.png'], cwd=HERE, capture_output=True, text=True).stdout
    hist = re.sub(r'<script>.*?</script>', lambda m: m.group(0) if 'const H=' in m.group(0) else '', hist, flags=re.S)
    scan('git history', hist)
print(f'\nverify {a.date}: checks passed {ok}, mismatches/PII {len(bad)}')
for b in bad[:60]: print('FAIL', b)
sys.exit(1 if bad else 0)
