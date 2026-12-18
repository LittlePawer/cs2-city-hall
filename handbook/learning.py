"""Evidence-backed, city-specific additions to local playbooks. No model text is executed or copied."""
import hashlib
import json
import re
import statistics

WINDOW = 8
OBJECTIVES = ('结余', '入住', '供给')
EXTRA = ('税收','维护')
# Only fixed gameplay parameters may appear in the generated instructions.
BUDGET = re.compile(r'(service|tax) ([A-Za-z &]{1,40}) ([0-9]{1,3})')
SERVICES = {'Electricity', 'Water & Sewage', 'Health & Deathcare', 'Police & Administration',
            'Education & Research', 'Parks & Recreation', 'Roads', 'Communications',
            'Garbage Management', 'Fire & Rescue', 'Transportation'}
ZONES = {'NA Residential Low', 'NA Residential Medium', 'NA Commercial Low',
         'Industrial Manufacturing', 'Office Low', 'NA Residential High', 'NA Commercial High'}
BUILDINGS = {'WindTurbine03', 'GroundwaterPumpingStation01', 'SewageOutlet01',
             'MedicalClinic02', 'ElementarySchool02', 'Playground01', 'FireHouse01'}
NETWORKS = {'Small Road', 'Small Sewage Pipe', 'Small Water Pipe', 'Low-voltage Ground Cable'}


def classify(actions):
    if len(actions) != 1:
        return None
    verb, _, arg = actions[0].partition(' ')
    if verb == 'zone' and arg in ZONES:
        return 'cs2-occupancy', '划区 ' + arg
    if verb == 'build' and arg in BUILDINGS:
        return ('cs2-utilities' if arg.startswith(('Wind','Groundwater','Sewage')) else 'cs2-treasury'), '增建 ' + arg
    if verb == 'network' and arg in NETWORKS:
        return 'cs2-network', '铺设 ' + arg
    match = BUDGET.fullmatch(actions[0])
    if match:
        op, target, number = match.groups()
        if op == 'tax' and target in ('Residential','Commercial','Industrial','Office') and int(number) <= 30:
            return 'cs2-treasury', f'{target} 税率 {number}%'
        if op == 'service' and target in SERVICES and 50 <= int(number) <= 150:
            return 'cs2-treasury', f'{target} 预算 {number}%'


def context(s):
    n = s['population']
    band = '空城' if n == 0 else '1–99人' if n < 100 else '100–499人' if n < 500 else '500–1999人' if n < 2000 else '2000人以上'
    return '、'.join([band, '赤字' if s['balance'] < 0 else '收支非负',
                     '有贷款' if s['loan'] else '无贷款', '缺' + '/'.join(s['shortages']) if s['shortages'] else '供给无总量缺口'])


