#!/usr/bin/env python3
"""Build the Aletto weekly SALES deck (same system as /workspace/aletto-tof-weekly).

  python3 build.py weeks/2026-12-04     # builds /2026-12-04/index.html, root index.html (latest) and /archive/
  python3 build.py --all

weeks/<Friday>/data.json = numbers only (extract.py). weeks/<Friday>/story.json = the words (headlines, bullets, keep/stop/start, moves, gaps).
PUBLIC site: no lead names, emails, phones or companies anywhere. Rep first names only.
"""
import base64, glob, html, json, os, sys

R = os.path.dirname(os.path.abspath(__file__))
A = lambda p: open(os.path.join(R, 'assets', p)).read()
E = html.escape
M = lambda v: '—' if v is None else '$' + format(round(v), ',')
PC = lambda n, d: round(100 * n / d) if d else None


def chg(a, b):
    if not b: return 'new' if a else '±0'
    p = round((a - b) / b * 100)
    return ('+' if p > 0 else '') + str(p) + '%'


def delta(a, b, good='up', fmt=str, label='last week', pts=False):
    if b is None: return ''
    if a == b: cls, arr = 'fl0', '→'
    else:
        up = a > b
        cls = ('up' if up == (good == 'up') else 'dn') if good != 'none' else 'fl0'
        arr = '▲' if up else '▼'
    ch = (('+' if a - b > 0 else '') + str(a - b) + ' pts') if pts else chg(a, b)
    return f'<div class="deltas"><span class="{cls}">{arr} {ch if a != b else ""}</span><span>{label} {fmt(b)}</span></div>'


