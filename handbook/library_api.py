"""AIRI-only local reference service. No third-party network or model dependency."""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from guides import aliases, cards
from practice import setup, review, recall
from playbooks import SKILLS, choose
import skill_store
import learning



# This is local audience guidance, independent of the retrieved documents.
OBSERVER_BRIEFING = (
    '玩家正在旁观。每轮取得关键数据后，在第一批建设或调预算前，用一两句中文回复说明'
    '你发现的问题、选中的做法、关键依据及准备核查的指标。请发在普通助手消息中，'
    '也可在现有计划描述中简述依据。方案改变时说明触发变化的结果。'
    '验证后用一两句报告实测变化和下一步。用你已核实的游戏读数，不为播报增加重复检查或等待。'
    '每轮先读 autoReview 和本城实测补充。用中文复盘上次假设、实测差值和代价，再定下一步及停止条件。'
    '有新实验时用 propose_city_skill 关联刚完成的 sampleId，写明可检验预测，开头标【结余】【入住】【供给】【税收】【维护】之一。'
    '系统按后续游戏读数自动核验；不要为了刷验证重复操作。'
)


def words(text):
    expanded = re.sub(r'([a-z])([A-Z])', r'\1 \2', str(text))
    text = str(text).lower()
    matches = re.findall('[a-z][a-z0-9]+', text + ' ' + expanded.lower())
    for keys, terms in aliases.items():
        if any(k in text for k in keys.split()):
            matches.extend(terms.split())
    return list(dict.fromkeys(matches))[:32]


def initialize(db):
    setup(db)
    skill_store.setup_feedback(db)
    learning.setup(db)
    db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS guide USING fts5(id UNINDEXED, tags, tokenize="porter unicode61")')
    db.execute('DELETE FROM guide')
    db.executemany('INSERT INTO guide VALUES(?,?)', [(i, i+' '+t) for i, _, t, _ in cards])
    db.execute('''CREATE TABLE IF NOT EXISTS experience(
      event TEXT PRIMARY KEY, topic TEXT, fact TEXT, city TEXT, recorded TEXT DEFAULT CURRENT_TIMESTAMP)''')
    db.commit()


def observe(db, payload):
    # Keep only closed-vocabulary facts from game results. Never persist chat or freeform model text.
    name = payload.get('tool', '')
    data = payload.get('data') or {}
    if not isinstance(data, dict):
        return ''
    err = str(data.get('error', '')).lower()
    fact = topic = ''
    if name in ('place_building', 'build_network', 'zone') and err:
        for flag, key, advice in [
                ('locked', 'locked', '建造被锁。重查建筑可用性和进度，不能假定仍锁定。'),
                ('nogroundwater', 'groundwater', '站址缺少地下水。先探测再尝试。'),
                ('steep', 'slope', '道路因坡度失败。复核路径坡度。'),
                ('no valid placement', 'placement', '搜索范围内无合法位置，核对地形与道路。')]:
            if flag in err:
                topic, fact = key, advice
                break
    elif name in ('place_building', 'build_network') and data.get('placed') is True:
        prefab = data.get('prefab', '')
        if isinstance(prefab, str) and re.fullmatch(r'[a-zA-Z0-9 ]{1,64}', prefab):
            topic = ' '.join(words(prefab)) + (' road' if name == 'build_network' and 'Road' in prefab else ' placement')
            if 'Wastewater' in prefab or 'Sewage' in prefab:
                topic += ' sewage'
            fact = prefab + ' 曾成功放置，使用前重新确认地形和解锁。'
    elif name == 'zone' and int(data.get('cellsChanged') or 0) > 0:
        topic, fact = 'zone', '划区改变了格子，建成情况需另查。'
    elif name == 'get_progression':
        m = data.get('milestone') or {}
        nxt = m.get('next') or {}
        if 0 < nxt.get('totalXpRequired', 0) <= m.get('totalXp', 0):
            topic, fact = 'milestone tutorial locked', '曾出现经验够但里程碑未变的情况。检查教程状态并重新读取进度。'
    elif name == 'get_services':
        w = data.get('water') or {}
        if w.get('sewageCapacity') == 0 and w.get('sewageConsumption', 0) > 0:
            topic, fact = 'sewage', '曾有污水产生但处理能力为零。供水正常也需单查排污。'
        elif w.get('freshCapacity', 0) < w.get('freshConsumption', 0):
            topic, fact = 'water budget', '曾出现供水量低于需求。检查预算和设施产能。'
        elif w.get('sewageCapacity', 0) >= w.get('sewageConsumption', 0) > 0:
            topic, fact = 'sewage', '曾观测到全市排污容量足够。仍需核查局部接管和污水警报。'
    elif name == 'get_budget':
        if 'currentLoan' in data:
            return 'loan interest repay'
        if data.get('balance', 0) < 0:
            return 'deficit bankruptcy cash'
    elif name == 'set_budget':
        if 'requestedAmount' in data:
            return 'loan repay principal'
        if 'appliedRate' in data:
            return 'taxbase'
        if 'service' in data:
            return 'efficiency'
    if fact:
        city = payload.get('city', 'AIRI-Council')
        if not re.fullmatch('AIRI-[a-zA-Z0-9-]{1,32}', city):
            return ''
        key = hashlib.sha256((str(payload.get('id')) + city + name + fact).encode()).hexdigest()
        db.execute('INSERT OR IGNORE INTO experience(event,topic,fact,city) VALUES(?,?,?,?)',
                   (key, topic, fact, city))
        db.commit()
    if name == 'get_services' and topic == 'sewage' and w.get('sewageCapacity', 0) >= w.get('sewageConsumption', 0):
        return ''
    return topic


