"""AIRI-Council objectives. No simulation or construction operations."""
from datetime import datetime
from pathlib import Path
import json
import os
import re

STAGES=(500,800,1000,2500,5000,10000,25000,50000,100000)
REQUIRED=3

def focus(goal):
    if goal<=500:return '先恢复稳定供给和经常收支'
    if goal<=800:return '增加实际入住，补齐基本水电和清运'
    if goal<=1000:return '扩建可入住住宅，同步核对就业和通勤'
    if goal<=2500:return '匹配劳动力与空岗，补公共服务缺口'
    if goal<=5000:return '核对产业分布，匹配商业、工业和办公需求'
    if goal<=10000:return '梳理通勤与货运，解决拥堵路段'
    return '发展多中心城区，平衡交通、就业与服务承载力'

NUMBERS=('population','cash','balance','powerNeed','powerServed','income','tax','upkeep','interest','loan')
def integer(x):
    return type(x) is int and abs(x)<10**13

def stamp():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def passed(s):
    return (all(integer(s.get(k)) for k in NUMBERS[:5]) and s['population']>0 and s['cash']>=0
            and s['balance']>=0 and s['powerServed']>=s['powerNeed']>0 and s.get('shortages')==[])

def next_stage(floor):
    return next((n for n in STAGES if n>floor),floor+50000)

def clean_milestone(m):
    if not isinstance(m,dict):return {}
    index=m.get('achievedIndex')
    current=m.get('achieved') or {}
    future=m.get('next') or {}
    if not isinstance(current,dict) or not isinstance(future,dict) or not integer(index) or index<0:return {}
    base=current.get('totalXpRequired',0 if index==0 else None)
    result={'level':index}
    if integer(base) and base>=0:
        result['base']=base
        if integer(future.get('totalXpRequired')) and future['totalXpRequired']>base and future.get('index')==index+1:
            result.update(next=index+1,threshold=future['totalXpRequired'])
    if integer(m.get('totalXp')):result['xp']=m['totalXp']
    return result