def build(wdir):
    D = json.load(open(os.path.join(wdir, 'data.json')))
    S = json.load(open(os.path.join(wdir, 'story.json')))
    date = S['date']
    logo = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(R, 'assets/aletto_white.png'), 'rb').read()).decode()
    N = [0]; CH = {}

    def top(k):
        N[0] += 1
        return f'<div class="top"><span class="kicker">{N[0]:02d} · {k}</span><img src="{logo}" alt="Aletto"></div>'

    def notes(*li): return '<aside class="sn"><ul>' + ''.join(f'<li>{x}</li>' for x in li) + '</ul></aside>'

    def kpi(label, val, d='', color=''):
        return f'<div class="glass card kpi"><div class="lbl">{label}</div><div class="v" style="{color}">{val}</div>{d}</div>'

    def bl(items): return '<ul class="clean">' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>'

    def chart(cid, title, spec, h=''):
        if spec: CH[cid] = spec
        return f'<div class="glass card col fill"{h}><div class="lbl">{title}</div><div class="chart"><canvas id="{cid}"></canvas></div></div>'

    def slide(title, kick, h, sub, body, src, nts):
        return f'''<section class="slide" data-title="{E(title)}">{top(kick)}
<h2>{h}</h2><p class="sub">{sub}</p>
{body}
<div class="src">{src}</div>
{notes(*nts)}</section>'''

    F, FT, FP = D['funnel'], D['funnel']['this'], D['funnel']['prior']
    Nn = D['number']; dl = D['dials']; reps = ['Rian', 'Saloumeh', 'Jabron']
    pr = lambda a, b: f'{a}% ({b}%)'
    SRC_GHL = f"Source: GHL calendars, deals, invoices and dialer (read-only), pulled {D['meta']['ghl_pulled']} Madrid; calls pulled {D['meta']['calls_pulled']} Madrid. Week = Fri–Thu, New York days."
    slides = []

    # 1 title
    slides.append(f'''<section class="slide" data-title="Title">{top('Sales weekly · ' + S['title_date'])}
<div class="title-wrap"><div class="kicker" style="color:var(--blu)">Friday sales pack</div>
<h1>Sales weekly<span class="dot">.</span><br>{E(S['week_label'])}</h1>
<p class="sub" style="max-width:900px">The number, the funnel step by step, activity, each rep, call quality, pipeline and the moves waiting on Jake's go, compared with {E(S['prior_label'])}. Numbers only: no prospect names on this page.</p>
<div><span class="chip">← → or swipe to move</span><span class="chip">N for speaker notes</span><span class="chip">Hover any chart for exact numbers</span><span class="chip"><a href="../archive/" style="color:inherit">Past weeks →</a></span></div></div>
<div class="src">{SRC_GHL} Fathom recordings and the Cook &amp; clean read from the portal. Built {D['meta']['built']} Madrid, read-only.</div>
{notes('Same Fri–Thu New York week as the scorecard and the marketing deck.', 'Every number is recounted from the raw GHL pulls by verify.py before publishing.')}</section>''')

    # 2 verdict
    k = ''.join([
        kpi('Net new closed (1 Nov–31 Dec)', M(Nn['closed']), f'<div class="deltas"><span class="fl0">{Nn["pct"]}% of {M(Nn["goal"])}</span><span>gap {M(Nn["gap"])}</span></div>'),
        kpi('December closed', M(Nn['dec_closed']), f'<div class="deltas"><span class="dn">{Nn["dec_units"]} of {Nn["dec_quota"]} deals</span><span>target {M(Nn["dec_target"])}</span></div>', 'color:#ff6b6b'),
        kpi('Strats booked', FT['booked'], delta(FT['booked'], FP['booked'])),
        kpi('Show rate', f"{FT['rate']}%", delta(FT['rate'], FP['rate'], fmt=lambda v: f'{v}%', pts=True), 'color:#ff6b6b'),
        kpi('Strat 1 Offer Rate (80–85%)', '0 / 0 DM' if D.get('blueprint') else FT['scope_held'], '<div class="deltas"><span class="fl0">0 recorded DM-present Strats</span><span>2 unrecorded</span></div>' if D.get('blueprint') else delta(FT['scope_held'], FP['scope_held']), 'color:var(--amb)'),
        kpi('Blueprint Close Rate (40–50%)', '0 / 0 Strat' if D.get('blueprint') else FT['align_held'], '<div class="deltas"><span class="up">1 Align close ($5,150)</span><span>pivot 22 Dec</span></div>' if D.get('blueprint') else delta(FT['align_held'], FP['align_held'])),
        kpi('Rep dials', f"{sum(dl[r]['dials'] for r in reps):,}", delta(sum(dl[r]['dials'] for r in reps), sum(dl[r]['prior_dials'] for r in reps), fmt=lambda v: f'{v:,}')),
        kpi('Sets booked by reps', sum(D['sets'][r]['this'] for r in reps), delta(sum(D['sets'][r]['this'] for r in reps), sum(D['sets'][r]['prior'] for r in reps), fmt=lambda v: f'{v} · target 36')),
    ])
    fl = ''.join(f'<div class="glass card flag {c}"><b>{t}</b><p>{p}</p></div>' for c, t, p in S['verdict_flags'])
    slides.append(f'''<section class="slide" data-title="The week">{top('The week in one slide')}
<h2>{S['verdict_h']}</h2><p class="sub">{S['verdict_sub']}</p>
<div class="col fill" style="justify-content:center;gap:18px"><div class="grid g4 big4">{k}</div><div class="grid g3">{fl}</div></div>
<div class="src">{SRC_GHL} Net new closed from the paid ledger (GHL payments, read-only). Last week is restated from today's read.</div>
{notes('Lead with the number: $288,103 to go, about $72k a week.', 'The week was a show-rate problem, not an activity problem: dials and connects were up.')}</section>''')

    # 3 cash
    paid, inv = Nn['closed'], Nn['open_invoices_total']
    CH['cGoal'] = {'horiz': True, 'stacked': True, 'fmt': '$', 'labels': ['$320k goal (Nov–Dec)', 'December ($160k)'],
                   'ds': [{'label': 'Paid', 'data': [paid, Nn['dec_closed']], 'color': 'grn'},
                          {'label': 'Invoiced, unpaid', 'data': [inv, inv], 'color': 'amb'},
                          {'label': 'Still to find', 'data': [Nn['goal'] - paid - inv, Nn['dec_target'] - Nn['dec_closed'] - inv], 'color': 'gry'}]}
    CH['cCashW'] = {'fmt': '$', 'legend': False, 'labels': [w[0] for w in D['cash_weeks']], 'ds': [{'label': 'Net new cash', 'data': [w[1] for w in D['cash_weeks']], 'color': 'grn'}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.25fr 1fr"><div class="col" style="gap:16px">
<div class="glass card col" style="height:46%"><div class="lbl">Goal: paid vs invoiced vs still to find</div><div class="chart"><canvas id="cGoal"></canvas></div></div>
<div class="glass card col fill"><div class="lbl">Net new cash by week (paid date)</div><div class="chart"><canvas id="cCashW"></canvas></div></div></div>
<div class="glass card">{bl(S['cash_bullets'])}</div></div>'''
    slides.append(slide('Cash', 'The number · cash and closes', S['cash_h'], S['cash_sub'], body,
                        'Source: paid ledger (GHL payments and invoices, read-only). The December bar counts the same ' + M(Nn['open_invoices_total']) + ' invoiced, if it pays in December. A deal = one net-new paying client.',
                        ['If the 3 invoices pay, we are at $86,897, 27% of the goal.', 'One invoice says the money lands the first week of January, so it may slip.']))

    # 4 funnel
    steps = [('Strats booked', FT['booked'], FP['booked'], ''), ('Strats held', FT['showed'], FP['showed'], f"{FT['rate']}% show rate (last week {FP['rate']}%)"),
             ('Scope booked on the Strat', FT['scope_on_strat'], FP['scope_on_strat'], f"{PC(FT['scope_on_strat'], FT['showed'])}% of shows (last week {PC(FP['scope_on_strat'], FP['showed'])}%), target 80%"),
             ('Scopes held', FT['scope_held'], FP['scope_held'], f"{FT['scope_held']} of {FT['scope_due']} due (last week {FP['scope_held']} of {FP['scope_due']})"),
             ('Alignments held', FT['align_held'], FP['align_held'], f"{FT['align_held']} of {FT['align_due']} due (last week {FP['align_held']} of {FP['align_due']})"),
             ('Closes (paid)', FT['closes'], FP['closes'], f"{M(FT['cash'])} (last week {M(FP['cash'])})")]
    mx = max(s[1] for s in steps) or 1
    cols = ['rgba(96,165,250,.55)', 'rgba(96,165,250,.45)', 'rgba(167,139,250,.5)', 'rgba(251,191,36,.45)', 'rgba(52,211,153,.45)', 'rgba(52,211,153,.6)']
    fr = ''.join(f'<div class="frow"><div class="bx" style="width:{max(30, int(100 * (v / mx) ** .5 * 0.62))}%;background:{cols[i]}"><span>{n}</span>{v}</div><div class="cv"><b>{v} ({p})</b>{t}</div></div>' for i, (n, v, p, t) in enumerate(steps))
    CH['cFun'] = {'fmt': 'n', 'labels': [s[0].replace(' on the Strat', '') for s in steps], 'ds': [{'label': 'This week', 'data': [s[1] for s in steps], 'color': 'blu'}, {'label': 'Last week', 'data': [s[2] for s in steps], 'color': 'gry'}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.15fr 1fr"><div class="glass card col" style="justify-content:center">{fr}</div>
<div class="col" style="gap:14px"><div class="glass card col fill"><div class="lbl">Each step, this week vs last week</div><div class="chart"><canvas id="cFun"></canvas></div></div><div class="glass card" style="padding:10px 18px">{bl(S['funnel_bullets'])}</div></div></div>'''
    slides.append(slide('Funnel', 'Funnel · step by step', S['funnel_h'], S['funnel_sub'], body,
                        SRC_GHL + ' Strat = 🔥 SDR + main strategy calendars (and bot/extended). Show rate = showed ÷ (showed + no-show + cancelled). 1 Strat still had no outcome logged.',
                        ['Steps are counted by meeting date this week, not as one cohort: a Scope held this week can come from last week\'s Strat.']))

    # 5 show rate by source
    ss = D['show_src']
    CH['cShow'] = {'fmt': '%', 'max': 100, 'zero': True, 'labels': [r[0] for r in ss] + ['All Strats'],
                   'ds': [{'label': 'This week', 'data': [PC(r[1], r[2]) for r in ss] + [FT['rate']], 'tips': [f'{r[1]} of {r[2]}' for r in ss] + [f"{FT['showed']} of {FT['den']}"], 'color': 'blu'},
                          {'label': 'Last week (as published)', 'data': [PC(r[3], r[4]) for r in ss] + [PC(*F['prior_published_show'])], 'tips': [f'{r[3]} of {r[4]}' for r in ss] + ['{} of {}'.format(*F['prior_published_show'])], 'color': 'gry'}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cShow', 'Show rate by who booked the Strat', {})}<div class="glass card">{bl(S['show_bullets'])}</div></div>'''
    slides.append(slide('Show rate', 'Funnel · show rate', S['show_h'], S['show_sub'], body, SRC_GHL + ' Confirmed = reached on a call before the meeting (scorecard rule).',
                        ['The source split shows the fix: link bookings show; rep-set ones need a confirmation call.']))

    # 6 scope on the strat timing
    sg = D['scope_gap']
    CH['cGap'] = {'fmt': 'n', 'labels': [b[0] for b in sg['this']],
                  'ds': [{'label': f"This week ({sg['n_this']} Scopes)", 'data': [b[1] for b in sg['this']], 'color': 'vio'}, {'label': f"Last week ({sg['n_prior']} Scopes)", 'data': [b[1] for b in sg['prior']], 'color': 'gry'}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cGap', 'How far out the Scope was booked (Strat start → Scope start)', {})}<div class="glass card">{bl(S['scope_bullets'])}</div></div>'''
    slides.append(slide('Scope on the Strat', 'Funnel · BAMFAM on the Strat', S['scope_h'], S['scope_sub'], body, SRC_GHL + ' Scope calendar 🎉 Scope Call; first non-invalid Scope per contact booked from 1 hour before the Strat.',
                        ['Book the Scope 24–48 hours after the Strat (Jake, 5 Dec; same as the handbook).']))

    # 7 scopes held + alignments
    CH['cHeld'] = {'fmt': 'n', 'stacked': True, 'labels': ['Scopes · this week', 'Scopes · last week', 'Alignments · this week', 'Alignments · last week'],
                   'ds': [{'label': 'Held', 'data': [FT['scope_held'], FP['scope_held'], FT['align_held'], FP['align_held']], 'color': 'grn'},
                          {'label': 'No-show', 'data': [FT['scope_noshow'], FP['scope_noshow'], FT['align_noshow'], FP['align_noshow']], 'color': 'red'},
                          {'label': 'Cancelled', 'data': [FT['scope_cancelled'], FP['scope_cancelled'], FT['align_cancelled'], FP['align_cancelled']], 'color': 'amb'}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cHeld', 'Scopes and Alignments due, by outcome', {})}<div class="glass card">{bl(S['held_bullets'])}</div></div>'''
    slides.append(slide('Scopes & Alignments', 'Funnel · Scopes and Alignments', S['held_h'], S['held_sub'], body, SRC_GHL + ' Scope and Alignment calendars, by meeting date.',
                        ['Scope cancels were the bigger loss (3), not no-shows (1).']))

    # 8 dials
    CH['cDials'] = {'fmt': 'n', 'labels': reps,
                    'ds': [{'label': 'This week', 'data': [dl[r]['dials'] for r in reps], 'tips': [f"{dl[r]['connects']} connects" for r in reps], 'color': 'blu'},
                           {'label': 'Last week', 'data': [dl[r]['prior_dials'] for r in reps], 'tips': [f"{dl[r]['prior_connects']} connects" for r in reps], 'color': 'gry'},
                           {'label': 'Weekly floor', 'type': 'line', 'data': [D['dial_floor'][r] for r in reps], 'color': 'red', 'marker': True}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cDials', 'Outbound dials per rep vs weekly floor', {})}<div class="glass card">{bl(S['dials_bullets'])}</div></div>'''
    slides.append(slide('Dials', 'Activity · dials and connects', S['dials_h'], S['dials_sub'], body, 'Source: GHL dialer call logs (read-only), outbound only, by user. Floors: setter 500 a week (100 a day), Strat takers 150 a week (30 a day).',
                        ['Jake made 4 dials this week; he is not on the rep rows.']))

    # 9 speed to lead + net-new
    st = D['stl']
    CH['cStl'] = {'fmt': 'n', 'stacked': True, 'horiz': True, 'labels': ['This week', 'Last week'],
                  'ds': [{'label': 'First call inside 5 min', 'data': [st['within'], st['prior_within']], 'tips': [f"{st['pct']}%", f"{st['prior_pct']}%"], 'color': 'grn'},
                         {'label': 'First call after 5 min', 'data': [st['late'], st['prior_late']], 'color': 'amb'},
                         {'label': 'Never called', 'data': [st['never'], st['prior_never']], 'color': 'red'}]}
    nn = D['netnew']
    k2 = kpi('Net-new book rate', f"{nn['pct']}%", f'<div class="deltas"><span class="dn">{nn["booked"]} of {nn["connects"]} · target {nn["target"]}%</span><span>last week {nn["prior_pct"]}% ({nn["prior_booked"]} of {nn["prior_connects"]})</span></div>', 'color:#ff6b6b')
    k1 = kpi('Called inside 5 min', f"{st['pct']}%", f'<div class="deltas"><span class="up">{st["within"]} of {st["judged"]}</span><span>last week {st["prior_pct"]}% ({st["prior_within"]} of {st["prior_judged"]})</span></div>', 'color:var(--grn)')
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr"><div class="col" style="gap:14px"><div class="grid g2">{k1}{k2}</div>{chart('cStl', 'New leads with a phone, by speed of first call', {})}</div><div class="glass card">{bl(S['stl_bullets'])}</div></div>'''
    slides.append(slide('Speed to lead', 'Activity · speed to lead and net-new booking', S['stl_h'], S['stl_sub'], body, 'Source: GHL contacts by date added and GHL dialer logs (read-only). Test contacts left out.',
                        ['Speed is fixed; the gap is the ask on the call: two times, every net-new connect.']))

    # 10 sets
    CH['cSets'] = {'fmt': 'n', 'zero': True, 'max': 14, 'labels': reps,
                   'ds': [{'label': 'This week', 'data': [D['sets'][r]['this'] for r in reps], 'color': 'vio'}, {'label': 'Last week', 'data': [D['sets'][r]['prior'] for r in reps], 'color': 'gry'},
                          {'label': 'Target (12 a week)', 'type': 'line', 'data': [D['sets_target']] * 3, 'color': 'red', 'marker': True}]}
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cSets', 'Sets booked per rep vs the 12-a-week target', {})}<div class="glass card">{bl(S['sets_bullets'])}</div></div>'''
    slides.append(slide('Sets vs 12', 'Activity · sets vs target', S['sets_h'], S['sets_sub'], body, 'Source: GHL Strat calendars (read-only): who created the booking, by booking date. Last week recounted the same way from today\'s read.',
                        ['12 sets a week per apprentice is Jake\'s target (4 Dec).']))

    # 11 per rep table
    ck, ckp = D['cook']['this'], D['cook']['prior']
    sr, srp, dv = D['show_by_rep'], D['show_by_rep_prior'], D['deliv']
    js = D['jabron_sets_held']; rm = D['rec_missing']['by_rep']
    c = lambda txt, prev='': f'<td>{txt}<span class="hint" style="color:var(--mut)"> {prev}</span></td>'
    bp = D.get('blueprint', {}).get('by_rep', {})
    fpct = lambda v: f"{v}%" if v is not None else "—"
    jcol = lambda txt: f'<td style="border-left:1px solid rgba(255,255,255,.16);opacity:.9">{txt}</td>'
    rows = [
        ('Dials (weekly floor)', [c(f"<b>{dl[r]['dials']}</b> / {D['dial_floor'][r]}", f"({dl[r]['prior_dials']})") for r in reps] + [jcol('<b>3</b> <span class="hint" style="color:var(--mut)">(owner)</span>')]),
        ('Connects (60 s+)', [c(f"<b>{dl[r]['connects']}</b>", f"({dl[r]['prior_connects']})") for r in reps] + [jcol('<b>0</b>')]),
        ('Sets booked (target 12)', [c(f"<b>{D['sets'][r]['this']}</b>", f"({D['sets'][r]['prior']})") for r in reps] + [jcol(f"<b>{D['sets_other'].get('jake', 0)}</b>")]),
        ('Net-new connects → booked', [c(f"<b>{dl[r]['nn_booked']} of {dl[r]['nn_connects']}</b>", f"({dl[r]['prior_nn_booked']} of {dl[r]['prior_nn_connects']})") for r in reps] + [jcol('<span class="nd">—</span>')]),
        ('Strats on their calendar', [c(f"<b>{sr[r]['booked']}</b>", f"({srp[r]['booked']})") for r in ('Rian', 'Saloumeh')] + ['<td class="nd">setter</td>', jcol('<b>0</b>')]),
        ('Show rate', [c(f"<b>{PC(sr[r]['showed'], sr[r]['den'])}%</b> {sr[r]['showed']}/{sr[r]['den']}", f"({PC(srp[r]['showed'], srp[r]['den'])}%)") for r in ('Rian', 'Saloumeh')] + [c(f"<b>{PC(*js['this'])}%</b> {js['this'][0]}/{js['this'][1]} of his sets", f"({PC(*js['prior'])}%)"), jcol('<span class="nd">—</span>')]),
        ('Strat 1 Offer Rate (80–85%)', [c(f"<b>0 / 0</b> DM", f"({bp.get(r, {}).get('unrecorded', 0)} unrec)" if r == 'Rian' else "(DM absent)") for r in ('Rian', 'Saloumeh')] + ['<td class="nd">—</td>', jcol('<b>0 / 0</b> <span class="hint" style="color:var(--mut)">(0 Strats)</span>')]),
        ('Blueprint Close Rate (40–50%)', [c('<b>0 / 0</b> DM', '(0 closes)') for r in ('Rian', 'Saloumeh')] + ['<td class="nd">—</td>', jcol('<b>0 / 0</b> Strat · <b>1 Align</b> ($5,150)')]),
        ('Scope fallback (DM-absent)', [c(f"<b>{dv[r]['booked']} of {dv[r]['shows']}</b>", f"({dv[r]['prior_booked']} of {dv[r]['prior_shows']})") for r in ('Rian', 'Saloumeh')] + ['<td class="nd">—</td>', jcol('<span class="nd">0</span>')]),
        ('Cook &amp; clean', [c(f"<b>{fpct(ck[r]['pct'])}</b>", f"({fpct(ckp[r]['pct'])})") for r in ('Rian', 'Saloumeh')] + ['<td class="nd">dialer only</td>', jcol(f"<b>{fpct(ck['Jake']['pct'])}</b> <span class=\"hint\" style=\"color:var(--mut)\">({fpct(ckp['Jake']['pct'])})</span>")]),
        ('Held calls missing in Fathom', [c(f"<b>{rm.get(r, 0)}</b>") for r in ('Rian', 'Saloumeh')] + ['<td class="nd">not recorded</td>', jcol(f"<b>{rm.get('Jake', 0)}</b>")]),
    ]
    tb = '<table class="tb"><tr><th></th>' + ''.join(f'<th>{r}</th>' for r in reps) + '<th style="border-left:1px solid rgba(255,255,255,.16)">Jake (Owner)</th></tr>' + ''.join(f'<tr><td>{n}</td>{"".join(v)}</tr>' for n, v in rows) + '</table>'
    body = f'<div class="glass card fill" style="display:flex;flex-direction:column;justify-content:center">{tb}</div>'
    slides.append(slide('Per rep', 'Each rep', S['reps_h'], S['reps_sub'], body, SRC_GHL + ' Rian: Strat taker. Saloumeh: Strat taker. Jabron: setter (show rate = his sets that met on the 🔥 SDR calendar this week).',
                        ['Read across a row to compare; the grey number is last week.']))

    # 12 cook & clean
    who = [('Rian', 'Rian'), ('Saloumeh', 'Saloumeh'), ("Jake's Scopes", 'Jake'), ('Team', '_team')]
    CH['cCook'] = {'fmt': '%', 'max': 100, 'labels': [w[0] for w in who],
                   'ds': [{'label': 'This week', 'data': [ck[k]['pct'] for _, k in who], 'tips': [f"{ck[k]['done']} of {ck[k]['items']} items, {ck[k]['calls']} calls" for _, k in who], 'color': 'grn'},
                          {'label': 'Last week', 'data': [ckp[k]['pct'] for _, k in who], 'tips': [f"{ckp[k]['done']} of {ckp[k]['items']} items, {ckp[k]['calls']} calls" for _, k in who], 'color': 'gry'}]}
    t_, p_ = ck['_team'], ckp['_team']
    k1 = kpi('No Fathom recording', t_['no_rec'], delta(t_['no_rec'], p_['no_rec'], 'down'), 'color:var(--grn)')
    k2 = kpi('No BAMFAM', t_['no_bamfam'], delta(t_['no_bamfam'], p_['no_bamfam'], 'down'), 'color:var(--amb)')
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.3fr 1fr">{chart('cCook', 'Cook &amp; clean: share of required GHL fields done after the call', {})}<div class="col" style="gap:14px"><div class="grid g2">{k1}{k2}</div><div class="glass card fill">{bl(S['cook_bullets'])}</div></div></div>'''
    slides.append(slide('Cook & clean', 'Call quality · cook & clean, Fathom, BAMFAM', S['cook_h'], S['cook_sub'], body,
                      f"Source: portal Cook &amp; clean data (GHL fields + Fathom matches, read-only), generated {D['cook']['generated'][:10]}. Fathom count: scorecard check of {D['cook']['rec_held']} held Strats, Scopes and Alignments.",
                        ['Rows are calls held in the week (Strats showed, Scopes held).']))

    # 13 winners & losers
    W = S['wl']
    def wcol(title, cls, items):
        return f'<div class="glass card flag {cls}"><b style="font-size:20px;margin-bottom:10px">{title}</b><div class="cr">' + ''.join(f'<div class="it"><div class="nm">{E(n)}</div><p>{E(t)}</p></div>' for n, t in items) + '</div></div>'
    body = f'<div class="grid g3 fill" style="align-content:start">{wcol("Keep", "g", W["keep"])}{wcol("Stop", "r", W["stop"])}{wcol("Start", "a", W["start"])}</div>'
    slides.append(slide('Winners & losers', 'Winners and losers · keep, stop, start', S['wl_h'], 'Standouts well above or below KPI this week, by name, with the one thing to keep, stop or start.', body,
                        'Source: the numbers on slides 3–12.', ['Each line is tied to a number on an earlier slide.']))

    # 14 pipeline + December
    pp = {s: (n, v) for s, n, v in D['pipe_prior']}
    CH['cPipe'] = {'fmt': 'k', 'horiz': True, 'labels': [s for s, _, _ in D['pipe']],
                   'ds': [{'label': 'This Friday', 'data': [v for _, _, v in D['pipe']], 'tips': [f'{n} deals' for _, n, _ in D['pipe']], 'color': 'blu'},
                          {'label': 'Last Friday', 'data': [pp.get(s, (0, 0))[1] for s, _, _ in D['pipe']], 'tips': [f'{pp.get(s, (0, 0))[0]} deals' for s, _, _ in D['pipe']], 'color': 'gry'}]}
    dc = D['dec']
    drow = lambda lab, amt, n, col: f'<tr><td><b style="color:{col}">{lab}</b></td><td>{n}</td><td><b>{M(amt)}</b></td></tr>'
    stg = lambda conf: ', '.join(sorted({r[1] for r in dc['by_stage'] if r[0] == conf}))
    dt = ('<table class="tb"><tr><th>December</th><th>Deals</th><th>Amount</th></tr>' + drow(f'Likely <span class="hint" style="color:var(--mut)">· {stg("Likely")}, invoiced</span>', dc['likely'], dc['n_likely'], 'var(--grn)')
          + drow(f'Possible <span class="hint" style="color:var(--mut)">· {stg("Possible")}</span>', dc['possible'], dc['n_possible'], 'var(--blu)') + drow(f'At risk <span class="hint" style="color:var(--mut)">· {stg("At risk")}</span>', dc['at_risk'], dc['n_at_risk'], 'var(--amb)')
          + drow(f'Long shot <span class="hint" style="color:var(--mut)">· {stg("Long shot")}</span>', dc['long_shot'], dc['n_long'], '#ff6b6b')
          + f'<tr><td><b>Likely + possible</b></td><td>{dc["n_likely"] + dc["n_possible"]}</td><td><b>{M(dc["likely"] + dc["possible"])}</b> of $160,000</td></tr></table>')
    body = f'''<div class="grid g2 fill" style="grid-template-columns:1.15fr 1fr">{chart('cPipe', 'Open pipeline value by stage (unweighted)', {})}<div class="col" style="gap:12px"><div class="glass card">{dt}</div><div class="glass card fill" style="padding:10px 18px">{bl(S['pipe_bullets'])}</div></div></div>'''
    slides.append(slide('Pipeline', 'Pipeline · what can close in December', S['pipe_h'], S['pipe_sub'], body,
                        'Source: GHL Sales Pipeline open deals (read-only, today vs last Friday\'s read), GHL invoices, deal notes and Fathom summaries. Amounts only; names stay in the private portal.',
                        ['Cash only counts when it is paid, so Likely means invoiced and unpaid.']))

    # 15 moves
    rc = ''.join(f'<div class="glass card rc"><div class="num">{i}</div><div><b>{E(t)}</b><p>{E(p)}</p><span class="tag pend" style="margin:8px 0 0">waiting on Jake\'s go</span></div></div>' for i, (t, p) in enumerate(S['recs'], 1))
    slides.append(slide('Moves', 'Recommended moves', S['recs_h'], 'Nothing here is changed until Jake says go: no routine, calendar or GHL change is made from this deck.',
                        f'<div class="grid g2 recs fill" style="align-content:start;grid-template-columns:1fr 1fr">{rc}</div>', 'Closer drafts; Jake decides.', ['Each move ties to a number on slides 5–14.']))

    # 16 gaps
    gp = ''.join(f'<div class="glass card flag a"><b>{E(t)}</b><p>{E(p)}</p></div>' for t, p in S['gaps'])
    slides.append(slide('Data gaps', "What we can't see yet", S['gaps_h'], 'Each gap is labelled wherever it touches a number in this deck.',
                        f'<div class="grid g3 gaps fill" style="align-content:start">{gp}</div>',
                        'Rebuilt every Friday with build.py; verify.py recounts every total from the raw GHL pulls and scans for personal data before publishing. Past weeks: /archive/.',
                        ['Biggest unlock: Meta spend back, so cost per Strat and per Scope return.']))

    css = A('base.css') + A('presenter.css') + A('deck.css') + '''
.tb td{font-size:clamp(13px,1.05vw,16px)}.tb th{font-size:12px}.tb td b{color:#fff}
.cr .it{padding:10px 0;border-bottom:1px solid rgba(255,255,255,.06)}.cr .it:last-child{border:0}
.hint{font-size:.85em}
.recs .rc:last-child{grid-column:auto}.recs .rc{padding:18px 22px}'''
    js = A('sales.js').replace('__CH__', json.dumps({'charts': CH}))
    doc = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Aletto · Sales weekly · {E(S['week_label'])}</title><meta name="robots" content="noindex"><link rel="icon" href="{logo}">
<style>{css}</style></head><body><div class="prog" id="prog"></div><div class="deck">{chr(10).join(slides)}</div>
<div class="notes glass" id="notes"><h4>Speaker notes</h4><div id="notesBody"></div></div>
<div class="nav"><button class="nbtn" id="nbtn" title="Speaker notes (N)">Notes</button><button id="prev" aria-label="Previous">‹</button><span id="pg"></span><button id="next" aria-label="Next">›</button></div>
<script>{A('chart.min.js')}</script><script>{js}</script></body></html>'''
    out = os.path.join(R, date); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'index.html'), 'w').write(doc)
    print('built', date, len(slides), 'slides', len(doc) // 1024, 'KB')
    return date, S, len(slides)


def archive(weeks):
    weeks = sorted(weeks, key=lambda w: w[0], reverse=True); latest = weeks[0][0]
    open(os.path.join(R, 'index.html'), 'w').write(open(os.path.join(R, latest, 'index.html')).read().replace('href="../archive/"', 'href="archive/"'))
    css = A('base.css') + A('presenter.css') + A('deck.css')
    rows = ''.join(f'<a class="glass card" href="../{d}/" style="display:block;color:#fff;text-decoration:none;margin-bottom:12px"><div class="lbl">{E(s["title_date"])}{" · Mon–Sun status deck" if s.get("status_deck") else " · Friday pack"}{" · latest" if d == latest else ""}</div><b style="font-size:20px">{E(s["week_label"])}</b><p class="hint" style="margin-top:6px;font-size:14px">{E(s["verdict_h"])} · {n} slides</p></a>' for d, s, n in weeks)
    os.makedirs(os.path.join(R, 'archive'), exist_ok=True)
    open(os.path.join(R, 'archive', 'index.html'), 'w').write(f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aletto · Sales weekly · archive</title><meta name="robots" content="noindex"><style>{css} html,body{{overflow:auto}}</style></head><body><div style="position:relative;z-index:1;max-width:860px;margin:0 auto;padding:6vh 20px"><div class="kicker">Aletto · Friday sales pack</div><h1 style="margin:10px 0 24px">Every week<span class="dot">.</span></h1>{rows}</div></body></html>''')
    print('archive', [w[0] for w in weeks])


def refresh_index(built=()):
    """Rebuild root index.html (latest deck) + archive from decks already on disk; builds nothing."""
    allw = []
    for w in sorted(glob.glob(os.path.join(R, 'weeks', '*'))):
        s = json.load(open(os.path.join(w, 'story.json')))
        if os.path.exists(os.path.join(R, s['date'], 'index.html')):
            n = next((b[2] for b in built if b[0] == s['date']), open(os.path.join(R, s['date'], 'index.html')).read().count('<section class="slide"'))
            allw.append((s['date'], s, n))
    for w in sorted(glob.glob(os.path.join(R, 'status-weeks', '*'))):      # Mon-Sun status decks (build_status.py): keep them in the archive and the "latest" root
        s = json.load(open(os.path.join(w, 'meta.json')))
        if os.path.exists(os.path.join(R, s['date'], 'index.html')):
            allw.append((s['date'], dict(s, status_deck=True), open(os.path.join(R, s['date'], 'index.html')).read().count('<section class="slide"')))
    archive(allw)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--index-only':
        refresh_index(); sys.exit(0)
    targets = sorted(glob.glob(os.path.join(R, 'weeks', '*'))) if (not args or args[0] == '--all') else args
    built = [build(t) for t in targets]
    refresh_index(built)
