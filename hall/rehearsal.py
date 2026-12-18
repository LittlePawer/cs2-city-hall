"""Archived figures, scripted meeting dialogue. No game, model, session or network dependency."""


def example():
    def note(stance,title,advice,check):
        return dict(status='ready',stance=stance,title=title,advice=advice,check=check)
    skills=[dict(id='example-treasury',skill='cs2-treasury',
        tip='同阶段最近 8 次推进 6–8 小时，均未记录其他改动，现金都减少且仍有赤字。连续两次亏损，应先查税基和维护费，设定复查条件。')]
    budget=dict(id=22,time='22:01:36',hours=2,action='供电预算 55%',subject='供电预算，还要再降吗？',
        before=dict(population=254,cash=149291,balance=-21367,loan=0,upkeep=80512,tax=58870,powerNeed=22201,powerServed=22201,shortages=[]),
        after=dict(population=253,cash=147442,balance=-24299,loan=0,upkeep=79887,tax=55263,powerNeed=21312,powerServed=21312,shortages=[]),
        advisors=dict(
            finance=note('暂缓','先算清真正省了多少','维护费只省了 625，税收却少了 3,607。先逐项核对税基，不要把全部损失归在电费上。','下一次核对总税收、维护费和月结余。'),
            planning=note('建议','先看居民为什么搬走','人口从 254 降到 253。只少一名居民，解释不了全部税收波动，先查空置住宅和就业。','比较迁入迁出、住宅入住和空缺岗位。'),
            utility=note('支持','供电达标，维持现状','当前用电需求 21,312，全数得到满足。暂时维持 55%，同时留意风力变化和街区停电。','若出现真实供电缺口，优先恢复预算。'),
            audit=note('复核','再看一次，别急着归因','月赤字扩大 2,932。只有一次读数，还看不出变化能否持续，先不要叠加另一个调整。','同一设置下复测，人口与收支都要看。')),
        skills=skills,phase='done',adopted=['finance','utility','audit'],delivered=True,
        resolution='维持 55% 的供电预算，先查税收为什么下滑。下次复测如有供电缺口，优先恢复预算。',
        checks=['首读未达到维护目标。维护费下降 625，月结余反而减少 2,932。','暂不写入成功经验，等待下一次可比读数。'],
        events=['供电预算调至 55%','推进 2 个游戏小时','登记维护费预测'],sample='')
    idle=dict(id=21,time='21:58:19',hours=6,action='观察城市变化',subject='赤字缩小，城市就好转了吗？',
        before=dict(population=260,cash=155665,balance=-27123,loan=0,shortages=[]),
        after=dict(population=254,cash=149291,balance=-21367,loan=0,shortages=[]),
        advisors=dict(finance=note('建议','给现金留一条安全线','月赤字缩小了 5,756，现金却又少了 6,374。继续等之前，先盘点经常支出。','对比下一次现金和月结余。'),
            planning=note('建议','去住宅区查一查','这段时间少了 6 位居民，先查迁出原因和空置房，不要急着铺新路。','复查人口和税基。'),
            utility=dict(status='idle'),
            audit=note('暂缓','这次回升还不算复苏','过去八次长等待都在消耗现金。直接再等一轮，未必能验证任何新假设。','先提出明确的停止条件。')),
        skills=skills,phase='done',adopted=['planning','audit'],delivered=True,
        resolution='先查住宅空置和经常支出，不再连续长等。下一项预算试验只调整一个变量。',
        checks=['这段没有已记录的改动。收入变化不能归因于某项政策。'],events=['推进 6 个游戏小时','长等待风险提示已更新'],sample='')
    budget['cabinet']=3
    budget['coverage']=dict(get_demand=22,get_labor=22,Wellbeing=21,list_notifications=22,baseline=22)
    budget['demand']=dict(turn=22,values=dict(low=100,medium=85,high=60,commercial=56,industrial=9,office=42,storage=0))
    budget['previousDemand']=dict(turn=21,values=dict(low=94,medium=85,high=57,commercial=64,industrial=10,office=42,storage=0))
    budget['advisors']['market']=note('建议','优先核查低密住宅用地','低密住宅需求比上次高 6 点。请发展局先检查已划地块，核对通勤后再决定是否扩区。','复查用地占用、迁入和缺工。')
    budget['advisors'].update(
        economy=note('建议','先查哪些岗位招不到人','就业缺口要按学历拆开。建议发展局先核住宅到厂区的通勤条件。','对照缺工警报与各类岗位空缺。'),
        welfare=note('建议','排查住宅附近的噪声','希望交通局协查货运路线，先找受影响街区。','核实局部噪声警报和迁出人数。'),
        sanitation=note('复核','核对清运车能否到达','垃圾产量本身说明不了是否堆积。先查警报与道路连接。','在相同街区复查垃圾警报。'),
        transport=note('支持','核实通勤和清运共用的路段','同意民生局先定位噪声。请先核实道路和实际受影响的住宅范围。','检查通达与通勤变化。'),
        services=note('暂缓','先确认消防和医疗覆盖','建议先盘点可达的消防医疗服务和预算，再考虑新设施。','核实响应范围。'))
    budget['alerts']=dict(turn=22,at='22:01:36',filtered=False,total=8,items=[
        dict(dept='economy',label='缺初级工人',count=5),dict(dept='sanitation',label='垃圾堆积',count=2),
        dict(dept='welfare',label='噪声污染',count=1)])
    budget['projects']=[
        dict(id=1,key='住房',title='核查住宅沿街空地',state='open',start=21,base=254,baseAt=21,value=253,readAt=22,writes=0),
        dict(id=2,key='清运',title='打通堆积路段的清运路线',state='open',start=21,base=3,baseAt=21,value=2,readAt=22,writes=1,lastWrite=22,verb='网络施工',mixedAt=22),
        dict(id=3,key='财政',title='复核供电预算能否节约开支',state='closed',start=21,end=22,base=-21367,baseAt=21,value=-24299,readAt=22,writes=1,lastWrite=22,verb='预算调整',mixedAt=22)]
    plan=dict(target=500,upcoming=800,current=budget['after'],at='2026-12-17 22:01:36',streak=0,required=3,earned=[],
              level=dict(level=4,next=5,xp=8800,base=7000,threshold=12000),
              recent=[dict(population=253,balance=-24297,at='2026-12-17 22:01:36',ok=False)])
    return dict(city='AIRI-Council',mode='demo',version=1,limit=None,calls=0,meetings=[budget,idle],roadmap=plan)