def search(db, text):
    tokens = words(text)
    if not tokens:
        return {'guide': [], 'past': []}
    ids = db.execute('SELECT id FROM guide WHERE guide MATCH ? ORDER BY rank LIMIT 3',
                     (' OR '.join(tokens),)).fetchall()
    index = {i: (src, summary) for i, src, _, summary in cards}
    items = [{'id': i, 'ref': index[i][0], 'tip': index[i][1]} for (i,) in ids]
    # The full index with source URLs is kept alongside the database.
    facts = db.execute("""SELECT topic, fact, city, count(*) AS n, max(rowid) AS last
        FROM experience GROUP BY topic,fact,city ORDER BY last DESC LIMIT 200""").fetchall()
    past = [{'city': c, 'observation': f, 'count': n} for t,f,c,n,_ in facts
            if set(t.split()) & set(tokens)][:2]
    return {'guide': items, 'past': past}


def respond(db, msg):
    if 'operation' in msg:
        method = {'read': skill_store.read, 'propose': skill_store.propose}.get(msg['operation'])
        if not method or not isinstance(msg.get('args'), dict):
            return {'error': 'Unknown skill operation or invalid arguments.'}
        result = method(db, msg.get('run'), msg['args'], msg.get('city'))
        if method is skill_store.read:
            skill_store.log_pages(db, msg, result)
        return result
    q = observe(db, msg) or str(msg.get('query', ''))[:300]
    info = review(db, msg)
    if 'cityNow' in info and msg.get('tool') == 'set_simulation':
        learning.process(db,msg['id'])
    if 'cityNow' in info and ('query' in msg or 'sample' in info):
        info['autoReview'] = learning.briefing(db,msg['city'],msg['run'],info['cityNow'])
    if q and msg.get('lookup', True):
        result = search(db, q)
        if 'query' in msg:
            tokens = words(q)
            skill = choose(tokens, info.get('cityNow', {}))
            info.update(skill_store.discover(db, tokens, skill))
            run = msg.get('run')
            if msg.get('city') == 'AIRI-Council' and isinstance(run, str) and re.fullmatch('[a-f0-9]{32}', run):
                info['observerBriefing'] = OBSERVER_BRIEFING
            if skill:
                info['skill'] = dict(name=skill, steps=learning.render(
                    db, msg.get('city'), info.get('cityNow'), skill, SKILLS[skill]))
            samples = recall(db, tokens, msg.get('run'))
            if samples:
                info['pastSamplesNotCausal'] = samples
        else:
            result['guide'] = result['guide'][:1]
            result['past'] = []
        info.update(result)
    return info
