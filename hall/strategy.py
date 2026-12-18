"""Local governance priorities and compact numeric site evidence. Never issues game calls."""
import hashlib
import json
import math
import re
import secrets
from projects import confirmed, number
import frontage

LABEL={'cautious':'保守型','balanced':'均衡型','aggressive':'进取型'}
WORKS=('zone','build_network','place_building')
FLOOR=100000
OBJECTIVE='Success means occupied homes, accessible jobs, reliable utilities and recurring surplus for three consecutive readings.'
PRIORITIES={
    'cautious':'先稳住供给和经常收支。优先修复现有设施和盘活存量。赤字时仅做刚需或低风险、可负担的补缺，核算新增维护费。',
    'balanced':'兼顾入住、就业和现金流。按实测需求小步扩建，核对上一片的入住与维护负担，再决定下一片。',
    'aggressive':'首要任务是尽快增加实际入住人口、可达岗位和有效税基。可承受短期赤字，连续盈余是长期目标，不必等转盈再扩建。保留十万现金，计入同期项目、亏损和新增维护，不借贷，不透支水电排污，不拆改已有住宅和已划地。'
}
FOCUS={
    'planning':'每轮给市长首选和备选。依据路段和可用地提出具体位置、方向、规模、造价依据或待核的价格、预期收益及失败替代。优先沿现有道路划新住宅，缺街面时考虑可负担的短支路。缺证据只指出最少的补查，不编造坐标和成本。',
    'finance':'给出扣除储备、近期亏损和已承诺支出后的可投资金额，列出可承受的扩建组合，不能仅凭月赤字否决投资。',
    'audit':'审查几轮没有新分区、修路或建楼。批准、查询、调预算或零格不算落地。指出可改选的地段或解除阻塞所需的具体动作。',
    'market':'根据各密度需求和实际吸纳给出应试建的业态，分清已划未占与可新划街面。',
    'transport':'配合发展局，指出有通勤价值的已有路段或可连接的短支路，核实两端和通行条件。'
}
BUILD=('在本轮推进时间之前，优先把一个增长项目做到有游戏回执，再并行处理独立项目。缺工或住宅需求旺时先开一小片可负担住宅，缺岗位才配就业。'
 '旧待办中定位已划未占住宅只是诊断，绝不构成新划区的前提。跳过重复定位和无关普查。'
 '一次并行补齐缺少的 list_zone_types、map_text、list_networks(kind=road)、局部 get_zone_counts，复用已有读数。'
 '在自有、可建、通水电的可划直路两侧比较候选，避开交叉口和原有用地。已划未占格不可重划，局部差值不保证连片。'
 '满足前提立即用 zone 沿空白街面试一块连续矩形（例如沿路32米、进深24米，按实际路宽、方向调整中心和旋转），核实 cellsChanged。'
 '划区中心绝不能放在路中线。自直路中点沿法向移到一侧，距离为路宽一半加矩形进深一半。例如路宽16、进深24，中心要离路中线20米。'
 '零格就换另一侧、位置或方向，禁止原样重试。两次零格后停止逐圈查询，直接评估在自有空地连通短支路的价格和许可，或试已核实的另一侧空街面。施工后推进再复查入住、岗位、收入和服务。'
 '若缺需求、断供、预算不足或无合法用地，先解决具体障碍，说明替代项目和复查条件，不强行施工。')
def policy(style,role=None):
    text='本届执政风格为'+LABEL[style]+'。'+PRIORITIES[style]
    if style=='aggressive':
        text+=FOCUS.get(role,'结合本局职责给出能支持新增入住的措施或具体风险。') if role else BUILD
    return text

def mission(text,style):
    if style=='aggressive':
        return text.replace(OBJECTIVE,'Grow occupied homes, accessible jobs and the tax base now. Maintain utilities and a 100000 cash reserve. Work toward recurring surplus over time.')
    if style=='balanced':
        return text.replace(OBJECTIVE,'Balance new occupied housing and accessible jobs with reliable utilities and sustainable finances.')
    return text

def digest(owner):
    return hashlib.sha256(owner[0].encode('ascii')).hexdigest()

def load_style(path,owner):
    if path and owner:
        try:
            s=json.loads(path.read_text('ascii'))
            if isinstance(s,dict) and s.get('owner')==digest(owner) and s.get('style') in LABEL:
                return s['style']
        except (OSError,ValueError,TypeError):
            pass
    return 'balanced'

