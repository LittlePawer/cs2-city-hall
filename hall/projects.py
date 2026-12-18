"""Session-scoped view of the mayor's native AIRI tasks. No game writer or model calls."""
import json
import re
from collections import deque

# code -> (lead, public metric, direction). A task status is distinct from a measured outcome.
TRACKS={
 '住房':('planning','常住人口',1),
 '就业':('economy','缺初级工人警报',-1),
 '清运':('sanitation','垃圾堆积警报',-1),
 '电力':('utility','供电相关警报',-1),
 '水务':('utility','供排水警报',-1),
 '交通':('transport','交通相关警报',-1),
 '民生':('welfare','噪声与维护警报',-1),
 '服务':('services','公共服务警报',-1),
 '财政':('finance','月度结余',1),
 '市场':('market','客源警报',-1),
}
ALERTS={'就业':{'缺初级工人'},'清运':{'垃圾堆积'},'电力':{'供电警报','发电不足','电线未接通'},
        '水务':{'供排水'},'民生':{'维护不足','噪声污染'}}
TASK_TOOLS=('todos_add','todos_get_remaining','todos_get_all','todos_complete','todos_remove')
REVIEW=('同一轮可推进多个独立项目。每个项目分别记录基线、动作、实测和撤回条件。'
        '只在检验同一因果关系时隔离变量，多个因素变化时只报告共同变化，禁止将合并效果归功于某一项。')
AGENDA=('你在主持一个包含多个并行项目的城市计划。'+REVIEW+
 '优先延续未完项目。首次接管时先查一次 todos_get_remaining，保留旧任务。若有多处独立问题，立即用一次 todos_add 的 todos 数组登记或补齐多个不同的项目。'
 '每个标题必须为【类别】加上简短的公开具体目标，description 写依据、下一步、验收及撤回条件。类别和复查指标为'
 +'、'.join(k+'（'+v[1]+'）' for k,v in TRACKS.items())+'。例如【清运】核实堆积地段的收运通路。'
 '先复用已登记任务，不要重复开单。不同项目可同轮分批实施，查询尽量并行。'
 '在同一次 set_simulation advance 前，对条件成熟的独立项目分别执行实际操作。不要只动一个税率就等待。'
 '逐笔核实总开支与后续维护、现金、供电供水和前置条件。依赖或争用同一资金、地块、服务和同一政策时依序核实回执，'
 '暂缓冲突项并继续其他项目。不为凑数花钱或改政策。查询、立项、推进时间都不算施工。'
 '推进后核对每个项目，按需要重新查全市 list_notifications。用 todos_complete 逐项注明实际结果再结项，'
 '缺证据时保留在办。裁决中分项目简述已执行、阻塞原因与下一步。')
# Only adapt the known unattended template in this relay. Preserve all other player requests and guards.
TEMPLATE={
 'Choose one measurable goal.':'Choose a measurable goal per project. Advance several independent projects in this city plan together.',
 'Use set_simulation advance to test a small change, then read the new figures.':'Use set_simulation advance after implementing compatible changes, then verify each project.',
 'Aim for 8 tool calls per stage.':'Batch independent reads and reuse results across projects.',
 'for your current goal.':'for each active project.',
}
LESSONS={'一次只改一个因素，复测迁入和有效税基。':'同一因果试验隔离变量，复测迁入和有效税基，其他独立项目可同步推进。',
         '下一步只做一个可检验的小改动，给出复查时间与停止条件。':'每个项目各做可检验的改动，分别给出复查时间与停止条件。'}
def align(text):
    for src,dst in LESSONS.items():
        text=text.replace(src,dst)
    return text

def adapt(msg,style=None):
    role=msg.get('role')
    if role not in ('user','tool'):
        return msg
    def edit(body):
        if not isinstance(body,str):
            return body
        if role=='tool':
            return align(body)
        if not all(s in body for s in ('Choose one measurable goal.', 'Keep the clock paused for planning.',
            'Before spending check get_budget summary', 'Use read_city_skills with multiple ids together')):
            return body
        if style:
            from strategy import mission
            body=mission(body,style)
        for src,dst in TEMPLATE.items():
            body=body.replace(src,dst)
        return body
    content=msg.get('content')
    if isinstance(content,list):
        changed=[dict(q,text=edit(q['text'])) if isinstance(q,dict) and 'text' in q else q for q in content]
    else:
        changed=edit(content)
    return dict(msg,content=changed) if changed!=content else msg

