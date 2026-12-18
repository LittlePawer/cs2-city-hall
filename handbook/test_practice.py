"""Test retrieval and outcomes entirely in memory."""
import json
import sqlite3
import uuid
from library_api import initialize, respond


db = sqlite3.connect(':memory:')
initialize(db)
run = uuid.uuid4().hex
snap = dict(cash=579365, population=23, balance=-65499, income=30064, tax=786, loan=0,
            interest=0, upkeep=95563, powerServed=10, powerNeed=10, paused=True,
            water=dict(freshCapacity=40, freshConsumption=20, sewageCapacity=40, sewageConsumption=20))


def call(tool='', data=None, query='', state=None, event=None):
    return respond(db, dict(run=run, city='AIRI-Council', id=event or uuid.uuid4().hex, tool=tool,
                            data=data or {}, query=query, snapshot=state))


def advance(state, event=None):
    return call('set_simulation', dict(hours=1), state=state, event=event)


empty = call(query='开局风电', state=dict(snap, population=0, powerServed=4))['cityNow']
assert (empty['powerNeed'], empty['powerServed'], empty['shortages']) == (10, 4, ['电'])
assert 'powerCheck' in empty
start = call(query='赤字 维护费', state=snap)
assert 'powerCheck' not in start['cityNow']
assert start['cityNow']['cashMonthsAtCurrentLoss'] == 8.85
assert call(query='开局', state=dict(snap, balance=None)).get('cityNow') is None
call('place_building', dict(prefab='ElementarySchool02', placed=True))
call('place_building', dict(prefab='FireHouse01', error='locked'))
call(query='预算', state=dict(snap, cash=500000))
worse = dict(snap, cash=390000, upkeep=238913, balance=-172853)
event = uuid.uuid4().hex
first = advance(worse, event)
assert first['sample']['signal'] == '短期恶化'
assert first['sample']['delta']['cash'] == -189365
assert first['sample']['actionCount'] == 1
assert 'sample' not in advance(worse, event)
call('set_budget', dict(requestedAmount=1100000))
result = advance(dict(worse, cash=-100000, loan=1100000, balance=-291511, interest=220000))
assert result['sample']['signal'] == '风险上升'
assert result['positiveSamples'] == result['cityNow']['cashMonthsAtCurrentLoss'] == 0
run = uuid.uuid4().hex
past = call(query='还贷 贷款利息', state=snap)['pastSamplesNotCausal'][0]
assert not past['sameRun'] and past['loan'] == [0, 1100000]
call('zone', dict(zone='Residential', cellsChanged=8))
better = dict(snap, population=30, balance=100)
assert advance(better)['sample']['signal'] == '短期改善'
advance(better)
assert advance(better)['positiveSamples'] == 3
assert advance(dict(better, powerServed=8))['positiveSamples'] == 0
assert advance(dict(better, population=0))['sample']['signal'] == '风险上升'
assert not call('get_services', dict(water=snap['water']))
assert 'guide' in call('get_services', dict(water=dict(snap['water'], freshCapacity=0)))
assert not call('get_budget', dict(balance=1000))
assert call('get_budget', dict(balance=-1000))['guide'][0]['id'] == 'runway'
assert call('set_budget', dict(requestedAmount=300000))['guide'][0]['id'] in {'loan', 'repay'}
assert not call('zone', dict(cellsChanged=0))
for question, name in [
        ('月度赤字 维护费 供电', 'treasury'), ('贷款还本', 'treasury'), ('开局供电', 'first-block'),
        ('断电变压器', 'utilities'), ('住宅税率30% 高失业', 'occupancy'), ('地铁路网', 'transit'),
        ('道路断口', 'network'), ('复盘', 'review')]:
    assert call(query=question)['skill']['name'] == 'cs2-' + name
assert 'skill' not in call(query='???')
assert call(query='赤字', state=dict(snap, balance=-291511, interest=220000))['cityNow']['balanceWithoutInterest'] == -71511
print('PASS: treasury, missing data, risk, rollbacks, idempotent replay, cross-run retrieval and streak')
