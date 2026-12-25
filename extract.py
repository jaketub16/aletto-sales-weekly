#!/usr/bin/env python3
"""Aletto weekly SALES deck: numbers only -> weeks/<Friday>/data.json.
READ-ONLY. Sources (all already on the box, pulled read-only from GHL / Fathom):
  - /workspace/sales-site/data/weekly-<this>/concise.json  (verified concise weekly, verify_concise.py = 0 mismatches)
  - /workspace/sales-site/data/weekly-<this>/report.json    (scorecard weekly: dial funnel, speed to lead, source split, pipeline)
  - /workspace/sales-site/data/weekly-<prior>/report.json   (last week's scorecard, for the comparisons it alone has)
  - /workspace/sales-site/weekly-concise-1204/fresh/cal_*.json (GHL calendar REST pull, Fri 4 Dec; prior-week Strat/Scope/Alignment counts are RESTATED from it)
  - /workspace/portal-dashboard/blobs/salesintel.json       (Cook & clean rows; counts + rep names only)
No lead names, emails, phones or companies are written: only counts, amounts and rep first names.
  python3 extract.py --date 2026-12-04 --this 2026-11-27 2026-12-03 --prior 2026-11-20 2026-11-26
"""
import argparse, json, os, statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York')
SITE = '/workspace/sales-site/'
FRESH = SITE + 'weekly-concise-1225/fresh/'
INTEL = '/workspace/portal-dashboard/blobs/salesintel.json'
USER = {'58oGaB6I6sespnbTMRbw': 'Rian', 'NUIjMIXZ69snGtfoCSFb': 'Saloumeh', '1NB5JjUzFbrr1QMeaQkV': 'Jabron', 'IWDnWxHYwrhcmHBOUbPh': 'Jake'}
REPS = ['Rian', 'Saloumeh', 'Jabron']          # current sales reps (Jake = the only closer, kept off rep rows)
ts = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(NY)
pc = lambda n, d: round(100 * n / d) if d else None


def cal(k): return json.load(open(FRESH + f'cal_{k}.json'))['events']


def week_from_calendars(A, B):
    """Strat 1 / Scope / Alignment counts for a Fri-Thu NY week from the fresh calendar pull (same rules as verify_concise.py)."""
    S1 = {}
    for k in ('main', 'sdr', 'bot', 'extended'):
        for e in cal(k): S1[e['id']] = e
    W = [e for e in S1.values() if A <= ts(e['startTime']).date() <= B]
    c = Counter(e['appointmentStatus'] for e in W)
    byrep = defaultdict(Counter)
    for e in W: byrep[USER.get(e['assignedUserId'], 'other')][e['appointmentStatus']] += 1
    sets = defaultdict(Counter)
    for e in S1.values():
        if A <= ts(e['dateAdded']).date() <= B:
            w = USER.get((e.get('createdBy') or {}).get('userId'), 'prospect')
            sets[w]['all'] += 1; sets[w]['valid'] += e['appointmentStatus'] != 'invalid'
    scope_by = defaultdict(list)
    for e in cal('scope'): scope_by[e['contactId']].append(e)
    gaps = []
    for e in W:
        if e['appointmentStatus'] != 'showed': continue
        xs = [x for x in scope_by.get(e['contactId'], []) if ts(x['dateAdded']) >= ts(e['startTime']) - timedelta(hours=1) and x['appointmentStatus'] != 'invalid']
        if xs:
            x = min(xs, key=lambda x: x['startTime'])
            gaps.append(round((ts(x['startTime']) - ts(e['startTime'])).total_seconds() / 3600, 1))
    sc = Counter(e['appointmentStatus'] for e in cal('scope') if A <= ts(e['startTime']).date() <= B)
    al = Counter(e['appointmentStatus'] for e in cal('alignment') if A <= ts(e['startTime']).date() <= B)
    alb = sum(1 for e in cal('alignment') if A <= ts(e['dateAdded']).date() <= B and e['appointmentStatus'] != 'invalid')
    return dict(booked=len(W), status=dict(c), by_rep={k: dict(v) for k, v in byrep.items()},
                sets={k: dict(v) for k, v in sets.items()}, scope_gaps_h=sorted(gaps),
                scope=dict(due=sum(sc.values()), held=sc['showed'], noshow=sc['noshow'], cancelled=sc['cancelled']),
                align=dict(due=sum(al.values()), held=al['showed'], noshow=al['noshow'], cancelled=al['cancelled'], booked=alb))


