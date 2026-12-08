#!/usr/bin/env python3
"""Aletto weekly SALES STATUS deck (Mon-Sun New York weeks). Same glass-UI system/assets as build.py (Friday pack).
  python3 build_status.py status-weeks/2026-12-07          -> /2026-12-07/index.html (+ root index + archive via build.py)
status-weeks/<Sunday>/data.json = numbers only (made by /workspace/aletto-sales-weekly-status/compute.py, recounted by verify.py).
PUBLIC site: numbers and rep first names only. No prospect/company names, emails, phones, recording links."""
import base64, html, json, os, sys
R = os.path.dirname(os.path.abspath(__file__))
A = lambda p: open(os.path.join(R, 'assets', p)).read()
E = html.escape
M = lambda v: '—' if v is None else '$' + format(round(v), ',')
PC = lambda n, d: round(100 * n / d) if d else None


def chg(a, b):
    if not b: return 'new' if a else '±0'
    p = round((a - b) / b * 100); return ('+' if p > 0 else '') + str(p) + '%'


def delta(a, b, good='up', fmt=str, label='last week', pts=False):
    if b is None: return ''
    if a == b: cls, arr = 'fl0', '→'
    else:
        up = a > b; cls = ('up' if up == (good == 'up') else 'dn') if good != 'none' else 'fl0'; arr = '▲' if up else '▼'
    ch = (('+' if a - b > 0 else '') + str(a - b) + ' pts') if pts else chg(a, b)
    return f'<div class="deltas"><span class="{cls}">{arr} {ch if a != b else ""}</span><span>{label} {fmt(b)}</span></div>'


def buckets(g):
    b = [('Under 24 h', lambda h: h < 24), ('24–48 h', lambda h: 24 <= h <= 48), ('2–5 days', lambda h: 48 < h <= 120), ('5–7 days', lambda h: 120 < h <= 168), ('Over 7 days', lambda h: h > 168)]
    return [[n, sum(1 for h in g if f(h))] for n, f in b]