def decode(raw):
    if isinstance(raw,list) and raw and all(isinstance(x,dict) and 'text' in x and 'id' not in x for x in raw):
        raw=''.join(x['text'] for x in raw if isinstance(x['text'],str))
    if isinstance(raw,str) and len(raw)<2000000:
        try: return json.loads(raw)
        except ValueError:return None
    return raw

def number(n):
    return type(n) in (int,float) and abs(n)<1e14

def measure(key,state,alert,turn):
    if key in ('住房','财政'):
        v=(state or {}).get('population' if key=='住房' else 'balance')
        return v if number(v) else None
    if not alert or alert.get('turn')!=turn or alert.get('filtered'):
        return None
    hits=[i['count'] for i in alert['items'] if (i['label'] in ALERTS[key] if key in ALERTS else i['dept']==TRACKS[key][0])]
    if alert.get('complete') and alert.get('total')==sum(i['count'] for i in alert['items']):
        return sum(hits)
    return None

def classify(name,args):
    if name=='set_budget' and args.get('kind')!='service':return '财政'
    if name in ('add_transit_line','remove_transit_line','replace_road_type','set_road_features'):return '交通'
    if name in ('purchase_development_node','buy_tiles'):return None
    what=' '.join(str(args.get(k,'')) for k in ('name','zone','prefab','service')).lower()
    for pat,key in [(r'residential|housing','住房'),(r'wastewater|sewage|water|drain','水务'),
                    (r'garbage|landfill|recycl|incinerat|waste','清运'),(r'electri|volt|power|windturbine|transformer','电力'),
                    (r'road|street|highway|transport|tram|train|bus|metro|parking','交通'),
                    (r'medical|hospital|school|police|fire|clinic|cemetery|education|health|post','服务'),
                    (r'commercial|hotel','市场'),(r'industrial|office','就业'),(r'park\b|recreation','民生')]:
        if re.search(pat,what):return key
    return None

def confirmed(name,args,v):
    if not v or v.get('error') or any(v.get(k) is False for k in ('success','placed','built','applied','changed','purchased')):
        return False
    if name=='zone':
        return number(v.get('cellsChanged')) and v['cellsChanged']>0
    if name=='set_budget':
        field={'tax':'appliedRate','service':'appliedPercent','fee':'newFee','loan':'amount'}.get(str(args.get('kind')))
        src=v.get('currentLoan') if field=='amount' else v
        return isinstance(src,dict) and number(src.get(field)) and src[field]==args.get('value')
    if name=='set_policy':
        return type(v.get('active')) is bool and v['active']==args.get('active')
    if name in ('place_building','build_network'):return v.get('placed') is True or v.get('built') is True
    return any(v.get(k) is True for k in ('success','built','applied','changed','purchased','created','removed','upgraded'))

# Only publish a short, explicitly public Chinese heading. Native descriptions, reasons and IDs of game objects stay private.
def fee_label(text):
    if re.search(r'电力收费|供电收费|电费|电价|electricity\s*fee',text,re.I):
        return 'Electricity'
    if re.search(r'水费|供水收费|水价|water\s*fee',text,re.I):
        return 'Water'
    return ''

def heading(text):
    raw=text.strip()
    if re.search(r'实[际测]入住|入住转化',raw) and re.search(r'跟踪|复测|观察',raw):return '跟踪住宅需求能否转化为实际入住'
    if re.search(r'TaxOffice|办公税',raw,re.I) and re.search('核|原因|排查',raw):return '核查办公税收与办公用地占用情况'
    if re.search('垃圾堆积',raw) and re.search('触发|跟踪|监测',raw):return '监测垃圾堆积与清运处置条件'
    label=title(raw)
    if label:return label
    head=re.split('[：:，。；/]',raw)[0].strip()
    if title(head):return title(head)
    prefix=re.match(r'[\u3400-\u9fff]{2,24}',head)
    return title(prefix[0]) if prefix else ''

