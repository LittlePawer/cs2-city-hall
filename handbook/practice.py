"""Measure outcomes between completed simulation samples. No chat or model prose stored."""
import json
import re

FIELDS = ('population', 'cash', 'balance', 'loan', 'interest', 'upkeep', 'income', 'tax')
CHANGES = {'place_building', 'build_network', 'zone', 'set_budget'}


def setup(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS stage(
            run TEXT PRIMARY KEY, baseline TEXT, changes TEXT NOT NULL DEFAULT '[]',
            streak INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS outcome(
            event TEXT PRIMARY KEY, city TEXT, run TEXT, actions TEXT,
            before_json TEXT, after_json TEXT, result TEXT, hours REAL,
            recorded TEXT DEFAULT CURRENT_TIMESTAMP);
    """)


def measure(s):
    if not isinstance(s, dict) or any(type(s.get(k)) is not int for k in FIELDS):
        return None
    w = s.get('water')
    if not isinstance(w, dict):
        return None
    pairs = [(s.get('powerServed'), s.get('powerNeed')),
             (w.get('freshCapacity'), w.get('freshConsumption')),
             (w.get('sewageCapacity'), w.get('sewageConsumption'))]
    if any(type(x) is not int for pair in pairs for x in pair):
        return None
    result = {k: s[k] for k in (*FIELDS, 'powerNeed', 'powerServed')}
    result['shortages'] = [k for k, (a, b) in zip(('电', '水', '排污'), pairs) if a < b]
    return result


def action(tool, data):
    def label(key):
        value = data.get(key)
        return value if isinstance(value, str) and re.fullmatch('[a-zA-Z0-9 &_-]{1,64}', value) else ''
    if data.get('error'):
        return ''
    if tool == 'zone' and data.get('cellsChanged', 0) > 0:
        return 'zone ' + label('zone')
    if tool == 'build_network' and (data.get('built') or data.get('placed')):
        return 'network ' + label('prefab')
    if tool == 'place_building' and data.get('placed'):
        return 'build ' + label('prefab')
    if tool == 'set_budget':
        for key, tag, field in [('appliedPercent', 'service', 'service'), ('appliedRate', 'tax', 'area'),
                                ('requestedAmount', 'loan request', '')]:
            if type(data.get(key)) is int:
                return f'{tag} {label(field)} {data[key]}'.replace('  ', ' ')
        # The current game bridge omits fee fields. Do not count these as idle time.
        return 'unclassified budget'
    if tool in CHANGES and not data:
        return 'unclassified change'
    return ''


def evaluate(old, new):
    if (new['population'] < old['population'] or new['loan'] > old['loan']
            or set(new['shortages']) - set(old['shortages'])):
        return '风险上升'
    if new['shortages'] or new['population'] == 0:
        return '待验证'
    if new['balance'] > old['balance'] and new['population'] >= old['population']:
        return '短期改善'
    if new['balance'] < old['balance'] and new['population'] == old['population']:
        return '短期恶化'
    return '待验证'


def review(db, msg):
    run, city, event = (msg.get(x, '') for x in ('run', 'city', 'id'))
    tool, data = msg.get('tool'), msg.get('data') or {}
    if not (re.fullmatch('[a-f0-9]{32}', run) and re.fullmatch('[a-f0-9]{32}', event)
            and re.fullmatch('AIRI-[a-zA-Z0-9-]{1,32}', city)):
        return {}
    change = action(tool, data) if tool in CHANGES else ''
    state = measure(msg.get('snapshot'))
    if tool == 'set_simulation' and state is None:
        change = 'missing observation'
    if not change and state is None:
        return {}
    db.execute('INSERT OR IGNORE INTO stage(run) VALUES(?)', (run,))
    raw, buffer, streak = db.execute('SELECT baseline,changes,streak FROM stage WHERE run=?', (run,)).fetchone()
    old = json.loads(raw) if raw else None
    pending = json.loads(buffer)
    if change:
        if len(pending) < 24:
            pending.append(change)
        elif len(pending) == 24:
            pending.append('...')
        db.execute('UPDATE stage SET changes=? WHERE run=?', (json.dumps(pending), run))
    if state is None:
        return {}
    now = json.dumps(state, ensure_ascii=False)
    info = {'cityNow': dict(state, paused=msg['snapshot'].get('paused'))}
    if state['population'] == 0 and state['powerNeed'] > 0:
        info['cityNow']['powerCheck'] = '当前没有居民，但已测得用电需求。按实测用量和满足量查缺口。'
    info['cityNow']['balanceWithoutInterest'] = state['balance'] + state['interest']
    if state['balance'] < 0:
        info['cityNow']['cashMonthsAtCurrentLoss'] = round(max(0, state['cash']) / -state['balance'], 2)
    if tool == 'set_simulation':
        if db.execute('SELECT 1 FROM outcome WHERE event=?', (event,)).fetchone():
            return info
        profitable = (state['balance'] > 0 and state['population'] > 0 and not state['shortages']
                      and old is not None and state['population'] >= old['population']
                      and state['loan'] <= old['loan'])
        streak = streak + 1 if profitable else 0
        result = evaluate(old, state) if old else '无基线'
        db.execute('INSERT INTO outcome(event,city,run,actions,before_json,after_json,result,hours) VALUES(?,?,?,?,?,?,?,?)',
                   (event, city, run, buffer, raw, now, result, data.get('hours')))
        if old:
            info['sample'] = {'sampleId': event, 'signal': result, 'actions': pending[:6], 'actionCount': len(pending),
                              'delta': {key: state[key]-old[key] for key in ('population','balance','loan','upkeep','cash')}}
        db.execute("UPDATE stage SET baseline=?,changes='[]',streak=? WHERE run=?", (now, streak, run))
    elif not old or not pending:
        # Searches within an unfinished stage must not erase the pre-construction baseline.
        db.execute('UPDATE stage SET baseline=? WHERE run=?', (now, run))
    info['positiveSamples'] = streak
    if state['shortages']:
        advice = '先查局部接通和总容量，再决定是否增建。复测实际供需、居民和月结余。'
    elif state['population'] == 0 and state['loan'] == 0:
        advice = '先验证最小可入住街区。不要叠建多种电源，先有就业和入住，再按实际短缺新增服务。'
    elif state['balance'] < 0:
        advice = '区分经常赤字和一次性现金支出。避免借新债或重复设施，先查实际入住、税基和维护费。'
    else:
        advice = '用连续三次有居民、无总量短缺、未增债的正月结余读数检验可持续性。检查局部警报再扩张。'
    info['decisionCheck'] = advice
    return info


def recall(db, tokens, run):
    """Only measured outcomes, latest distinct signals, never assumed causality."""
    terms = set(tokens)
    tags = []
    for keys, match in [('loan debt interest repay principal', 'loan request'),
                        ('zone housing migration taxbase residential occupancy', 'zone '),
                        ('tax taxbase revenue', 'tax '), ('service budget upkeep deficit', 'service '),
                        ('wind electricity generation', 'Turbine|PowerPlant|Transformer'),
                        ('water sewage', 'Water|Sewage'), ('road', 'network ')]:
        if terms.intersection(keys.split()):
            tags.append(match)
    if not tags:
        return []
    pattern = re.compile('|'.join(tags), re.I)
    samples = []
    rows = db.execute("""SELECT city,run,actions,before_json,after_json,result,hours FROM outcome
                         WHERE before_json IS NOT NULL AND actions!='[]' ORDER BY rowid DESC LIMIT 500""")
    for city, source, actions, before, after, result, hours in rows:
        match = [a for a in json.loads(actions) if pattern.search(a)]
        if not match or any(item['signal'] == result for item in samples):
            continue
        a, b = json.loads(before), json.loads(after)
        samples.append(dict(city=city, sameRun=run == source, hours=hours, matched=match[:2],
                            totalActions=len(json.loads(actions)), signal=result,
                            population=[a['population'], b['population']], balance=[a['balance'], b['balance']],
                            loan=[a['loan'], b['loan']]))
        if len(samples) == 2:
            break
    return samples