def save_style(path,owner,style):
    if path:
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(owner=digest(owner),style=style)),encoding='ascii')
        tmp.replace(path)

def revision():
    return secrets.token_hex(12)

def compact(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':'))

def coords(d,*keys):
    if isinstance(d,dict) and all(number(d.get(k)) and abs(d[k])<=50000 for k in keys):
        return [round(d[k],2) for k in keys]

def map_brief(raw):
    if isinstance(raw,list):
        raw=''.join(i['text'] for i in raw if isinstance(i,dict) and isinstance(i.get('text'),str))
    if not isinstance(raw,str) or len(raw)>64000:return
    if raw.startswith('"'):
        try:raw=json.loads(raw)
        except ValueError:return
    if not isinstance(raw,str) or not raw.startswith('MAP_TEXT v1 '):return
    frame=re.search(r'frame origin_world=\((-?[\d.]{1,10}),(-?[\d.]{1,10})\) axes=\(\+x,\+z\) unit=m quantum_m=([\d.]{1,8})',raw)
    limits=re.search(r'water=([\d.]{1,6})% owned=([\d.]{1,6})% candidate_buildable=([\d.]{1,6})%',raw)
    if not frame or not limits:return
    try:
        x,z,q=map(float,frame.groups())
        ratios=list(map(float,limits.groups()))
        if not (0<q<=100 and max(abs(x),abs(z))<=50000 and 0<=min(ratios)<=max(ratios)<=100):return
        roads=[]
        for a,b,c,d in re.findall(r'\broad [^\n]{1,205}?zonable=true [^\n]{1,90}?line=\[\((-?\d{1,5}),(-?\d{1,5})\),\((-?\d{1,5}),(-?\d{1,5})\)\]',raw):
            roads.append([round(x+int(a)*q,2),round(z+int(b)*q,2),round(x+int(c)*q,2),round(z+int(d)*q,2)])
            if len(roads)==5:break
        return {'中心米':[x,z],'水面自有可建占比':ratios,'量化可划路段起止米':roads}
    except ValueError:return

def roadside(edge):
    # Midpoint +/- unit normal times the two half widths. Never extrapolate curved roads.
    x,z,u,v,w=edge
    length=math.hypot(u-x,v-z)
    if length<max(64,32+2*w) or not 0<w<=48:return
    dx,dz=(u-x)/length,(v-z)/length
    if min(abs(dx),abs(dz))>0.01:return
    y=(w+24)/2
    a,b=(x+u)/2,(z+v)/2
    return {'路中点':[round(a,2),round(b,2)],'路宽':w,'旋转':90 if abs(dx)<0.01 else 0,
            '两侧参考中心':[[round(a+sign*dz*y,2),round(b-sign*dx*y,2)] for sign in (1,-1)]}