def title(s):
    if not isinstance(s,str) or not re.fullmatch(r'[\u3400-\u9fff0-9 .％%+→，、。·（）()－—\-]{1,42}',s.strip()):
        return ''
    return s.strip() if not re.search(r'\d{7,}',s) else ''

def public(rows):
    out=[]
    for r in rows:
        if not isinstance(r,dict) or not isinstance(r.get('key'),str) or r['key'] not in TRACKS or type(r.get('id'))!=int:
            continue
        item={'id':r['id'],'key':r['key'],'title':title(r.get('title'))}
        for field in ('start','end','base','baseAt','value','readAt','lastWrite','writes','failed','review','mixedAt'):
            if number(r.get(field)):item[field]=r[field]
        if r.get('state') in ('open','closed','removed'):
            item['state']=r['state']
        if r.get('indicator') in ('Wellbeing','TaxOffice'):item['indicator']=r['indicator']
        if r.get('fee') in ('Electricity','Water'):item['fee']=r['fee']
        if r.get('verb') in ('预算调整','设施建设','分区变更','网络施工','政策调整','其他工程'):
            item['verb']=r['verb']
        out.append(item)
    return out

class Portfolio:
    def __init__(self):
        self.tasks={}
        self.recent=deque(maxlen=4)
        self.changes=0
        self.uncertain=False
        self.checked=False
        self.latest={}

    def opened(self):
        return [r for r in self.tasks.values() if r['state']=='open']

    def view(self):
        return public(self.opened()+list(reversed(self.recent)))

    def restore(self,rows):
        for r in reversed(public(rows)):
            if r.get('state')=='open':self.tasks[r['id']]=r
            elif r.get('state') in ('closed','removed'):self.recent.append(r)

    def tasks_result(self,tool,args,raw,turn,state,alert):
        data=decode(raw)
        if tool in ('todos_add','todos_get_remaining','todos_get_all'):
            if not isinstance(data,list):return
            if tool!='todos_add':self.checked=True
            for item in data:
                if not isinstance(item,dict) or type(item.get('id'))!=int or item['id']<1:continue
                ident=item['id']
                if item.get('isComplete') is True:
                    self.finish(ident,'closed',turn)
                    continue
                match=re.match(r'^\s*[\[【](\w{2})[\]】]\s*(.*)',str(item.get('title','')))
                if not match or match[1] not in TRACKS:continue
                key=match[1]
                if ident in self.tasks:
                    old=self.tasks[ident]
                    if old['key']==key and not old.get('title'):old['title']=heading(match[2])
                    continue
                if any(r['id']==ident for r in self.recent):continue
                base=measure(key,state,alert,turn)
                r=dict(id=ident,key=key,title=heading(match[2]),start=turn,state='open',writes=0,failed=0)
                if fee_label(match[2]):r['fee']=fee_label(match[2])
                if key=='民生' and re.search(r'wellbeing|福祉|幸福',match[2],re.I):
                    r['indicator']='Wellbeing'
                if key=='财政' and re.search(r'TaxOffice|办公税',match[2],re.I):
                    r['indicator']='TaxOffice'
                if r.get('indicator'):
                    sample=self.latest.get(r['indicator'])
                    base=sample[1] if sample and sample[0]==turn else None
                if base is not None:r.update(base=base,baseAt=turn)
                self.tasks[ident]=r
            if tool=='todos_get_remaining' and self.uncertain:
                # An absent item can have been removed or completed. Keep it unconfirmed.
                self.uncertain=not all(any(isinstance(x,dict) and x.get('id')==i for x in data) for i in self.tasks)
            elif tool=='todos_get_all':self.uncertain=not all(any(isinstance(x,dict) and x.get('id')==i for x in data) for i in self.tasks)
            return
        ids=args.get('ids' if tool=='todos_remove' else 'items')
        if not isinstance(ids,list):return
        ids=[i.get('id') if isinstance(i,dict) else i for i in ids]
        if type(data)!=int or len(ids)!=data or not all(type(i)==int for i in ids) or len(set(ids))!=len(ids):
            self.uncertain=True
            return
        for ident in ids:self.finish(ident,'closed' if tool=='todos_complete' else 'removed',turn)

    def finish(self,ident,status,turn):
        r=self.tasks.pop(ident,None)
        if r:
            r.update(state=status,end=turn)
            self.recent.append(r)

    def write(self,name,args,result,turn):
        key=classify(name,args)
        ok=confirmed(name,args,result)
        if ok:self.changes+=1
        possible=[r for r in self.opened() if r['key']==key]
        if name=='set_budget' and args.get('kind')=='fee' and args.get('name') in ('Electricity','Water'):
            explicit=[r for r in self.opened() if r.get('fee')==args['name']]
            if explicit:possible=explicit
        if len(possible)!=1:return
        r=possible[0]
        if not ok:
            r['failed']+=1
            return
        r.update(writes=r['writes']+1,lastWrite=turn,verb={'set_budget':'预算调整','set_policy':'政策调整','zone':'分区变更',
                 'build_network':'网络施工','place_building':'设施建设'}.get(name,'其他工程'))

    def statistic(self,key,value,turn):
        if key=='budget':
            key='TaxOffice'
            income=value.get('income')
            if not isinstance(income,dict):return
            value={'current':income.get(key)}
        if key not in ('Wellbeing','TaxOffice') or value.get('parameter',0)!=0 or not number(value.get('current')):return
        self.latest[key]=(turn,value['current'])
        for r in self.opened():
            if r.get('indicator')!=key:continue
            if 'base' not in r:r.update(base=value['current'],baseAt=turn)
            elif turn>r['baseAt']:r.update(value=value['current'],readAt=turn)

    def observe(self,turn,state=None,alert=None):
        for r in self.opened():
            if r.get('indicator'):continue
            v=measure(r['key'],state,alert,turn)
            if v is None:continue
            if 'base' not in r:
                r.update(base=v,baseAt=turn)
            elif turn>r['baseAt']:
                r.update(value=v,readAt=turn)

    def advance(self,turn,state):
        for r in self.opened():
            v=measure(r['key'],state,None,turn) if not r.get('indicator') else None
            if v is not None and 'base' in r:
                r.update(value=v,readAt=turn)
            r['review']=turn
            if self.changes>1:r['mixedAt']=turn
        self.changes=0

    def brief(self):
        # No model-written text in instructions. Keys, counters and native todo IDs only.
        return [{k:v for k,v in r.items() if k!='title'} for r in public(self.opened())]

    def scheduling(self,alert,turn):
        if not alert or not alert.get('complete') or alert.get('turn',0)<turn-1:return ''
        active={r['key'] for r in self.opened()}
        closed={r['key'] for r in self.recent if r.get('end',0)>=turn}
        options=[]
        for k,task in [('清运','定位堆积街区并核实收运路线'),('电力','查明断点与受影响建筑'),('就业','核对工人缺口与住宅通勤'),
                       ('交通','定位并处理交通阻点'),('水务','核实供排水缺口'),('服务','查明急需的公共服务'),
                       ('民生','核对维护与噪声位置'),('市场','定位客源不足的场所')]:
            n=measure(k,None,alert,alert['turn'])
            if n and k not in active|closed:options.append(f'【{k}】{task}（上次查到{n}处警报）')
        if not options:return ''
        if len(active)<2 and len(active)+len(options)>=2:
            return ('本轮执行多项目施政。还有独立且未立项的问题。下一步请先用一次 todos_add 把可分别处理的事项分成多个待办，'
                    '让在办项目覆盖至少两类实际需求。不要把全部问题塞入同一标题，也不要只登记财税试验。'
                    '按实况选取并细化下列候选，标题用【类别】加中文短句，数字写入描述。'+'、'.join(options)+
                    '。立项后马上按项目核地址和工具前提，推进能安全执行的步骤。受阻就写明缺口，不能乱建。')
        return '在办项目要逐项推进。未立项的其他需求可选择补充。'+'、'.join(options)+'。'

    def instructions(self):
        items=self.brief()
        return ((AGENDA.replace('首次接管时先查一次 todos_get_remaining，保留旧任务。','') if self.checked else AGENDA)+'本局已登记的在办任务为'+json.dumps(items,ensure_ascii=False,separators=(',',':'))+
                ('。上次批量办结回执不完整，请先以 todos_get_all 核对。' if self.uncertain else '')+
                '。id 是待办编号，base/value 为基线和最近复查值。待办办结不等同于指标改善。')
