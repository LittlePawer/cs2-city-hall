"""Exercise the live request path against a disposable database only."""
import json
import sqlite3
import uuid
import learning
from library_api import initialize, respond
from playbooks import SKILLS

db = sqlite3.connect(':memory:')
initialize(db)
city = 'AIRI-Council'
run = uuid.uuid4().hex
base = dict(population=240,cash=150000,balance=-18000,income=30000,tax=21000,loan=0,interest=0,
            upkeep=48000,powerServed=10,powerNeed=10,paused=True,
            water=dict(freshCapacity=10,freshConsumption=5,sewageCapacity=10,sewageConsumption=5))


def call(**kw):
    kw.setdefault('id',uuid.uuid4().hex)
    kw.setdefault('city',city)
    kw.setdefault('run',run)
    return respond(db,kw)


def tick(s,h=2,event=None):
    return call(tool='set_simulation',data=dict(hours=h),snapshot=s,id=event or uuid.uuid4().hex)


def search(s=base, **kwargs):
    return call(query='赤字',snapshot=s,**kwargs)


def read(**kwargs):
    return call(operation='read',args={'ids':['cs2-treasury']},**kwargs)['documents'][0]['text']


def change():
    call(tool='set_budget',data=dict(appliedPercent=75,service='Electricity'))


def predict(sample):
    return call(operation='propose',args=dict(skill='cs2-treasury',sampleId=sample,
                                              suggestion='【税收】Untrusted text must not reach a skill!'))


def count(table):
    return db.execute('SELECT count(*) FROM '+table).fetchone()[0]


def trial(i,fail=False):
    initial = dict(base,cash=150000-i*5000,balance=-18000+i*100)
    search(initial)
    change()
    first = dict(initial,balance=initial['balance']+1500,tax=22500,cash=initial['cash']-1000)
    sample = tick(first)['sample']['sampleId']
    if i == 0:
        assert '税收' in predict(sample)['prediction']
    second = dict(first,cash=first['cash']-1000,balance=-22000 if fail else first['balance']-50)
    event = uuid.uuid4().hex
    result = tick(second,event=event)
    assert len(json.dumps(result,ensure_ascii=False)) < 4096
    n = count('lesson_tests')
    assert 'sample' not in tick(second,event=event) and count('lesson_tests') == n
    return result


for i in range(2):
    trial(i)
    assert read() == SKILLS['cs2-treasury']
trial(1)
assert read() == SKILLS['cs2-treasury']
assert db.execute('SELECT verdict FROM predictions').fetchone()[0] == '达标'
trial(2)
doc = read()
assert doc.startswith(SKILLS['cs2-treasury']) and '结余目标有 3/3' in doc and '税收目标有 3/3' in doc
assert 'Untrusted' not in doc and search()['skill']['steps'] == doc
assert len(search()['autoReview']['learnedSkills']) == 2
assert read(city='AIRI-Other') == SKILLS['cs2-treasury']
assert '本城实测' not in search(dict(base,population=501))['skill']['steps']
assert '本城实测' not in search(dict(base,loan=300))['skill']['steps']
assert '本城实测' not in search(dict(base,powerServed=0))['skill']['steps']
key = db.execute("SELECT rule FROM learned_skills WHERE objective='结余'").fetchone()[0]
assert learning.block(db,key,True) and '结余目标' not in read()
assert learning.block(db,key,False) and read() == doc
n = count('lesson_history')
initialize(db)
assert count('lesson_history') == n and read() == doc
assert '反例撤回' in str(trial(3,fail=True)) and read() == SKILLS['cs2-treasury']
trial(4)
assert '结余目标有 4/5' in read()
search()
change()
tick(dict(base,loan=500))
assert db.execute('SELECT active FROM learned_skills WHERE rule=?',(key,)).fetchone()[0] == 0
print('PASS: two readings, forecasts, thresholds, scope, versions, rollback, replay, counterexamples')

before = count('lesson_tests')
for case in ['mixed','fee','missing','split','bad_hours','other']:
    run = uuid.uuid4().hex
    search()
    change()
    if case == 'mixed':
        call(tool='zone',data=dict(zone='NA Residential Low',cellsChanged=6))
    if case == 'missing':
        call(tool='set_simulation',data=dict(hours=1))
    a = dict(base,balance=-12000)
    sample = tick(a, h=10 if case=='bad_hours' else 1)['sample']['sampleId']
    if case == 'fee':
        call(tool='set_budget',data={})
    if case == 'split':
        run = uuid.uuid4().hex
        search()
    if case == 'other':
        search(dict(a,cash=152000))
    result = tick(a)
    if case == 'fee':
        assert result['sample']['actions'] == ['unclassified budget']
    assert count('lesson_tests') == before, case
    if case == 'mixed':
        assert '事后' in predict(sample)['prediction']
print('PASS: confounding, missing actions, unobserved changes, run boundaries, invalid durations')

run = uuid.uuid4().hex
search()
for i in range(1,4):
    result = tick(dict(base,cash=150000-5000*i),6)
assert '3/3' in read() and 'reviewNow' in result['autoReview']
tick(dict(base,cash=170000,balance=2000),8)
assert not search()['autoReview']['learnedSkills']
assert count('auto_reviews') == count('outcome')
# Replay only the raw samples, as when a pre-upgrade DB is opened.
for table in ('lesson_tests','lesson_history','learned_skills','auto_reviews','predictions'):
    db.execute('DELETE FROM '+table)
initialize(db)
assert count('outcome') == count('auto_reviews')
assert not db.execute("SELECT 1 FROM lesson_tests WHERE objective IN ('结余','入住','税收','供给','维护')").fetchone()
assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
print('PASS: repeated warnings, automatic retirement, legacy samples excluded from positive advice')
