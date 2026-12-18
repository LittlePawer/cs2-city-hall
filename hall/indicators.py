"""Static contract for the installed game's 62 StatisticType values and live sensor provenance."""
# The owner is accountable for interpreting the signal. Every bureau may challenge another.
GROUPS = [
 ('welfare','居民与迁移','Population 人口 HouseholdCount 家庭数 Wellbeing 福祉 WellbeingLevel 福祉等级 HouseholdWealth 家庭财富 HomelessCount 无家可归人数 CitizensMovedIn 迁入 CitizensMovedAway 迁出 MovedAwayReason 迁出原因 BirthRate 出生率 DeathRate 死亡率 AdultsCount 成年人数 Age 年龄'),
 ('market','需求与企业','ServiceCount 服务业企业数 ServiceWealth 服务业财富 ProcessingCount 加工业企业数 ProcessingWealth 加工业财富 OfficeCount 办公企业数 OfficeWealth 办公企业财富 Trade 贸易'),
 ('market','旅游与住宿','TouristCount 游客数 TouristIncome 旅游收入 LodgingUsed 已用住宿容量 LodgingTotal 住宿总量'),
 ('finance','收支与税基','Money 资金 Income 收入 Expense 支出 ResidentialTaxableIncome 住宅应税收入 CommercialTaxableIncome 商业应税收入 IndustrialTaxableIncome 工业应税收入 OfficeTaxableIncome 办公应税收入'),
 ('economy','劳动力与岗位','WorkerCount 就业人数 Unemployed 失业人数 SeniorWorkerInDemandPercentage 高级岗位需求占比 ServiceWorkers 服务业员工 ServiceMaxWorkers 服务业岗位上限 ProcessingWorkers 加工业员工 ProcessingMaxWorkers 加工业岗位上限 OfficeWorkers 办公员工 OfficeMaxWorkers 办公岗位上限 CityServiceWorkers 市政员工 CityServiceMaxWorkers 市政岗位上限'),
 ('services','健康、教育与治安','Health 健康 HealthLevel 健康等级 EducationCount 教育人数 CrimeRate 犯罪率 CrimeCount 案件数 EscapedArrestCount 逃脱逮捕数 CollectedMail 已收邮件 DeliveredMail 已投递邮件'),
 ('transport','客运','PassengerCountBus 公交 PassengerCountSubway 地铁 PassengerCountTram 有轨电车 PassengerCountTrain 火车 PassengerCountTaxi 出租车 PassengerCountAirplane 航空 PassengerCountShip 客船 PassengerCountFerry 渡轮'),
 ('transport','货运','CargoCountTruck 货车 CargoCountTrain 铁路 CargoCountShip 水运 CargoCountAirplane 航空货运'),
]
def pairs(spec):
    words=spec.split()
    assert len(words)%2==0
    return dict(zip(words[::2],words[1::2]))

STATS={key:dept for dept,_,spec in GROUPS for key in pairs(spec)}
DEMAND={'low':'低密住宅','medium':'中密住宅','high':'高密住宅','commercial':'商业','industrial':'工业','office':'办公','storage':'仓储'}
SOURCES=[
 ('market','建筑需求','get_demand 七类需求与影响因素'),
 ('planning','用地与解锁','get_zone_counts 全市分区与占用 get_progression 里程碑与发展点 list_tiles 地块与许可'),
 ('economy','岗位供需','get_labor 岗位与学历缺口'),
 ('welfare','民生巡查','list_notifications 全市主要警报'),
 ('sanitation','垃圾','waste 垃圾日产量'),
 ('utility','基础供应','power 供电与进出口 water 供水与排污'),
 ('finance','财政明细','budget 收支明细 taxes 税率 loans 贷款与利息 fees 服务收费 serviceBudgets 部门预算'),
 ('transport','交通设施','list_transit_lines 线路查询 list_transit_stops 站点查询 inspect_network_topology 路网检查'),
 ('planning','地价抽样','landValue 地价'),
 ('welfare','居住环境抽样','noisePollution 噪声'),
 ('sanitation','污染抽样','airPollution 空气污染 groundPollution 土壤污染 groundWaterPollution 地下水污染'),
 ('utility','水源抽样','groundWater 地下水'),
 ('audit','结果核对','baseline 推进前城市基线'),
]
INDEX=[(k,label,pairs(spec)) for k,label,spec in SOURCES+GROUPS]
CODES=frozenset(code for _,_,items in INDEX for code in items)
# Rotate two relevant pairs, with essential services first. Others are queried on demand.
WATCH=[('Wellbeing','CitizensMovedAway'),('CitizensMovedIn','HouseholdCount'),('Health','EducationCount'),
       ('ResidentialTaxableIncome','IndustrialTaxableIncome'),('CrimeRate','HomelessCount'),
       ('CommercialTaxableIncome','OfficeTaxableIncome'),('BirthRate','DeathRate'),
       ('WorkerCount','Unemployed'),('ServiceCount','ProcessingCount'),('OfficeCount','HouseholdWealth'),
       ('CollectedMail','DeliveredMail'),('TouristCount','LodgingUsed')]
assert len(STATS)==62 and all(code in STATS for pair in WATCH for code in pair)

def number(v):
    return type(v) in (float,int) and abs(v)<1e12

def demand(data):
    values={}
    for k in DEMAND:
        part=data.get('residential' if k in ('low','medium','high') else k)
        raw=part.get('buildingDemand') if isinstance(part,dict) else None
        if k in ('low','medium','high'):
            raw=raw.get(k+'Density') if isinstance(raw,dict) else None
        if number(raw) and 0<=raw<=255:
            values[k]=raw
    return values

def sources(key,data):
    if key=='get_services':
        return [name for name,sub,field in (('waste','garbage','productionRate'),('power','electricity','consumption'),
                ('water','water','freshConsumption')) if isinstance(data.get(sub),dict) and number(data[sub].get(field))]
    if key=='get_demand':
        return [key] if demand(data) else []
    if key=='get_zone_counts' and data.get('scope')!='全市':
        return []
    if key in ('list_transit_lines','list_transit_stops','inspect_network_topology') and len(data)<=1:
        return []
    if key in STATS and data.get('parameter',0)!=0:
        return []
    return [key] if key in CODES else []

def clean_view(entry):
    """Public page gets only catalog keys, numeric samples and their turn. No text from tools."""
    turn=entry['id']
    coverage={k:t for k,t in (entry.get('coverage') or {}).items() if k in CODES and type(t)==int and 0<t<=turn}
    public=dict(coverage=coverage)
    for name in ('demand','previousDemand'):
        raw=entry.get(name) or {}
        t=raw.get('turn')
        values={k:v for k,v in (raw.get('values') or {}).items() if k in DEMAND and number(v) and 0<=v<=255}
        if type(t)==int and 0<t<=turn and values:
            public[name]=dict(turn=t,values=values)
    return public