def build(wdir):
    D = json.load(open(os.path.join(wdir, 'data.json'))); meta = json.load(open(os.path.join(wdir, 'meta.json')))
    T, P = D['this'], D['prior']; date = meta['date']
    logo = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(R, 'assets/aletto_white.png'), 'rb').read()).decode()
    N = [0]; CH = {}; reps = ['Rian', 'Saloumeh', 'Jabron']; FLOOR = {'Jabron': 500, 'Rian': 150, 'Saloumeh': 150}
    WK, PW = meta['week_label'], meta['prior_label']

    def top(k): N[0] += 1; return f'<div class="top"><span class="kicker">{N[0]:02d} · {k}</span><img src="{logo}" alt="Aletto"></div>'
    def notes(*li): return '<aside class="sn"><ul>' + ''.join(f'<li>{x}</li>' for x in li) + '</ul></aside>'
    def kpi(label, val, d='', color=''): return f'<div class="glass card kpi"><div class="lbl">{label}</div><div class="v" style="{color}">{val}</div>{d}</div>'
    def bl(items): return '<ul class="clean">' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>'
    def chart(cid, title, h=''): return f'<div class="glass card col fill"{h}><div class="lbl">{title}</div><div class="chart"><canvas id="{cid}"></canvas></div></div>'
    def slide(title, kick, h, sub, body, src, nts): return f'''<section class="slide" data-title="{E(title)}">{top(kick)}
<h2>{h}</h2><p class="sub">{sub}</p>
{body}
<div class="src">{src}</div>
{notes(*nts)}</section>'''

    ST, SP = T['strat'], P['strat']; QT, QP = T['qualified'], P['qualified']
    dials = lambda W, k: W['dials'][k]['dials']; conn = lambda W, k: W['dials'][k]['connects']
    TD, PD = sum(dials(T, r) for r in reps), sum(dials(P, r) for r in reps); TC, PCn = sum(conn(T, r) for r in reps), sum(conn(P, r) for r in reps)
    cashT = meta['cash']['this']
    cashP = meta['cash']['prior']
    SRC = f"Source: GHL calendars, dialer and payments (read-only REST), Fathom recordings, paid ledger and Gmail receipts; pulled {D['meta']['ghl_pulled']} Madrid. Weeks are Mon–Sun, New York days."
    DEFS = 'Real show rate = showed ÷ (showed + no-show + cancelled). Raw show rate = showed ÷ all Strats booked (invalid and no-outcome included). Outcome comes from the GHL appointment status, never tags.'
    slides = []

    slides.append(f'''<section class="slide" data-title="Title">{top('Sales status · ' + meta['title_date'])}
<div class="title-wrap"><div class="kicker" style="color:var(--blu)">Weekly sales status</div>
<h1>Sales status<span class="dot">.</span><br>{E(WK)}</h1>
<p class="sub" style="max-width:900px">Calls, confirmations, show rates (raw and real), Strats, qualified, Scopes, Alignments and cash, compared with {E(PW)}. Numbers only: no prospect or company names on this page.</p>
<div><span class="chip">← → or swipe to move</span><span class="chip">N for speaker notes</span><span class="chip">Hover any chart for exact numbers</span><span class="chip"><a href="../archive/" style="color:inherit">Past decks →</a></span></div></div>
<div class="src">{SRC} Built {D['meta']['built']} Madrid, read-only.</div>
{notes('Mon 1 Dec to Sun 7 Dec, New York days, against Mon 24 Nov to Sun 30 Nov.', 'Every number was recounted by a second, independent script before publishing. Partial numbers are labelled on the slide and on the last slide.')}</section>''')

    # 2 week in numbers
    k = ''.join([
        kpi('Strats held', ST['showed'], delta(ST['showed'], SP['showed'])),
        kpi('Show rate · real', f"{ST['real']}%", delta(ST['real'], SP['real'], fmt=lambda v: f'{v}%', pts=True), 'color:var(--amb)'),
        kpi('Qualified', QT['qual'], delta(QT['qual'], QP['qual'])),
        kpi('Scopes booked', T['scope_booked'], delta(T['scope_booked'], P['scope_booked'])),
        kpi('Scopes held', T['scope']['held'], delta(T['scope']['held'], P['scope']['held'])),
        kpi('Alignments held', T['align']['held'], delta(T['align']['held'], P['align']['held'])),
        kpi('Cash collected · partial', M(cashT), delta(cashT, cashP, fmt=M), 'color:var(--grn)' if cashT else ''),
        kpi('Dials', f'{TD:,}', delta(TD, PD, fmt=lambda v: f'{v:,}')),
    ])
    inwin_n = T['scope_in_window']; nsc = len(T['scope_gaps_h'])
    fl = ''.join(f'<div class="glass card flag {c}"><b>{t}</b><p>{p}</p></div>' for c, t, p in [
        ('a', f"Show rate {ST['real']}% real, {ST['raw']}% raw", f"{ST['showed']} of {ST['den']} Strats that should have met did. Last week {SP['real']}% real, {SP['raw']}% raw."),
        ('r', f"{inwin_n} of {nsc} Scopes booked inside 24–48 h", f"The standard is 24–48 h after the Strat. Last week {P['scope_in_window']} of {len(P['scope_gaps_h'])}."),
        ('a', f"Cash: {M(cashT)}, partial", f"An instalment of one deal; its first half landed in November. Repeat clients not counted. Last week {M(cashP)}."),
    ])
    slides.append(slide('The week', 'The week in one slide', meta['verdict_h'], meta['verdict_sub'],
        f'<div class="col fill" style="justify-content:center;gap:18px"><div class="grid g4 big4">{k}</div><div class="grid g3">{fl}</div></div>', SRC + ' ' + DEFS,
        [f"{ST['showed']} Strats held, up from {SP['showed']}.", f"Real show rate {ST['real']}%, up {ST['real'] - SP['real']} points; still about half of the Strats on the calendar do not happen.", f"Dials {TD:,} against {PD:,}."]))

    # 3 funnel
    steps = [('Strats booked', ST['booked'], SP['booked'], f"{ST['invalid']} invalid (last week {SP['invalid']})"), ('Strats held', ST['showed'], SP['showed'], f"{ST['real']}% real show rate (last week {SP['real']}%)"),
             ('Qualified', QT['qual'], QP['qual'], f"{PC(QT['qual'], QT['held'])}% of held (last week {PC(QP['qual'], QP['held'])}%)"),
             ('Scope booked on the Strat', QT['scope'], QP['scope'], f"{PC(QT['scope'], QT['held'])}% of held (last week {PC(QP['scope'], QP['held'])}%)"),
             ('Scopes held', T['scope']['held'], P['scope']['held'], f"{T['scope']['held']} of {T['scope']['due']} due (last week {P['scope']['held']} of {P['scope']['due']})"),
             ('Alignments held', T['align']['held'], P['align']['held'], f"{T['align']['held']} of {T['align']['due']} due (last week {P['align']['held']} of {P['align']['due']})")]
    mx = max(s[1] for s in steps) or 1; cols = ['rgba(96,165,250,.55)', 'rgba(96,165,250,.45)', 'rgba(167,139,250,.5)', 'rgba(167,139,250,.4)', 'rgba(251,191,36,.45)', 'rgba(52,211,153,.5)']
    fr = ''.join(f'<div class="frow"><div class="bx" style="width:{max(30, int(100 * (v / mx) ** .5 * 0.62))}%;background:{cols[i]}"><span>{n}</span>{v}</div><div class="cv"><b>{v} ({p})</b>{t}</div></div>' for i, (n, v, p, t) in enumerate(steps))
    CH['cFun'] = {'fmt': 'n', 'labels': [s[0].replace(' on the Strat', '') for s in steps], 'ds': [{'label': 'This week', 'data': [s[1] for s in steps], 'color': 'blu'}, {'label': 'Last week', 'data': [s[1 + 1] for s in steps], 'color': 'gry'}]}
    slides.append(slide('Funnel', 'Funnel · step by step', meta['funnel_h'], meta['funnel_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.15fr 1fr"><div class="glass card col" style="justify-content:center">{fr}</div>
<div class="col" style="gap:14px">{chart('cFun', 'Each step, this week vs last week')}<div class="glass card" style="padding:10px 18px">{bl(meta['funnel_bullets'])}</div></div></div>''',
        SRC + ' Steps are counted in the week they happen (meeting date; Scope booked = on the Strat), not as one cohort. Qualified = Scope booked on the Strat, or the GHL SQL field = Yes (the "qualified" tag only when the field is blank).',
        ['Read it left to right: 12 held, 9 qualified, 7 booked a Scope on the call, 5 Scopes held, 2 Alignments held.', 'Last week the same chain was 9, 8, 7, 5, 1.']))

    # 4 show rate
    CH['cShow'] = {'fmt': '%', 'max': 100, 'zero': True, 'labels': ['Real show rate', 'Raw show rate'],
                   'ds': [{'label': 'This week', 'data': [ST['real'], ST['raw']], 'tips': [f"{ST['showed']} of {ST['den']}", f"{ST['showed']} of {ST['booked']}"], 'color': 'blu'},
                          {'label': 'Last week', 'data': [SP['real'], SP['raw']], 'tips': [f"{SP['showed']} of {SP['den']}", f"{SP['showed']} of {SP['booked']}"], 'color': 'gry'}]}
    def row(lbl, a, b, good=None): return f'<tr><td>{lbl}</td><td><b>{a}</b></td><td class="hint" style="color:var(--mut)">{b}</td></tr>'
    tb = ('<table class="tb"><tr><th>Strats by outcome</th><th>This week</th><th>Last week</th></tr>' + row('Booked (all)', ST['booked'], SP['booked']) + row('Invalid', ST['invalid'], SP['invalid'])
          + row('Showed', ST['showed'], SP['showed']) + row('No-show', ST['noshow'], SP['noshow']) + row('Cancelled', ST['cancelled'], SP['cancelled']) + row('No outcome logged', ST['notlogged'], SP['notlogged'])
          + row('Real = showed ÷ (showed + no-show + cancelled)', f"{ST['showed']}/{ST['den']} = {ST['real']}%", f"{SP['showed']}/{SP['den']} = {SP['real']}%")
          + row('Raw = showed ÷ all booked', f"{ST['showed']}/{ST['booked']} = {ST['raw']}%", f"{SP['showed']}/{SP['booked']} = {SP['raw']}%") + '</table>')
    br = [f"{r}: {D_['showed']} of {D_['den']} real ({D_['real']}%), {D_['raw']}% raw" for r, D_ in T['strat_by_rep'].items()]
    ghl_only = PC(ST['ghl_only_showed'], ST['den'] - ST['fathom_fix'] if ST['fathom_fix'] else ST['den'])
    slides.append(slide('Show rate', 'Funnel · show rate, raw and real', meta['show_h'], meta['show_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.1fr 1fr"><div class="col" style="gap:14px">{chart('cShow', 'Show rate, this week vs last week')}<div class="glass card" style="padding:10px 18px;font-size:13px;color:#c3c9d6"><b style="color:#fff">Definitions.</b> {E(DEFS)}</div></div>
<div class="col" style="gap:14px"><div class="glass card">{tb}</div><div class="glass card" style="padding:10px 18px">{bl(br)}</div></div></div>''',
        SRC + f" {ST['fathom_fix']} Strat(s) this week and {SP['fathom_fix']} last week counted as held because Fathom has a recording although GHL says invalid or no outcome.",
        [f"Real {ST['real']}%, raw {ST['raw']}%. Last week {SP['real']}% and {SP['raw']}%.", f"GHL outcome only, with no Fathom adjustment: {ST['ghl_only_showed']} showed this week and {SP['ghl_only_showed']} last week.", f"{ST['noshow']} no-shows and {ST['cancelled']} cancels this week."]))

    # 5 dials
    CH['cDials'] = {'fmt': 'n', 'labels': reps, 'ds': [{'label': 'This week', 'data': [dials(T, r) for r in reps], 'tips': [f"{conn(T, r)} connects" for r in reps], 'color': 'blu'},
                    {'label': 'Last week', 'data': [dials(P, r) for r in reps], 'tips': [f"{conn(P, r)} connects" for r in reps], 'color': 'gry'},
                    {'label': 'Weekly floor', 'type': 'line', 'data': [FLOOR[r] for r in reps], 'color': 'red', 'marker': True}]}
    slides.append(slide('Calls', 'Activity · dials and connects', meta['dials_h'], meta['dials_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cDials', 'Outbound dials per rep vs weekly floor')}<div class="glass card">{bl(meta['dials_bullets'])}</div></div>''',
        'Source: GHL dialer call log (read-only), outbound calls by user, New York days. Connect = completed call over 60 s. Floors: setter 500 a week (100 a day), Strat takers 150 a week (30 a day). Both weeks use the same full call-log pull, so they compare; older decks counted differently.',
        [f"Team dials {TD:,} against {PD:,}; connects {TC} against {PCn}.", 'Jake is the only closer and is not on the rep rows.']))

    # 6 confirmations
    cT, cP = T['confirm'], P['confirm']
    CH['cConf'] = {'fmt': 'n', 'labels': ['Strats to confirm', 'Called at least once', 'Confirmed before the call'], 'ds': [{'label': 'This week', 'data': [cT['strats'], cT['tried'], cT['confirmed']], 'color': 'blu'}, {'label': 'Last week', 'data': [cP['strats'], cP['tried'], cP['confirmed']], 'color': 'gry'}]}
    k1 = kpi('Confirmation calls made', cT['calls_made'], delta(cT['calls_made'], cP['calls_made']))
    k2 = kpi('Strats called at least once', f"{cT['tried']}/{cT['strats']}", delta(PC(cT['tried'], cT['strats']), PC(cP['tried'], cP['strats']), fmt=lambda v: f'{v}%', pts=True))
    k3 = kpi('Confirmed before the call', f"{cT['confirmed']}/{cT['strats']}", delta(PC(cT['confirmed'], cT['strats']), PC(cP['confirmed'], cP['strats']), fmt=lambda v: f'{v}%', pts=True), 'color:var(--amb)')
    slides.append(slide('Confirmations', 'Activity · confirmation calls', meta['conf_h'], meta['conf_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr"><div class="col" style="gap:14px"><div class="grid g3">{k1}{k2}{k3}</div>{chart('cConf', 'Strats to confirm, called, and confirmed')}</div><div class="glass card">{bl(meta['conf_bullets'])}</div></div>''',
        'Source: GHL dialer log and the scorecard pre-call confirmation record. Strats = valid Strats (invalid out) with a meeting date in the week. A confirmation call = any outbound dial to that lead after it booked and before the meeting. Confirmed = the lead was marked confirmed before the call (Strat 1 stage or box).',
        [f"{cT['never']} Strats never got a call before the meeting (last week {cP['never']}).", f"{cT['conf_unknown']} Strats this week have no pre-call record, so confirmed is a floor (last week {cP['conf_unknown']}).", 'The 12-hour rule: a call not confirmed 12 hours before is rebooked.']))

    # 7 scope timing
    gT, gP = buckets(T['scope_gaps_h']), buckets(P['scope_gaps_h'])
    CH['cGap'] = {'fmt': 'n', 'labels': [b[0] for b in gT], 'ds': [{'label': f"This week ({nsc} Scopes)", 'data': [b[1] for b in gT], 'color': 'vio'}, {'label': f"Last week ({len(P['scope_gaps_h'])} Scopes)", 'data': [b[1] for b in gP], 'color': 'gry'}]}
    slides.append(slide('Scope timing', 'Funnel · Scope timing standard', meta['gap_h'], meta['gap_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cGap', 'How far out the Scope was booked (Strat start → Scope start)')}<div class="glass card">{bl(meta['gap_bullets'])}</div></div>''',
        SRC + ' First non-invalid Scope per lead booked from 1 hour before the Strat. Standard: 24–48 h after the Strat (Jake, 5 Dec 2026; same as the handbook).',
        [f"{inwin_n} of {nsc} inside 24–48 h this week; {P['scope_in_window']} of {len(P['scope_gaps_h'])} last week.", f"{QT['held'] - QT['scope']} held Strats had no Scope booked on the call (last week {QP['held'] - QP['scope']})."]))

    # 8 scopes + alignments held
    sT, sP, aT, aP = T['scope'], P['scope'], T['align'], P['align']
    CH['cHeld'] = {'fmt': 'n', 'stacked': True, 'labels': ['Scopes · this week', 'Scopes · last week', 'Alignments · this week', 'Alignments · last week'],
                   'ds': [{'label': 'Held', 'data': [sT['held'], sP['held'], aT['held'], aP['held']], 'color': 'grn'}, {'label': 'No-show', 'data': [sT['noshow'], sP['noshow'], aT['noshow'], aP['noshow']], 'color': 'red'},
                          {'label': 'Cancelled', 'data': [sT['cancelled'], sP['cancelled'], aT['cancelled'], aP['cancelled']], 'color': 'amb'}]}
    slides.append(slide('Scopes & Alignments', 'Funnel · Scopes and Alignments', meta['held_h'], meta['held_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cHeld', 'Scopes and Alignments due, by outcome')}<div class="glass card">{bl(meta['held_bullets'])}</div></div>''',
        SRC + ' Scope and Alignment calendars by meeting date. Scopes booked = Scope appointments created in the week (not invalid); Scopes held = outcome showed.',
        [f"Scopes booked {T['scope_booked']} (last week {P['scope_booked']}); Alignments booked {T['align_booked']} (last week {P['align_booked']}).", 'Jake runs Scopes and Alignments.']))

    # 9 cash
    CH['cCash'] = {'fmt': '$', 'legend': False, 'labels': [meta['prior_short'], meta['this_short']], 'ds': [{'label': 'Net-new cash', 'data': [cashP, cashT], 'color': 'grn'}]}
    slides.append(slide('Cash', 'The number · cash collected', meta['cash_h'], meta['cash_sub'],
        f'''<div class="grid g2 fill" style="grid-template-columns:1.1fr 1fr">{chart('cCash', 'Net-new client cash by paid date')}<div class="glass card">{bl(meta['cash_bullets'])}</div></div>''',
        'Source: GHL payments and invoices (read-only), the paid ledger and Gmail payment receipts, by paid date in New York time. Net-new client payments only. Partial payments count in the month paid. Repeat clients and low-ticket funnel orders are excluded.',
        ['One net-new payment in the two weeks: the second half of a deal whose first half landed in November.', 'One repeat-client payment (not counted) landed the same day.']))

    # 10 per rep
    c = lambda txt, prev='': f'<td>{txt}<span class="hint" style="color:var(--mut)"> {prev}</span></td>'
    sbr, sbrp = T['strat_by_rep'], P['strat_by_rep']; qbr, qbrp = T['qualified_by_rep'], P['qualified_by_rep']; cbr, cbrp = T['confirm_by_rep'], P['confirm_by_rep']
    jh, jhp = T['jabron_sets_held'], P['jabron_sets_held']
    two = ('Rian', 'Saloumeh'); nd = lambda t: f'<td class="nd">{t}</td>'
    rows = [('Dials (weekly floor)', [c(f"<b>{dials(T, r)}</b> / {FLOOR[r]}", f"({dials(P, r)})") for r in reps]),
            ('Connects (60 s+)', [c(f"<b>{conn(T, r)}</b>", f"({conn(P, r)})") for r in reps]),
            ('Sets booked (by booking date)', [c(f"<b>{T['sets'][r]}</b>", f"({P['sets'][r]})") for r in reps]),
            ('Strats on their calendar', [c(f"<b>{sbr[r]['booked']}</b>", f"({sbrp[r]['booked']})") for r in two] + [nd('setter')]),
            ('Strats held', [c(f"<b>{sbr[r]['showed']}</b>", f"({sbrp[r]['showed']})") for r in two] + [nd('setter')]),
            ('Real show rate', [c(f"<b>{sbr[r]['real']}%</b> {sbr[r]['showed']}/{sbr[r]['den']}", f"({sbrp[r]['real']}%)") for r in two] + [c(f"<b>{jh['real']}%</b> {jh['showed']}/{jh['den']} of his sets", f"({jhp['real']}%)")]),
            ('Raw show rate', [c(f"<b>{sbr[r]['raw']}%</b>", f"({sbrp[r]['raw']}%)") for r in two] + [c(f"<b>{jh['raw']}%</b>", f"({jhp['raw']}%)")]),
            ('Qualified (of held)', [c(f"<b>{qbr[r]['qual']}</b> of {qbr[r]['held']}", f"({qbrp[r]['qual']} of {qbrp[r]['held']})") for r in two] + [nd('—')]),
            ('Scope booked on the Strat', [c(f"<b>{qbr[r]['scope']}</b> of {qbr[r]['held']}", f"({qbrp[r]['scope']} of {qbrp[r]['held']})") for r in two] + [nd('—')]),
            ('Confirmation calls made', [c(f"<b>{cbr[r]['calls_made']}</b>", f"({cbrp[r]['calls_made']})") for r in two] + [nd('—')]),
            ('Strats confirmed before the call', [c(f"<b>{cbr[r]['confirmed']}</b> of {cbr[r]['strats']}", f"({cbrp[r]['confirmed']} of {cbrp[r]['strats']})") for r in two] + [nd('—')])]
    tb = '<table class="tb"><tr><th></th>' + ''.join(f'<th>{r}</th>' for r in reps) + '</tr>' + ''.join(f'<tr><td>{n}</td>{"".join(v)}</tr>' for n, v in rows) + '</table>'
    slides.append(slide('Per rep', 'Each rep', meta['reps_h'], 'The grey number is last week. Jake is the only closer and is not on this table.',
        f'<div class="glass card fill" style="display:flex;flex-direction:column;justify-content:center">{tb}</div>',
        SRC + ' Rian and Saloumeh take Strats; Jabron is the setter (his show rate = Strats he booked that met in the week). Confirmation calls are dials to a lead before its Strat, by anyone.',
        ['Read across a row to compare; Scopes, Alignments and cash belong to Jake as closer.']))

    # 11 gaps
    gp = ''.join(f'<div class="glass card flag a"><b>{E(t)}</b><p>{E(p)}</p></div>' for t, p in meta['gaps'])
    slides.append(slide('Data gaps', "What is partial, and how it was counted", meta['gaps_h'], 'Each gap is labelled wherever it touches a number in this deck.',
        f'<div class="grid g3 gaps fill" style="align-content:start">{gp}</div>',
        'Built with compute.py; verify.py recounts every number from the raw GHL pulls with a second script before publishing. Past decks: /archive/.',
        ['The biggest caveats: confirmation flags are a floor, and the dial counts are not comparable with older decks.']))

    css = A('base.css') + A('presenter.css') + A('deck.css') + '''
.tb td{font-size:clamp(13px,1.05vw,16px)}.tb th{font-size:12px}.tb td b{color:#fff}
.hint{font-size:.85em}'''
    js = A('sales.js').replace('__CH__', json.dumps({'charts': CH}))
    doc = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Aletto · Sales status · {E(WK)}</title><meta name="robots" content="noindex"><link rel="icon" href="{logo}">
<style>{css}</style></head><body><div class="prog" id="prog"></div><div class="deck">{chr(10).join(slides)}</div>
<div class="notes glass" id="notes"><h4>Speaker notes</h4><div id="notesBody"></div></div>
<div class="nav"><button class="nbtn" id="nbtn" title="Speaker notes (N)">Notes</button><button id="prev" aria-label="Previous">‹</button><span id="pg"></span><button id="next" aria-label="Next">›</button></div>
<script>{A('chart.min.js')}</script><script>{js}</script></body></html>'''
    out = os.path.join(R, date); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'index.html'), 'w').write(doc)
    print('built', date, len(slides), 'slides', len(doc) // 1024, 'KB')


if __name__ == '__main__':
    build(sys.argv[1])