def setup(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS auto_reviews(
      event TEXT PRIMARY KEY REFERENCES outcome(event), legacy INTEGER, findings TEXT);
    CREATE TABLE IF NOT EXISTS predictions(
      sample TEXT PRIMARY KEY REFERENCES outcome(event), skill TEXT, goal TEXT, checked TEXT, verdict TEXT);
    CREATE TABLE IF NOT EXISTS lesson_tests(
      rule TEXT, sample TEXT REFERENCES outcome(event), checked TEXT REFERENCES outcome(event),
      objective TEXT, good INTEGER, change INTEGER, PRIMARY KEY(rule,sample));
    CREATE INDEX IF NOT EXISTS by_checked ON lesson_tests(checked);
    CREATE TABLE IF NOT EXISTS learned_skills(
      rule TEXT PRIMARY KEY, city TEXT, context TEXT, skill TEXT, objective TEXT,
      active INTEGER, blocked INTEGER DEFAULT 0, body TEXT, evidence TEXT, revision INTEGER);
    CREATE TABLE IF NOT EXISTS lesson_history(
      rule TEXT, revision INTEGER, status TEXT, body TEXT, evidence TEXT,
      recorded TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(rule,revision));
    """)
    # Old versions did not distinguish a fee adjustment from waiting. Use old snapshots
    # for descriptive warnings only. Never backfill successful interventions from them.
    missing = db.execute("""SELECT event FROM outcome WHERE event NOT IN
                         (SELECT event FROM auto_reviews) ORDER BY rowid""").fetchall()
    for event, in missing:
        process(db, event, legacy=True)


def register(db, city, run, event, skill, note):
    """Accept one closed-vocabulary forecast before the next reading. Prose remains quarantined."""
    goal = next((g for g in OBJECTIVES + EXTRA if note.startswith('【' + g + '】')),None)
    if not goal:
        return {}
    latest = db.execute('SELECT event FROM outcome WHERE city=? AND run=? ORDER BY rowid DESC LIMIT 1',
                        (city,run)).fetchone()
    if not latest or latest[0] != event:
        return {'prediction':'只记录建议，不能事后登记预测。'}
    added = db.execute('INSERT OR IGNORE INTO predictions(sample,skill,goal) VALUES(?,?,?)',
                       (event,skill,goal)).rowcount
    return {'prediction':goal + '，下次采样复核。' if added else '本段已有预测。'}


def rule_id(city,scope,skill,label,goal):
    return hashlib.sha256('|'.join([city,scope,skill,label,goal]).encode()).hexdigest()[:16]


def log_version(db, key, status):
    db.execute('UPDATE learned_skills SET revision=revision+1 WHERE rule=?', (key,))
    db.execute("""INSERT INTO lesson_history(rule,revision,status,body,evidence)
                  SELECT rule,revision,?,body,evidence FROM learned_skills WHERE rule=?""", (status,key))


def block(db, key, disabled):
    updated = db.execute('UPDATE learned_skills SET blocked=? WHERE rule=? AND blocked!=?',
                         (int(disabled),key,int(disabled))).rowcount
    if updated:
        log_version(db, key, '手动停用' if disabled else '恢复自动验证')
    return updated


def record(db, city, start, skill, label, goal, sample, checked, good, change, notes):
    """Use the most recent distinct trials. A fresh counterexample immediately suspends a rule."""
    scope = context(start)
    key = rule_id(city,scope,skill,label,goal)
    # A replayed save may produce a new event ID with the very same observations.
    # Do not promote that exact transition as another success.
    if good and db.execute("""SELECT 1 FROM lesson_tests t JOIN outcome old ON old.event=t.sample
              JOIN outcome previous ON previous.event=t.checked
              JOIN outcome trial ON trial.event=? JOIN outcome checkup ON checkup.event=?
              WHERE t.rule=? AND t.good=1 AND old.before_json=trial.before_json
              AND old.after_json=trial.after_json AND previous.after_json=checkup.after_json LIMIT 1""",
              (sample,checked,key)).fetchone():
        return
    if not db.execute('INSERT OR IGNORE INTO lesson_tests VALUES(?,?,?,?,?,?)',
                      (key,sample,checked,goal,int(good),change)).rowcount:
        return
    trials = db.execute("""SELECT sample,checked,good,change FROM lesson_tests
                           WHERE rule=? ORDER BY rowid DESC LIMIT ?""", (key,WINDOW)).fetchall()
    count, wins = len(trials), sum(t[2] for t in trials)
    on = bool(good and wins >= 3 and 4*wins >= 3*count)
    evidence = json.dumps(trials)
    db.execute("""INSERT OR IGNORE INTO learned_skills(rule,city,context,skill,objective,active,revision)
                  VALUES(?,?,?,?,?,0,0)""", (key,city,scope,skill,goal))
    old, blocked = db.execute('SELECT active,blocked FROM learned_skills WHERE rule=?', (key,)).fetchone()
    if goal == '长等风险':
        body = (f'月结余仍为负且现金下降的窗口占 {wins}/{count}（推进6–8小时，无已记录改动）。'
                '不能把等待当成复苏。连续两次仍亏时先查税基和维护费，提出一项可撤回的试验及停止条件。')
    elif goal == '反转风险':
        body = (f'单项操作后月结余虽改善，随后复测有 {wins}/{count} 次回落到操作前水平或更低。'
                '先复测再下结论，避免同时改第二项。')
    else:
        median = int(statistics.median(t[3] for t in trials))
        body = (f'单项试验「{label}」的{goal}目标有 {wins}/{count} 次连续两读达标，'
                f'复测月结余相对操作前的变化中位数 {median:+d}。仅作备选，先核对成本和需求，'
                '不要重复已执行的设置。若人口下降、增债或出现缺口，停止沿用。')
    db.execute('UPDATE learned_skills SET active=?,body=?,evidence=? WHERE rule=?', (int(on),body,evidence,key))
    if old or on:
        status = ('更新' if old else '生效') if on else '反例撤回'
        log_version(db, key, status + ('（停用中）' if blocked else ''))
        if not blocked:
            notes.append(f'{skill} {goal} {status} {wins}/{count}')
    elif goal in OBJECTIVES + EXTRA and good:
        notes.append(f'{goal}候选 {wins}/{count}，尚未达标')


def window(db, event, city, run):
    rows = db.execute("""SELECT o.event,o.actions,o.before_json,o.after_json,o.hours,r.legacy
        FROM outcome o LEFT JOIN auto_reviews r ON o.event=r.event
        WHERE o.city=? AND o.run=? AND o.rowid<=(SELECT rowid FROM outcome WHERE event=?)
        ORDER BY o.rowid DESC LIMIT 2""", (city,run,event))
    return [(i,json.loads(a),json.loads(b) if b else None,json.loads(c),h,legacy)
            for i,a,b,c,h,legacy in rows]


def valid(before, hours):
    return before is not None and isinstance(hours,(int,float)) and 1 <= hours <= 8


def targets(a,b):
    # Require a material change, not just a fluctuation of one currency unit.
    safe = b['population'] >= max(1,a['population']) and b['loan'] <= a['loan'] and b['cash'] >= 0 and not b['shortages']
    margin = max(500, abs(a['balance']) * 0.05)
    return {'结余': safe and b['balance'] - a['balance'] >= margin,
            '税收': safe and b['tax'] - a['tax'] >= max(500,abs(a['tax'])*.05) and b['balance'] >= a['balance'],
            '维护': safe and a['upkeep'] - b['upkeep'] >= max(500,abs(a['upkeep'])*.05) and b['balance'] >= a['balance'],
            '入住': safe and b['population'] >= a['population'] + max(2,a['population'] * .02)
                    and b['balance'] >= a['balance'],
            '供给': safe and bool(a['shortages']) and b['balance'] >= a['balance'] - margin}


def goals(db,city,a,choice,forecast=None):
    result = ['结余','入住']
    if a['shortages']:
        result.append('供给')
    # A forecast opens a new metric. All later comparable tests (including failures)
    # count for it whether or not the mayor chooses to mention the goal again.
    for goal in EXTRA:
        key = rule_id(city,context(a),*choice,goal)
        if forecast == goal or db.execute('SELECT 1 FROM learned_skills WHERE rule=?',(key,)).fetchone():
            result.append(goal)
    return result


def process(db, event, legacy=False):
    city, run = db.execute('SELECT city,run FROM outcome WHERE event=?', (event,)).fetchone()
    if db.execute('SELECT 1 FROM auto_reviews WHERE event=?', (event,)).fetchone():
        return
    rows = window(db, event, city, run)
    _, actions, before, after, hours, _ = rows[0]
    notes = []
    forecast = None
    if len(rows) == 2:
        prev, changes, a, b, elapsed, old = rows[1]
        pending = db.execute('SELECT goal FROM predictions WHERE sample=? AND checked IS NULL',(prev,)).fetchone()
        if pending:
            forecast = pending[0]
            verdict = '有额外改动或缺少连续读数，无法验证'
            if valid(before,hours) and valid(a,elapsed) and not actions and b == before:
                verdict = '达标' if targets(a,b)[forecast] and targets(a,after)[forecast] else '未达标'
            db.execute('UPDATE predictions SET checked=?,verdict=? WHERE sample=?',(event,verdict,prev))
            notes.append(f'上次预测【{forecast}】{verdict}。')
    if not valid(before,hours):
        notes.append('基线或推进时长不完整，不计验证。')
    else:
        if not actions and hours >= 6 and before['balance'] < 0:
            record(db, city, before, 'cs2-treasury', '推进6–8小时', '长等风险', event,event,
                   after['cash'] < before['cash'] and after['balance'] < 0,
                   after['cash']-before['cash'], notes)
        if len(rows) == 2:
            choice = classify(changes)
            if choice and valid(a,elapsed):
                if actions or b != before:
                    notes.append('上次操作后有其他改动或基线不连续，未确认。')
                else:
                    gain = after['balance']-a['balance']
                    if b['balance'] > a['balance']:
                        record(db,city,a,'cs2-review','短期好转','反转风险',prev,event,gain <= 0,gain,notes)
                    if not legacy and not old:
                        skill, label = choice
                        first, second = targets(a,b), targets(a,after)
                        met = []
                        for goal in goals(db,city,a,choice,forecast):
                            good = first[goal] and second[goal]
                            if good:
                                met.append(goal)
                            record(db,city,a,skill,label,goal,prev,event,good,gain,notes)
                        notes.insert(0,f'{label} 复测，月结余相对操作前 {gain:+d}，连续达标项为' +
                                     ('、'.join(met) or '无') + '。')
        choice = classify(actions)
        if choice:
            passed = [g for g,v in targets(before,after).items() if v]
            notes.append(f'{choice[1]} 首读达标项为' + ('、'.join(passed) or '无') +
                         '。安全时按原计划复测，勿为攒样本拖延救急。')
            # Early safety violations withdraw published advice even if rescue changes
            # the next window. The (rule,sample) key prevents double counting.
            if not legacy and (after['population'] < before['population'] or after['loan'] > before['loan']
                               or after['shortages'] or after['cash'] < 0):
                for goal in goals(db,city,before,choice):
                    record(db,city,before,*choice,goal,event,event,False,after['balance']-before['balance'],notes)
        elif actions:
            notes.append('混合、未识别或高风险操作，只记观测，不归因。')
        elif not notes:
            notes.append('本段无已记录改动，不能据此认定策略有效。')
    db.execute('INSERT INTO auto_reviews VALUES(?,?,?)', (event,int(legacy),json.dumps(notes,ensure_ascii=False)))


def active(db, city, state, skill=None):
    if not city or not state:
        return []
    rows = db.execute("""SELECT rule,skill,body FROM learned_skills WHERE city=? AND context=?
        AND active=1 AND blocked=0 AND (? IS NULL OR skill=?) ORDER BY
        objective IN ('长等风险','反转风险') DESC, rowid DESC LIMIT 4""", (city,context(state),skill,skill))
    return [{'id':key,'skill':name,'tip':body} for key,name,body in rows]


def render(db, city, state, skill, body):
    tips = active(db,city,state,skill)
    if not tips:
        return body
    return body + '\n\n## 本城实测补充（同阶段观察，非因果保证）\n' + '\n'.join(
        '- ' + tip['tip'] + ' [' + tip['id'] + ']' for tip in tips)


def briefing(db, city, run, state):
    rows = db.execute("""SELECT o.event,o.actions,o.before_json,o.after_json,r.findings,o.hours
        FROM outcome o JOIN auto_reviews r ON r.event=o.event
        WHERE o.city=? AND o.run=? ORDER BY o.rowid DESC LIMIT 8""", (city,run)).fetchall()
    result = {'learnedSkills':active(db,city,state)}
    if rows:
        event, actions, before, after, findings, hours = rows[0]
        result.update(sampleId=event, findings=json.loads(findings), hours=hours, actions=json.loads(actions)[:3])
        if classify(json.loads(actions)):
            result['reviewTask'] = ('复盘这一项的成本和收益，用 propose_city_skill 写下预测。'
                                    '结余、税收增加或维护费减少至少5%且不少于500，入住增长至少2%且不少于2人，供给须消除缺口。'
                                    '仅按后续实测判定，安全和现金优先。')
        if before:
            a,b = json.loads(before),json.loads(after)
            result['delta'] = {k:b[k]-a[k] for k in ('cash','balance','population','loan')}
        n = 0
        for _,acts,start,end,_,h in rows:
            if acts != '[]' or not start or not valid(json.loads(start),h) or json.loads(end)['balance'] >= 0:
                break
            n += 1
        pending = db.execute('SELECT changes FROM stage WHERE run=?',(run,)).fetchone()
        if n >= 2 and state['balance'] < 0 and pending and pending[0] == '[]':
            result['reviewNow'] = (f'最近{n}段无已记录操作且仍亏损。先解释上个假设是否成立，'
                                   '用现有读数比较至少两种方案的成本与收益，再选一项安全的小试验。'
                                   '如必须继续等，写明触发行动的指标和时限。')
    return result