class Sites:
    def __init__(self):
        self.cache={}
        self.misses=[]
        self.rejected=[]
        self.lots=None
        self.reads={}
        self.works=0
        self.budgets=0

    def observe(self,turn,name,args,v,raw):
        if name in WORKS:
            if confirmed(name,args,v):
                self.works+=1
                if name=='build_network':
                    self.rejected.clear()
                self.cache.clear()
                self.reads.clear()
            elif name=='zone' and coords(args,'x','z'):
                if v.get('cellsChanged')==0 and coords(args,'width','depth') and number(args.get('rotation',0)):
                    patch=(*coords(args,'x','z','width','depth'),args.get('rotation',0))
                    self.rejected=(self.rejected+[(turn,patch)])[-16:]
                self.misses=(self.misses+[(turn,coords(args,'x','z'))])[-4:]
            return
        if name=='set_budget':
            self.budgets+=int(confirmed(name,args,v))
            return
        if name in ('get_demand','get_zone_counts','get_budget','list_networks','map_text','get_services','get_labor','list_notifications','list_zone_types'):
            self.reads[name]=self.reads.get(name,0)+1
        sample=None
        if name=='map_text':
            sample=map_brief(raw)
        elif name=='list_networks' and v.get('kind')=='road' and isinstance(v.get('networks'),list):
            edges=[]
            for e in v['networks'][:64]:
                if not isinstance(e,dict) or not isinstance(e.get('road'),dict) or e['road'].get('zonable') is not True:continue
                start,end,width=coords(e.get('start'),'x','z'),coords(e.get('end'),'x','z'),coords(e,'widthM')
                if start and end and width:
                    edge=start+end+width
                    if number(e.get('length')) and abs(e['length']-math.dist(start,end))>0.5:continue
                    edges.append(edge)
                if len(edges)==12:break
            if edges:
                sample={'可划路段起止及路宽米':edges[:6]}
                hints=[h for edge in edges if (h:=roadside(edge))][:3]
                if hints:sample['沿路32进深24的几何示例_须复核空地']=hints
        elif name=='get_zone_counts' and coords(args,'x','z','radius'):
            pair=coords(v,'zonableCells','zonedCells')
            if pair and pair[0]>=pair[1]>=0:
                sample={'中心及半径米':coords(args,'x','z','radius'),'可见格减已划格':pair[0]-pair[1]}
        if sample:
            key=(name,compact(sample))
            self.cache.pop(key,None)
            self.cache[key]={'轮次':turn,**sample}
            while len(self.cache)>12:self.cache.pop(next(iter(self.cache)))

    def update_lots(self,turn,data):
        self.lots=None
        self.rejected=[(t,patch) for t,patch in self.rejected if 0<=turn-t<=3]
        if data:
            self.lots=frontage.survey(*data,misses=[p for _,p in self.rejected])

    def evidence(self,turn):
        if self.lots is not None:
            return {'逐格核对':frontage.recommendations(self.lots)}

        items=[]
        for name,maxn in [('map_text',2),('list_networks',2),('get_zone_counts',4)]:
            items.extend([v for (k,_),v in self.cache.items() if k==name and 0<=turn-v['轮次']<=2][-maxn:])
        misses=[xy for t,xy in self.misses if 0<=turn-t<=2]
        return {'选址线索':items,'未确认成功的划区中心':misses,'口径':'世界坐标 x,z。路段端点不保证直线或空白。坐标示例仅供核验，须避开已有分区、建筑、路口和污染。地图有量化误差。差值可能包含受阻、重叠格。旧轮仅供选址。'}

    def close(self,prior):
        idle=0 if self.works else prior+1
        record=dict(works=self.works,idle=idle,budgets=self.budgets)
        self.works=self.budgets=0
        self.reads.clear()
        return record

def streak(history):
    total=0
    for row in history:
        if 'idle' in row:return total+row['idle']
        if any(w in label for label in [row['action'],*row.get('events',[])] for w in ('调整分区','铺设路网','增建设施')):break
        total+=1
    return total

def progress(state,idle,budgets,target=None):
    cash=(state or {}).get('cash')
    pop=(state or {}).get('population')
    goal=500 if pop is None or pop<500 else (pop//1000+1)*1000
    brief={'下个人口目标':target or goal,'连续无施工回执轮数':idle,'近三轮已调财税次数':budgets}
    if cash is not None:brief['扣十万后毛额度_未计亏损维护和已承诺支出']=max(0,cash-FLOOR)
    return brief

def mayor_strategy(hall):
    text=policy(hall.style)
    if hall.sites.lots is not None:
        if hall.style!='aggressive':
            return text+frontage.recommendations(hall.sites.lots)
        text=text.replace(BUILD,'优先增加有实际入住和通勤价值的住宅，供给不足时先恢复服务。施工项目与其他独立项目可同轮实施。已有逐格候选，不需要重复测量所有道路。')
    if hall.style!='aggressive':return text
    sites=hall.sites
    idle=0 if sites.works else streak(hall.history)
    count=sites.budgets+sum(row.get('budgets',int('预算' in row['action'] or '税率' in row['action'])) for row in list(hall.history)[:3])
    text+=compact(progress(hall.state,idle,count,hall.plan.target))
    if idle>=3:text+='已连续三轮以上没有施工回执。本轮首项裁决必须是具体扩建动作或先排除明确的施工障碍，不能只查账、立项、调预算或等待。'
    if count:text+='财税试验冷却中，三轮内不要重复调参，除非有断供等实测紧急风险。'
    if len([1 for t,_ in sites.misses if hall.counter+1-t<=2])>=2 and not sites.works and not (sites.lots and sites.lots['lots']):
        text+='近期多处划区无成功回执。优先解除街面不足。停止在路中线或同一排保护格试错。若无证据证明现成街面可用，请查短路价格、两个端点和自有土地，在安全可负担时先用 build_network 打通新街面。'
    if sites.works:text+='本阶段已有施工回执。核对后推进，避免重复建设。'
    if sites.reads:text+='本阶段已查次数（只补直接影响决策的缺项）'+compact(sites.reads)
    return text+'。近期实测供选址参考。'+compact(sites.evidence(hall.counter+1))
