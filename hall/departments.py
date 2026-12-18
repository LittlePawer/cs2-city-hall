"""Cabinet mandates and a restricted observation vocabulary for game readouts."""
from collections import Counter
import re
from indicators import STATS, number

ROLES = {
 'finance':('财政局','cs2-treasury','medium','负责四类应税收入、补贴、服务收费、债务利息与经常收支。给出可承受投资额和回本条件，对高风险扩建提出更便宜的替代项目。区分补贴、升级奖励与经常收入，不要把赤字当全面停建的理由。'),
 'planning':('城市发展局','cs2-occupancy','medium','你负责主动扩建，为新增居民和有效税基争取投资。每轮都提出一个具体增长方案。利用路边空地、小片住宅、补路或新街区，说明选址依据、规模、前置条件与预计代价。结合市场建议、地块许可、里程碑、发展点和解锁条件，与财政局讨论不扩建的机会成本。未占用分区格不等于空置住宅。如果缺地图，要求核查哪个地块，不能捏造坐标。'),
 'market':('市场研究局','cs2-occupancy','medium','统筹住宅三种密度、商业、工业、办公与仓储的需求。比较不同轮真实采样、正负因素和已划未占用地块。结合企业、贸易、客流和住宿调查市场，查清无访客是何种场所，勿直接推断缺游客。每轮给发展局一个增长机会或更合适的替代方案，指出不发展的代价、试点条件和观察指标。'),
 'economy':('经济与就业局','cs2-occupancy','medium','你为企业和劳动者负责。结合各学历空岗、缺工警报、失业率和通勤判断缺人、错配或可达性问题。提出相应的引资或留人动作，向发展局明确所需住宅或岗位类型，质疑加剧缺工的扩区。'),
 'welfare':('民生局','cs2-occupancy','medium','代表居民，跟踪家庭财富、出生死亡、人口年龄、迁入迁出和未分类警报。排查警报、无家可归、幸福度、噪声、维护不足、租税负担、迁出和服务可达性。把最紧急的投诉交给具体部门，写明办结证据。游戏图标并非市民原话，不得编造投诉、满意度或地名。'),
 'sanitation':('环卫局',None,'medium','你负责垃圾、污染与清运。区分垃圾产生量与堆积警报，核实收运覆盖、车队和道路。比较调度、连接、服务范围和处理设施的成本，若仍有积压，要提出本轮能查证或执行的动作，不能止于观察。'),
 'utility':('能源与水务局','cs2-utilities','medium','保障供电、供水与排污。核实总量、警报和局部连接，对新增人口估算可用余量，要求补齐必要设施，反对造成断供的节约提案。'),
 'transport':('交通局','cs2-transit','medium','负责通勤、货运、清运路线、外联和公共交通。对照不同客货运输方式的运量，检查道路是否连通，明确起终点和待核路段，提出低成本路网方案，向发展局指出拥堵或断路风险。'),
 'services':('公共服务局',None,'medium','负责消防、救护与医疗、警察、教育、邮政、殡葬等公共服务。核对火灾、健康、安全、入学和覆盖警报，比较应急响应、外包与自建代价。明确优先保障哪项服务以及如何复查。'),
 'audit':('审计局','cs2-review','xhigh','逐个在办项目核实基线、实测值、副作用和未达标原因。标明共同影响，禁止混合归因。核对关键读数的新鲜度和缺项，独立核验上轮预测、实际结果和副作用。质疑不成立的因果关系，也要质疑长期搁置与反复查账，提出能区分方案的验证和撤回条件。'),
}
MONITOR = ('市政厅设财政、城市发展、市场研究、经济与就业、民生、环卫、能源与水务、交通、公共服务、审计十局。'
 '你是唯一执行者。每轮推进前优先并行取得本轮未查的全市 list_notifications（不加筛选）、get_labor、get_services、get_demand 和 get_zone_counts，市场研究局分析七类建筑需求和访客警报，发展局选址，经济与就业局核用工。按需查预算、发展点、客货流和福祉。统计字段用 Wellbeing、Unemployed、EducationCount、HomelessCount。分区未占用格不代表建成空房。定位到具体地段再按需用 probe_layer 核地价、噪声、污染与水源，抽样不能外推全市。仅使用已提供的工具，缺失时直接标明，已有本轮数据不重复查询。'
 '持续缺工、垃圾、噪声或服务短缺要查具体受影响对象，比较扩建与维持现状的成本，把条件成熟、互不冲突的项目放在同一轮分别实施，不因连续赤字机械冻结扩建。只在有证据时确认办结。')