class Roadmap:
    def __init__(self):
        self.latest={}
        self.at=''
        self.level={}
        self.advances=[]
        self.earned=[]
        self.recent=[]
        self.samples=set()
        self.confirmations=0
        self.requests=0
        self.review_level=False

    @property
    def target(self):
        return next_stage(self.earned[-1]['goal'] if self.earned else 0)

    def milestone(self,raw):
        new=clean_milestone(raw)
        if not new or new['level']<self.level.get('level',0):return
        if self.level and new['level']>self.level['level']:
            self.review_level=True
            self.advances.append(dict(level=new['level'],at=stamp()))
        if new['level']==self.level.get('level'):
            new['xp']=max(self.level.get('xp',0),new.get('xp',0))
        self.level=new

    def refresh(self,reading):
        self.latest=reading['city'].copy()
        self.at=reading['at']
        if integer(reading.get('xp')):self.level['xp']=reading['xp']

    def accept(self,key,city,at=None):
        """Only a complete, fresh, authenticated timed advance can change the streak."""
        if not isinstance(key,str) or not re.fullmatch('[a-f0-9]{32}',key) or key in self.samples:return False
        if not isinstance(city,dict) or not all(integer(city.get(k)) for k in NUMBERS[:3]):return False
        self.samples.add(key)
        self.at=at or stamp()
        self.latest=city.copy()
        ok=passed(city)
        self.recent=(self.recent+[dict(at=self.at,population=city['population'],balance=city['balance'],ok=ok)])[-REQUIRED:]
        self.confirmations=self.streak()
        while self.confirmations>=REQUIRED:
            self.earned.append(dict(goal=self.target,at=self.at,population=city['population'],balance=city['balance']))
            self.confirmations=self.streak()
        self.requests=0
        return True

    def streak(self):
        n=0
        for row in reversed(self.recent):
            if not row.get('ok') or row['population']<self.target:break
            n+=1
        return n

    def view(self):
        if not self.latest and not self.level:return None
        goal=self.target
        return dict(target=goal,upcoming=next_stage(goal),required=REQUIRED,streak=self.confirmations,
                    at=self.at,current=self.latest,level=self.level,earned=self.earned[-32:],focus=focus(goal),upgrades=self.advances[-32:],
                    recent=self.recent,receipts=len(self.samples))

    def summary(self):
        v=self.view()
        if not v:return ''
        lv=self.level
        text=f'当前人口目标 {self.target} 人，连续验收 {self.confirmations}/{REQUIRED}。须入住达标、现金和月结余非负、电力满足、水电排污无短缺。每次成功推进计一次，达标自动进入下一阶段。'
        text+=focus(self.target)+'。'
        if 'threshold' in lv:
            text+=f"游戏里程碑 {lv['level']} → {lv['next']}，XP {lv.get('xp','待查')}/{lv['threshold']}。"
        if self.review_level:text+='本阶段刚刚升级，优先核对解锁项和发展点，评估后再投资。'
        if 'threshold' not in lv or lv.get('xp',0)>=lv['threshold']:
            text+='请调用 get_progression 核实游戏里程碑与新解锁项目，按可用发展点、土地和实际需求重新分工。'
        if self.earned:text+=f"已通过 {self.earned[-1]['goal']} 人阶段，停止重复验收旧目标。"
        if self.latest and not passed(self.latest):
            text+='优先排除已证实的财务或供给障碍，不停下可并行的安全扩建。'
        return text

    def instruction(self):
        text=self.summary()
        if not text:return ''
        text+='市长负责拆分本阶段可并行、可量化的项目，指明负责局和验收标准。达标后更新在办项目，不复用旧目标。'
        if self.requests>=5:
            text+='本阶段已经多次决策，优先实施已有方案或换址，核对变化后适时推进游戏并验收，避免重复侦查。'
        return text

    def restore(self,data):
        if not isinstance(data,dict):return
        for row in data.get('receipts',[]):
            if isinstance(row,dict):self.accept(row.get('key'),row.get('city'),row.get('at'))
        self.milestone(data.get('milestone'))

    def save(self,path,owner):
        payload=dict(public=public(self.view()),owner=owner,keys=sorted(self.samples))
        temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(payload,ensure_ascii=False),'utf8')
        temp.replace(path)

    def load(self,path,owner):
        if not path.is_file():return
        data=json.loads(path.read_text('utf8'))
        if data.get('owner')!=owner:return
        view=public(data.get('public'))
        if not view:return
        keys=set(data.get('keys',[]))
        if len(keys)!=view['receipts'] or len(keys)<len(self.samples):return
        if any(not isinstance(k,str) or not re.fullmatch('[a-f0-9]{32}',k) for k in keys):return
        self.samples=keys
        self.latest=view['current']
        self.level=view['level']
        self.earned=view['earned']
        self.at=view['at']
        self.advances=view['upgrades']
        self.recent=view['recent']
        self.confirmations=self.streak()


def public(raw):
    if not isinstance(raw,dict):return None
    def numbers(src,names):
        return {k:src[k] for k in names if integer(src.get(k))}
    def date(src):
        s=src.get('at','')
        return s if isinstance(s,str) and re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d',s) else ''
    result=numbers(raw,('target','upcoming','required','streak','receipts'))
    if len(result)!=5:return None
    result['focus']=focus(result['target'])
    result['upgrades']=[dict(level=r['level'],at=date(r)) for r in raw.get('upgrades',[])[-32:] if isinstance(r,dict) and integer(r.get('level'))]
    s=raw.get('current',{})
    result.update(at=date(raw),current=numbers(s,NUMBERS),level=numbers(raw.get('level',{}),('level','xp','next','threshold','base')))
    result['current']['shortages']=[k for k in ('水','电','排污') if k in (s.get('shortages') or [])]
    for name,limit in [('earned',32),('recent',3)]:
        result[name]=[dict(numbers(r,('population','balance','goal')),at=date(r),**({'ok':r.get('ok') is True} if name=='recent' else {}))
                      for r in raw.get(name,[])[-limit:] if isinstance(r,dict)]
    return result