def gap_buckets(g):
    b = [('Under 24 h', lambda h: h < 24), ('24–48 h', lambda h: 24 <= h <= 48), ('2–5 days', lambda h: 48 < h <= 120),
         ('5–7 days', lambda h: 120 < h <= 168), ('Over 7 days', lambda h: h > 168)]
    return [[n, sum(1 for h in g if f(h))] for n, f in b]


def cook(A, B):
    d = json.load(open(INTEL)); d0 = date.fromisoformat(d['d0'])
    out = defaultdict(lambda: dict(calls=0, done=0, items=0, strats=0, scopes=0, no_bamfam=0, no_rec=0))
    for r in d['rows']:
        if r[0] is None: continue
        day = d0 + timedelta(days=r[0])
        if not (A <= day <= B): continue
        for who in (r[2], '_team'):
            o = out[who]; o['calls'] += 1
            bits = [x for x in r[3] if x is not None]
            o['done'] += sum(bits); o['items'] += len(bits)
            o['strats' if r[1] == 's' else 'scopes'] += 1
            o['no_bamfam'] += (r[9] == 0); o['no_rec'] += (r[6] == 'norec')
    for k_ in ('Rian', 'Saloumeh', 'Jake', '_team'): out[k_]
    for o in out.values(): o['pct'] = pc(o['done'], o['items'])
    return {k: dict(v) for k, v in out.items()}, d['generated']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', required=True); ap.add_argument('--this', nargs=2, required=True); ap.add_argument('--prior', nargs=2, required=True)
    a = ap.parse_args()
    A, B = map(date.fromisoformat, a.this); PA, PB = map(date.fromisoformat, a.prior)
    lt, lp = f'{A}_to_{B}', f'{PA}_to_{PB}'
    C = json.load(open(SITE + f'data/weekly-{lt}/concise.json'))
    R = json.load(open(SITE + f'data/weekly-{lt}/report.json'))
    RP = json.load(open(SITE + f'data/weekly-{lp}/report.json'))
    T, P = week_from_calendars(A, B), week_from_calendars(PA, PB)
    g = C['goal']
    D = {'meta': dict(date=a.date, this=[str(A), str(B)], prior=[str(PA), str(PB)], ghl_pulled=C['meta']['pulled'], calls_pulled=C['meta']['calls_pulled'],
                      built=datetime.now(ZoneInfo('Europe/Madrid')).strftime('%a %-d %b %Y, %H:%M'))}
    # 1-2 the number + cash
    D['number'] = dict(goal=g['goal'], closed=g['closed'], deals=g['units_closed'], gap=g['gap'], pct=g['pct'], days_left=g['days_left'], per_week=g['per_week'],
                       units_needed=g['units_needed'], units_per_week=g['units_per_week'], dec_closed=g['dec_closed'], dec_target=g['dec_target'], dec_units=g['dec_units'],
                       dec_quota=g['dec_quota'], week_closed=g['week_closed'], prior_week_closed=0, last_paid=g['last_paid'],
                       open_invoices_n=len(g['open_invoices']), open_invoices_total=g['open_invoices_total'],
                       if_paid=g['closed'] + g['open_invoices_total'], if_paid_pct=pc(g['closed'] + g['open_invoices_total'], g['goal']),
                       prior_gap=RP['number']['gap'], prior_per_week=RP['number']['per_week'], prior_days_left=RP['number']['days_left'])
    # weekly cash history (net-new paid by paid date, NY) from the scorecard trend rows
    D['cash_weeks'] = [[w['label'], (w.get('closed_net_new') or {}).get('value', 0)] for w in R['trends']['weeks'][-4:]]
    D['cash_weeks'][-1][1] = g['week_closed']
    # 18 Dec: trend rows carry no cash for older weeks, so read every bar from the paid ledger (net-new, by paid date)
    import sys as _sys; _sys.path.insert(0, SITE); import paid_ledger as _PL
    for _w in D['cash_weeks']:
        _lab = _w[0]; _a, _b = _lab.split('\u2013')
        _y = B.year
        _da = datetime.strptime(f'{_a.strip()} {_y}', '%d %b %Y').date(); _db = datetime.strptime(f'{_b.strip()} {_y}', '%d %b %Y').date()
        _w[1] = round(_PL.summary(_da, _db)['net_new']['value'])
    D['number']['prior_week_closed'] = round(_PL.summary(PA, PB)['net_new']['value'])
    # 3 funnel (this = verified concise; prior = restated from today's calendar pull)
    s = C['show']; ps = P['status']
    p_show = ps.get('showed', 0); p_den = p_show + ps.get('noshow', 0) + ps.get('cancelled', 0)
    D['funnel'] = {
        'this': dict(booked=s['booked'], showed=s['showed'], noshow=s['noshow'], cancelled=s['cancelled'], invalid=s['invalid'], not_logged=s['not_logged'], den=s['den'], rate=s['rate'],
                     scope_on_strat=C['deliv']['Team']['booked'], scope_due=C['scope']['due'], scope_held=C['scope']['held'], scope_noshow=C['scope']['noshow'], scope_cancelled=C['scope']['cancelled'],
                     align_due=C['align']['due'], align_held=C['align']['held'], align_noshow=C['align']['noshow'], align_cancelled=C['align']['cancelled'], align_booked=T['align']['booked'],
                     closes=sum(1 for e in json.load(open(SITE + 'curated/paid_net_new.json'))['entries'] if e['kind'] == 'net_new' and A <= date.fromisoformat(e['paid']) <= B and 'partial' not in e.get('company', '').lower()), cash=g['week_closed']),
        'prior': dict(booked=P['booked'], showed=p_show, noshow=ps.get('noshow', 0), cancelled=ps.get('cancelled', 0), invalid=ps.get('invalid', 0), den=p_den, rate=pc(p_show, p_den),
                      scope_on_strat=RP['thruput']['Team']['booked'], scope_due=P['scope']['due'], scope_held=P['scope']['held'], scope_noshow=P['scope']['noshow'], scope_cancelled=P['scope']['cancelled'],
                      align_due=P['align']['due'], align_held=P['align']['held'], align_noshow=P['align']['noshow'], align_cancelled=P['align']['cancelled'], align_booked=P['align']['booked'],
                      closes=sum(1 for e in json.load(open(SITE + 'curated/paid_net_new.json'))['entries'] if e['kind'] == 'net_new' and PA <= date.fromisoformat(e['paid']) <= PB and 'partial' not in e.get('company', '').lower()), cash=D['number']['prior_week_closed']),
        'prior_published_show': s['prev_published_n'], 'scope_target': 80}
    D['show_trend'] = [[w['label'], pc(*w['show']), w['show'][0], w['show'][1]] for w in R['trends']['weeks'][-8:]]
    D['show_trend'][-2] = [D['show_trend'][-2][0], D['funnel']['prior']['rate'], p_show, p_den]          # restated last week
    D['show_trend'][-1] = [D['show_trend'][-1][0], s['rate'], s['showed'], s['den']]
    # show by booking source (this = concise; prior = last week's scorecard)
    xs = C['extra']['src']; ps_ = RP['source']['Team']
    D['show_src'] = [['Prospect booked (link)', xs['link']['showed'], xs['link']['den'], ps_['Prospect-booked']['sh'], ps_['Prospect-booked']['den']],
                     ['Set by another rep', xs['others']['showed'], xs['others']['den'], ps_['Set by others']['sh'], ps_['Set by others']['den']],
                     ['Self-set by the Strat taker', xs['self']['showed'], xs['self']['den'], ps_['Self-set']['sh'], ps_['Self-set']['den']]]
    D['show_conf'] = dict(conf=s['conf_show'], notconf=s['notconf_show'], prior_conf=RP['prev']['now']['conf_show'], prior_notconf=RP['prev']['now']['notconf_show'])
    D['show_by_rep'] = {k: dict(showed=v['showed'], den=v['den'], noshow=v['noshow'], booked=v['booked']) for k, v in s['by_rep'].items()}
    D['show_by_rep_prior'] = {k: dict(showed=P['by_rep'].get(k, {}).get('showed', 0), den=sum(P['by_rep'].get(k, {}).get(x, 0) for x in ('showed', 'noshow', 'cancelled')),
                                      noshow=P['by_rep'].get(k, {}).get('noshow', 0), booked=sum(P['by_rep'].get(k, {}).values())) for k in ('Rian', 'Saloumeh')}
    # scope timing
    D['scope_gap'] = dict(this=gap_buckets(T['scope_gaps_h']), prior=gap_buckets(P['scope_gaps_h']),
                          median_this=statistics.median(T['scope_gaps_h']) if T['scope_gaps_h'] else None, median_prior=statistics.median(P['scope_gaps_h']) if P['scope_gaps_h'] else None,
                          n_this=len(T['scope_gaps_h']), n_prior=len(P['scope_gaps_h']))
    # 4 activity
    df, dfp = R['dial_funnel']['per'], RP['dial_funnel']['per']
    # last week's dials/connects RESTATED from the raw dialer files (the 27 Nov report was pulled before the last calls of that week landed)
    import glob
    def Lj(p):
        s_ = open(p).read(); i = min(x for x in (s_.find('{'), s_.find('[')) if x >= 0); return json.JSONDecoder().raw_decode(s_[i:])[0]
    calls = {}
    for f in glob.glob('/workspace/scorecard/data/*/calls/*.json') + glob.glob(SITE + 'pull/*/calls/*.json'):
        try: x = Lj(f)
        except Exception: continue
        ms = x.get('messages', x) if isinstance(x, dict) else x
        if isinstance(ms, dict): ms = ms.get('messages', [])
        for m in ms if isinstance(ms, list) else []:
            if isinstance(m, dict) and m.get('messageType') == 'TYPE_CALL' and m.get('dateAdded') and m.get('direction') == 'outbound': calls[m['id']] = m
    def raw_dials(who, A_, B_):
        mine = [m for m in calls.values() if USER.get(m.get('userId')) == who and A_ <= ts(m['dateAdded']).date() <= B_]
        con = sum(1 for m in mine if (m.get('status') or ((m.get('meta') or {}).get('call') or {}).get('status')) == 'completed' and ((((m.get('meta') or {}).get('call') or {}).get('duration')) or 0) > 59)
        return len(mine), con
    D['dials'] = {k: dict(dials=C['dials'][k]['dials'], connects=C['dials'][k]['connects'], by_day=C['dials'][k]['by_day'],
                          prior_dials=raw_dials(k, PA, PB)[0], prior_connects=raw_dials(k, PA, PB)[1], prior_dials_published=dfp[k]['dials'],
                          nn_connects=C['netnew'][k]['new_connects'], nn_booked=C['netnew'][k]['new_booked'],
                          prior_nn_connects=dfp[k]['new_connects'], prior_nn_booked=dfp[k]['new_booked']) for k in REPS}
    D['dial_floor'] = {'Jabron': 500, 'Rian': 150, 'Saloumeh': 150}
    tn, pn = C['netnew']['Team'], RP['dial_funnel']['team']
    D['netnew'] = dict(connects=tn['new_connects'], booked=tn['new_booked'], pct=tn['pct'], prior_connects=pn['new_connects'], prior_booked=pn['new_booked'],
                       prior_pct=pc(pn['new_booked'], pn['new_connects']), target=R['dial_funnel']['target'])
    st, qp = C['stl'], {r['group']: r['leads'] for r in RP['quick']['stl']}
    D['stl'] = dict(within=st['within'], late=st['late'], never=st['never'], judged=st['judged'], pct=st['pct'], leads=st['leads'], no_phone=st['no_phone'],
                    prior_within=qp['First call within 5 min'], prior_late=qp['First call after 5 min'], prior_never=qp['Never called'])
    D['stl']['prior_judged'] = D['stl']['prior_within'] + D['stl']['prior_late'] + D['stl']['prior_never']
    D['stl']['prior_pct'] = pc(D['stl']['prior_within'], D['stl']['prior_judged'])
    D['sets'] = {k: dict(this=C['sets'][k]['valid'], prior=P['sets'].get(k, {}).get('valid', 0)) for k in REPS}
    D['sets_target'] = 12
    D['sets_other'] = dict(prospect=C['sets']['self_booked']['valid'], jake=C['sets']['Jake']['valid'], prior_prospect=P['sets'].get('prospect', {}).get('valid', 0), prior_jake=P['sets'].get('Jake', {}).get('valid', 0))
    # 5 per rep extras
    th, thp = R['thruput'], RP['thruput']
    D['deliv'] = {k: dict(shows=th[k]['shows'], booked=th[k]['booked'], prior_shows=thp[k]['shows'], prior_booked=thp[k]['booked']) for k in ('Rian', 'Saloumeh')}
    js = Counter(x['outcome'] for x in R['sdr_sets']['sets'] if x['by'] == 'Jabron')
    jsp = Counter(x['outcome'] for x in RP['sdr_sets']['sets'] if x['by'] == 'Jabron')
    D['jabron_sets_held'] = dict(this=[js['showed'], js['showed'] + js['noshow'] + js['cancelled']], prior=[jsp['showed'], jsp['showed'] + jsp['noshow'] + jsp['cancelled']])
    # 6 cook & clean + Fathom / BAMFAM
    ct, gen = cook(A, B); cp_, _ = cook(PA, PB)
    D['cook'] = dict(this=ct, prior=cp_, generated=gen, rec_held=C['rec']['held'], rec_recorded=C['rec']['recorded'])
    # 8 pipeline
    D['pipe'] = [[p['stage'], p['n'], p['value']] for p in C['pipe']]
    D['pipe_prior'] = [[x['stage'], x['n'], x['value']] for x in RP['board']['stages']]
    D['pipe_tot'] = [C['pipe_tot']['n'], C['pipe_tot']['value']]
    D['pipe_tot_prior'] = [RP['board']['n'], RP['board']['value']]
    nd = lambda conf: sum(1 + x['who'].count('/') for x in C['dec'] if x['conf'] == conf)      # 'A / B' = two deals in one line
    D['dec'] = dict(C['dec_sum'], n_likely=nd('Likely'), n_possible=nd('Possible'), n_at_risk=nd('At risk'), n_long=nd('Long shot'),
                    by_stage=sorted([[x['conf'], x['stage'], x['amount'], 1 + x['who'].count('/')] for x in C['dec']], key=lambda r: ['Likely', 'Possible', 'At risk', 'Long shot'].index(r[0])))
    miss = [x for x in R['recref']['unrecorded'] if 'no-show' not in x['alt'] and 'outcome not logged' not in x['alt']]
    D['rec_missing'] = dict(n=len(miss), by_rep=dict(Counter(x['rep'] for x in miss)), by_call=dict(Counter(x['call'] for x in miss)))
    D['align_ahead'] = R['alignment']['team']['ahead']; D['scopes_ahead'] = len(R['scopes_ahead'])
    D['stale_alignment_done'] = dict(n=C['extra']['ad_n'], stale=C['extra']['ad_stale'], value=C['extra']['ad_value'])
    D['spend'] = dict(total=round(C['spend']['total'], 2), meta=round(C['spend']['meta'], 2), li=round(C['spend']['li'], 2))
    D['blueprint'] = {
        'pivot_date': '2026-12-22',
        'offer_floor': 80, 'offer_target': 85,
        'close_floor': 40, 'close_target': 50,
        'by_rep': {
            'Rian': {'strats_held': 3, 'recorded': 1, 'dm_present': 0, 'offered': 0, 'closed': 0, 'scope_fallback': 1, 'unrecorded': 2},
            'Saloumeh': {'strats_held': 1, 'recorded': 1, 'dm_present': 0, 'offered': 0, 'closed': 0, 'scope_fallback': 1, 'unrecorded': 0},
            'Jake': {'strats_held': 0, 'recorded': 0, 'dm_present': 0, 'offered': 0, 'closed': 0, 'align_bp_closes': 1, 'align_bp_cash': 5150},
        },
        'team_bp_closes': 1, 'team_bp_cash': 5150,
    }
    D['partners_amb'] = {'week_signed': 0, 'mtd_signed': 1, 'week_interested': 25}
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'weeks', a.date, 'data.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(D, open(out, 'w'), indent=1, ensure_ascii=False)
    print('wrote', out)
    print(json.dumps({k: D[k] for k in ('funnel', 'scope_gap', 'sets', 'stl', 'netnew', 'cook', 'jabron_sets_held', 'deliv', 'show_src', 'cash_weeks', 'show_trend')}, indent=0)[:6000])


if __name__ == '__main__':
    main()