CATEGORIES = [
 (r'missinguneducatedworkers','缺初级工人','economy'),
 (r'visitor|customer|client|touris|buyer|demand','访客与客源','market'),
 (r'worker|employ|labor|business','就业与企业','economy'),
 (r'mail|postal','邮政','services'),
 (r'resource|material|goods|freight','物资与货运','transport'),
 (r'garbage|wastecollection|trash|landfill','垃圾堆积','sanitation'),
 (r'noise','噪声污染','welfare'),
 (r'pollution|contaminat','环境污染','sanitation'),
 (r'electricitynotenoughproduction','发电不足','utility'),
 (r'powerlinenotconnected','电线未接通','utility'),
 (r'electric|power','供电警报','utility'),
 (r'sewage|water|drain','供排水','utility'),
 (r'lowmaintenance','维护不足','welfare'),
 (r'traffic|road|transport|congestion|parking|access','交通与通达','transport'),
 (r'fire|burn','消防','services'),
 (r'crime|police','治安','services'),
 (r'sick|health|ambulance|dead|hearse|hospital','医疗与殡葬','services'),
 (r'education|school|student','教育','services'),
 (r'abandon|collapse|housing','空置与房屋','planning'),
 (r'rent|homeless|unhappy','生活负担','welfare'),
]
PROBES=('probe_layer','get_budget','get_progression','list_tiles','get_services','get_labor','get_demand','get_zone_counts','get_statistics',
        'list_transit_lines','list_transit_stops','inspect_network_topology','list_networks','list_buildings')
def info(code):
    for pattern,label,dept in CATEGORIES:
        if re.search(pattern,code):
            return label,dept
    return '其他警报','welfare'


def alerts(value,args,at,turn):
    """Use game totals, not the truncated icons array. No user text, entity IDs or locations."""
    counts=value.get('countsByType')
    # The installed bridge counts the city before it applies detail filters.
    complete=isinstance(counts,dict) and all(type(n)==int and 0<=n<1000000 for n in counts.values()) and sum(counts.values())==value.get('total')
    rows=[dict(type=k,count=v) for k,v in counts.items()] if complete else value.get('topIssues')
    if not isinstance(rows,list) or value.get('error'):
        return None
    acc=Counter()
    for issue in rows:
        if not isinstance(issue,dict) or not isinstance(issue.get('type'),str):
            continue
        code=re.sub('[^a-z]','',issue['type'].lower()) or 'unknown'
        amount=issue.get('count')
        if code and type(amount)==int and 0<amount<1000000:
            acc[info(code)]+=amount
    filtered=not complete and bool(value.get('filterType') or any(v is not None and k not in ('limit','offset') for k,v in args.items()))
    total=value.get('total')
    return dict(at=at,turn=turn,filtered=filtered,complete=complete,total=total if type(total)==int and total>=0 else None,
                items=[dict(label=label,dept=dept,count=count) for (label,dept),count in acc.most_common()])


def specific(name,value,args,signals):
    if value.get('error'):
        return None
    if name=='probe_layer':
        layer=str(value.get('layer') or args.get('layer','')).lower()
        key=next((k for k in ('landValue','groundPollution','airPollution','noisePollution','groundWater','groundWaterPollution') if k.lower()==layer),None)
        levels=value.get('value')
        if not key or not isinstance(levels,dict) or not number(levels.get('mean')) or not number(value.get('sampleCount')) or value['sampleCount']<=0:
            return None
        summary=signals({k:levels.get(k) for k in ('min','max','mean')})
        return key,dict(summary,samples=value['sampleCount'],scope='指定区域抽样，不代表全市，禁止跨区域比较')
    if name=='get_statistics':
        stat=value.get('type') or args.get('type')
        param=value.get('parameter',args.get('parameter',0))
        if not isinstance(stat,str) or stat not in STATS or type(param)!=int or not number(value.get('current')):
            return None
        numbers=value.get('values')
        recent=[i for i in numbers if number(i)][-4:] if isinstance(numbers,list) else []
        return stat,dict(current=value['current'],parameter=param,recent=recent)
    if name=='get_budget':
        kind=args.get('kind','summary')
        key={'summary':'budget','tax':'taxes','service':'serviceBudgets','loan':'loans','fee':'fees'}.get(kind) if isinstance(kind,str) else None
        if not key:
            return None
        if key=='serviceBudgets':
            services={}
            for i in (value.get('services') or [])[:50]:
                if isinstance(i,dict) and re.fullmatch(r'[a-zA-Z &-]{1,50}',str(i.get('name',''))):
                    metrics=signals({k:i.get(k) for k in ('budgetPercent','efficiencyPercent','estimatedUpkeep','buildings')})
                    if metrics:
                        services[i['name']]=metrics
            return key,services
        return key,signals(value)
    if name=='get_zone_counts':
        data=signals(value)
        for zone,counts in (value.get('byZone') or {}).items():
            if re.fullmatch(r'[a-zA-Z0-9 -]{1,50}',zone):
                data.setdefault('byZone',{})[zone]=signals(counts)
        if not data:
            return None
        region=value.get('scope') or ('local' if any(k in args for k in ('x','z','radius')) else 'whole city')
        data['scope']='全市' if region=='whole city' else '局部'
        return (name if region=='whole city' else 'local_zone_counts'),data
    if name=='get_demand':
        # Keep signed factors nested one level deeper than other signals.
        data=signals(value)
        home=value.get('residential')
        if isinstance(home,dict) and isinstance(home.get('factors'),dict):
            data.setdefault('residential',{})['factors']=signals(home['factors'])
        return name,data
    if name in ('list_networks','list_buildings','inspect_network_topology','list_transit_stops','list_transit_lines'):
        data=signals({k:v for k,v in value.items() if k in ('totalMatches','returned','count','total','disconnected','connected','segments','lines')})
        data['scope']='本次查询范围，非全城结论'
        return name,data
    return name,signals(value)
