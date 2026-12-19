const $=id=>document.getElementById(id);
const safe=x=>String(x??'').replace(/[&<>"']/g,v=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[v]));
const fmt=x=>Number.isFinite(x)?x.toLocaleString('en-US'):'—';
const diff=x=>x>0?'+'+fmt(x):fmt(x);
const labels={mayor:'市长',finance:'财政局',planning:'城市发展局',market:'市场研究局',economy:'经济与就业局',welfare:'民生局',sanitation:'环卫局',utility:'能源与水务局',transport:'交通局',services:'公共服务局',audit:'审计局'};
const duties={market:'分区需求、贸易与客流',finance:'收支与投资',planning:'扩建与新住宅',economy:'企业与缺工',welfare:'居民诉求',sanitation:'垃圾与污染',utility:'电力与供排水',transport:'路网与通勤',services:'医疗、消防、治安与教育',audit:'政策复盘'};
const shortName={market:'市场局',planning:'发展局',economy:'就业局',utility:'水电局',services:'服务局'};
const original={planning:'规划局',utility:'公共事业局'};
const deptName=(k,m)=>!m.cabinet&&original[k]||labels[k]||'部门';
const roster=m=>Object.keys(labels).filter(k=>m.advisors[k]);
const statusLabels={idle:'本轮待命',expired:'未赶上本轮',capped:'旧版限额',working:'正在分析',error:'简报未送达',ready:'已送达'};
const phase={advancing:'模拟推进中',review:'等待裁决',done:'已复盘',interrupted:'未确认读数'};
const icons={
 hall:'M3 10h18M2 20h20M5 17V10m5 7V10m4 7V10m5 7V10M2 8l10-5 10 5zM4 18h16',
 ledger:'M5 3h13a2 2 0 0 1 2 2v16H6a2 2 0 0 1-2-2V4zm3 1v16m4-12h5m-5 4h4',
 skills:'M12 6Q8 3 2 4v15q6-1 10 2 4-3 10-2V4Q16 3 12 6v15M5 9l4 1m6 0l4-1',
 older:'M15 5l-7 7 7 7',newer:'M9 5l7 7-7 7',play:'M6 4l13 8-13 8Z',pause:'M7 5v14M17 5v14',
 restart:'M4 4v6h6M4 10a8 8 0 1 1 1 7',notice:'M12 11v5m0-9v.5M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0',
 sound:'M3 9h4l5-5v16l-5-5H3ZM16 9q3 3 0 6m3-9q6 6 0 12',
 mute:'M3 9h4l5-5v16l-5-5H3ZM16 10l5 5m0-5l-5 5',
 chart:'M3 3v17h18M7 16v-4m5 4V6m5 10V9',
 board:'M8 5H4v16h16V5h-4M9 3h6v4H9zM8 12h8m-8 4h6', clock:'M12 7v5l3 2M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0'
};
const ico=(id,s=20)=>'<svg width="'+s+'" height="'+s+'" viewBox="0 0 24 24" fill="'+(id==='play'?'currentColor':'none')+'" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="'+icons[id]+'"/></svg>';
function sprite(key){
 const shapes={
 logo:['______K_________','______KRRRR_____','______KRRR______','______K_________','______YY________','____YYLLYY______','__YYLLLLLLYY____','_YYYYYYYYYYYY___','__BBBBBBBBBB____','__LL_LL_LL_L____','__LL_LL_LL_L____','__LL_LL_LL_L____','__LL_LL_LL_L____','_YYYYYYYYYYYY___','LLLLLLLLLLLLLL__'],
 people:['____KKKK________','___KCCCCK_KKK___','__KCCCCCOKOOOK__','__KCKPPKOKPOOK__','__KPPPPPKPPPPK__','___KPPPKPKPPK___','____KKKKKKKK____','__KKBBLLBBKGGKK_','_KBBBLLLBBKGGGGK','_KBBBBBBBBKGGGGK','_KKKKKKKKKKKKKKK'],
 cash:['____KKKKKK______','___KYYYYYYK_____','__KYLLLLYYOK____','__KYLKKKYYOK____','__KYLKYLYYOK____','__KYLKKKYYOKKKK_','___KYYYYYKKYYYYK','_KKKKKKKKKLYYYOK','KLYYYYYYOKKKKKKK','KKKKKKKKKKLYYYOK','KLYYYYYYOKKKKKKK','KKKKKKKKKKLYYYOK','_________KKKKKKK'],
 chart:['_KKKKKKKKKKKKK__','KLLLLLLLLLLLLLK_','KLLLHHHHHHHHLLK_','KLRRLLLLLLLLLLK_','KLLLRRLLLLRRLLK_','KLLLLLRRLRLLRLK_','KLLLLLLLRLLLRRK_','KLLHHHHHHLLRRRK_','KLLLLLLLLLLLLLK_','_KKKKKKKKKKKKK__','_______KK_______','____KKKKKKKK____'],
 power:['______KKKKKK____','_____KLYYYK_____','____KLYYYK______','____KLYYYK______','___KLYYYKKKKK___','__KLYYYYYYYK____','__KKKKKYYYK_____','_____KYYYK______','____KYYOK_______','____KYOK________','___KOK__________','__KK____________']};
 let colors={K:key==='logo'?'#f4e3b3':'#253543',Y:'#ffc837',L:'#fff6c8',O:'#e3892c',B:'#68aeca',R:'#e66445',P:'#ffca89',C:'#5b3a38',G:'#5bb08b',H:'#b8c3b2'};
 let grid=shapes[key],out='<svg viewBox="0 0 16 16" shape-rendering="crispEdges" aria-hidden="true">';
 grid.forEach((line,y)=>[...line].forEach((c,x)=>{if(c!='_')out+='<rect x="'+x+'" y="'+(y+Math.floor((16-grid.length)/2))+'" width="1" height="1" fill="'+colors[c]+'"/>'}));
 return out+'</svg>'
}
const portrait=k=>'<span class="avatar '+k+'"><canvas data-face="'+k+'" aria-hidden="true"></canvas></span>';
function paint(){document.querySelectorAll('canvas[data-face]').forEach(c=>art.portrait(c,c.dataset.face))}
let data=initial||{meetings:[],mode:'live'},demo=!!initial,selected='mayor',pinned=null,page='hall',started=0;
let timer=null,sound=false,ac,offline=false,step=-1;
const row=()=>data.meetings.find(x=>x.id===pinned)||data.meetings[0];
function playTone(hz=521){
 if(!sound||!window.AudioContext)return;
 ac ||= new AudioContext();if(ac.state==='suspended')ac.resume();
 let a=ac.createOscillator(),b=ac.createGain();a.type='triangle';a.frequency.value=hz;b.gain.value=.065;
 b.gain.exponentialRampToValueAtTime(.0001,ac.currentTime+.18);a.connect(b).connect(ac.destination);a.start();a.stop(ac.currentTime+.2)
}
$('logo').innerHTML=sprite('logo');
for(const b of document.querySelectorAll('[data-page]')){b.innerHTML=ico(b.dataset.page)+b.textContent;b.onclick=()=>{playTone();navigate(b.dataset.page)}}
$('older').innerHTML=ico('older',18);$('newer').innerHTML=ico('newer',18);
$('sound').innerHTML=ico('mute',18);$('sound').onclick=()=>{
 sound=!sound;$('sound').innerHTML=ico(sound?'sound':'mute',18);
 $('sound').title=sound?'关闭提示音':'开启提示音';$('sound').setAttribute('aria-label',$('sound').title);playTone(800)
};
$('boardtitle').innerHTML=ico('board',21)+'各局提案';
$('insights').innerHTML=ico('chart',19)+'查看复盘数据'+ico('newer',16);
let arrangement=null;
function seats(m){
 const expanded=m.cabinet||0;
 if(arrangement===expanded)return;
 arrangement=expanded;
 $('cast').replaceChildren();
 $('hall').classList.toggle('expanded',!!expanded);
 $('hall').style.setProperty('--desks',roster(m).length);
 for(const [key,[x,y]] of Object.entries(art.arrange(expanded))){
 let b=document.createElement('button');b.className='seat';b.dataset.key=key;
 b.style.left=x/4+'%';b.style.bottom=(1-(y+42)/222)*100+'%';
 b.innerHTML='<span>'+(expanded&&shortName[key]||deptName(key,m))+'</span>';b.title=deptName(key,m)+' · '+(duties[key]||'会议裁决');b.setAttribute('aria-label',deptName(key,m));b.onclick=()=>pick(key);
 $('cast').appendChild(b)
 }
}
let last=-Infinity,reduce=matchMedia('(prefers-reduced-motion: reduce)');
function animate(ms){
 if(!document.hidden&&page==='hall'&&!$('room').hidden&&row()&&ms-last>95){
  art.draw($('scene'),reduce.matches?1234:ms,selected);last=ms
 }
 requestAnimationFrame(animate)
}
requestAnimationFrame(animate);
function display(){
 let m=row();if(!m||step<0)return m;
 let copy=JSON.parse(JSON.stringify(m));
 const keys=roster(m);
 for(let i=0;i<keys.length;i++)if(i>=step&&m.advisors[keys[i]].status!=='idle')copy.advisors[keys[i]]={status:'working'};
 if(step<=keys.length){copy.adopted=[];copy.after=null;copy.resolution='';copy.checks=[];copy.phase='advancing';copy.events=[]}
 return copy
}
function stop(){clearInterval(timer);timer=null;step=-1}
function pick(k){stop();selected=k;playTone(622);render()}
function go(id){stop();selected='mayor';pinned=data.meetings[0].id===id?null:id;navigate('hall');playTone()}
function navigate(target){
 stop();page=target;
 for(const b of document.querySelectorAll('[data-page]')){b.classList.toggle('here',b.dataset.page===page);b.setAttribute('aria-pressed',String(b.dataset.page===page))}
 render()
}
$('older').onclick=()=>go(data.meetings[data.meetings.indexOf(row())+1].id);
$('newer').onclick=()=>go(data.meetings[data.meetings.indexOf(row())-1].id);
function advance(){
 const keys=roster(row());
 if(step>=keys.length+1){stop();selected='mayor';render();return}
 step++;selected=step<1||step===keys.length+1?'mayor':keys[step-1];playTone(415+step*85);render()
}
$('play').onclick=()=>{
 if(!demo){pinned=null;selected='mayor';render();return}
 if(timer){clearInterval(timer);timer=null;render();return}
 if(step<0)advance();timer=setInterval(advance,3400);render()
};
function metric(key,label,icon,s,b){
 let val=s[key],d=val-b[key],text=fmt(val),down=key==='balance'&&val<0;
 if(key==='powerServed'){text=typeof s.powerNeed==='number'?(s.powerNeed>0?Math.floor(s.powerServed/s.powerNeed*100)+'%':'无需求'):'未采样';d=0}
 const tag=d?'<span class="delta '+(d>0?'pos':'neg')+'">'+diff(d)+'</span>':'';
 return '<div class="stat">'+sprite(icon)+'<div><div class="statname">'+label+'</div><div class="statline"><strong class="'+(down?'neg':'')+'">'+text+'</strong>'+tag+'</div></div></div>'
}
function plate(k,v){return '<span class="'+({建议:'s2',支持:'s3',暂缓:'s1',反对:'s5',复核:'s4'}[v]||'s0')+'">'+safe(v)+'</span>'}
function speech(m){
 let a=m.advisors[selected],mayor=selected==='mayor';
 let heading=mayor?(m.resolution?'市长裁决':'市长席'):deptName(selected,m);
 let note=m.resolution||(m.phase==='advancing'?'各局正在准备简报。待城市推进结束，再根据新读数决定下一步。':m.phase==='interrupted'?'本轮缺少可核验的连续读数，提案不会带入下一轮。':m.delivered?'简报已送交市长，尚未记录明确裁决。':'尚未收到可送交的简报。');
 if(!mayor)note=a.advice||({working:'正在核算本轮数据，简报完成后会显示在这里。',idle:'这次议题没有触发本局的参会条件，本轮待命。',error:'本次简报没有通过校验或调用失败，市长可以继续决策。',expired:'已错过本轮复查，意见不再送交。',capped:'本轮受旧版调用上限影响，未收到发言。'}[a.status]);
 let badge=mayor?(m.adopted.length?'采纳 '+m.adopted.map(x=>deptName(x,m)).join(' · '):phase[m.phase]):(m.adopted.includes(selected)?'市长已采纳':a.late?'会后补充':a.stance||statusLabels[a.status]);
 $('speech').innerHTML=portrait(selected)+'<div><div class="speaker"><b>'+heading+'</b>'+plate(selected,badge)+'</div><p class="speechtext">'+safe(note.replaceAll('**',''))+'</p>'+
 (!mayor&&a.check?'<p class="sub">复查 · '+safe(a.check)+'</p>':'')+'</div>';
}
function render(){
 refreshStyle();refreshModel();
 let m=display();
 $('status').textContent=demo?'离线演示':offline?'连接中断':pinned?'历史回看':'实时旁观';
 $('status').className=demo||offline?'':'live';
 for(let k of ['ledger','hall','skills'])$(k).hidden=k!==page||!m;
 $('blank').hidden=!!m;
 cityTV.update(!demo && page==='hall' && !!m && !pinned && !offline);
 if(!demo&&!m){
  $('blank').querySelector('h1').textContent=offline?'市政厅暂时离线':'等待市长召集会议';
  $('blank').querySelector('p').textContent=offline?'暂时没有实时读数，恢复连接后会自动更新。':'市长取得城市读数并发出推进请求后，这里会显示第一场会议。';
 }
 if(!m)return;
 if(page!=='hall')return archive();
 seats(m);
 if(selected!=='mayor'&&!m.advisors[selected])selected='mayor';
 renderProjects(m);
 renderAlerts(m);
 renderMarket(m);
 let s=drawRoadmap()||m.after||m.before,idx=data.meetings.indexOf(row());
 $('turn').textContent=(s===data.roadmap?.current&&m.after&&m.after.population!==s.population?'上次会议 · ':'')+'第 '+m.id+' 轮';$('subject').textContent=m.subject;
 $('older').disabled=idx>=data.meetings.length-1;$('newer').disabled=idx<=0;
 $('play').innerHTML=demo?(timer?ico('pause',17)+'暂停回放':ico('play',16)+(step<0?'回放会议':'继续回放')):ico('clock',18)+(pinned?'回到最新':phase[m.phase]);
 $('play').disabled=!demo&&!pinned;
 $('stats').innerHTML=[['population','居民人口','people'],['cash','城市资金','cash'],['balance','月度结余','chart'],['powerServed','供电满足率','power']].map(f=>metric(...f,s,m.before)).join('');
 document.querySelectorAll('.seat').forEach(b=>{
 let k=b.dataset.key;b.classList.toggle('selected',k===selected);b.classList.toggle('busy',m.advisors[k]?.status==='working');b.setAttribute('aria-pressed',String(k===selected))});
 let n=Object.values(m.advisors).filter(v=>v.status==='ready').length,p=Object.values(m.advisors).filter(v=>v.status!=='idle').length;
 $('count').textContent=p?n+' / '+p+' 已送达':'本轮待命';
 $('proposals').innerHTML=roster(m).map(k=>{
 let a=m.advisors[k];
 return '<button class="slot '+(selected===k?'picked':'')+'" data-role="'+k+'" aria-pressed="'+(selected===k)+'">'+portrait(k)+'<span class="info"><span class="speaker"><b>'+deptName(k,m)+'</b>'+plate(k,a.late?'会后补充':a.stance||statusLabels[a.status])+'</span><span class="desc">'+safe(a.title||({working:'正在准备简报…',error:'本轮跳过，市长继续决策',idle:'没有触发相关议题',expired:'意见不再送交',capped:'旧版限额已用尽'}[a.status]))+'</span></span>'+ico('newer',17)+'</button>'}).join('');
 $('proposals').querySelectorAll('button').forEach(b=>{b.title=(m.cabinet?duties[b.dataset.role]+' · ':'')+(m.advisors[b.dataset.role].title||'');b.onclick=()=>{let k=b.dataset.role;pick(k);$('proposals').querySelector('[data-role="'+k+'"]').focus({preventScroll:true})}});
 speech(m);paint();
 $('legend').innerHTML=ico('notice',16)+(demo?'历史读数 · 提案与裁决为演示台词，不调用 API':'仅供旁观 · 近一小时顾问调用 '+data.calls+' 次');
 $('countinfo').innerHTML=ico('clock',16)+safe(m.time)+'　·　推进 '+safe(m.hours)+' 个游戏小时';
 renderMinutes(m);
}

function renderAlerts(m){
 const el=$('alerts'),r=m.citywide||m.alerts;
 el.hidden=!m.cabinet;
 if(el.hidden)return;
 let summary=r?(demo?'演示警报':r.complete?'全市警报 '+fmt(r.total)+' 个':r.filtered?'筛选结果':'全市主要警报')+' · '+r.at+(r.turn<m.id?' · 第 '+r.turn+' 轮采样':' · 推进前'):'等待全市巡查';
 let items=r?r.items:[];
 el.innerHTML='<div class="alertTop"><h2>'+ico('notice',19)+' 民生与警报</h2><span>'+safe(summary)+'</span></div><div class="alertItems">'+
 items.map(i=>'<button data-issue="'+safe(i.dept)+'">'+safe(i.label)+' <b>'+fmt(i.count)+'</b><small>'+deptName(i.dept,m)+'</small></button>').join('')+
 (!items.length?'<span class="sub">'+(r&&r.total===0?'本次查询未发现警报。':'没有可用的警报明细。')+'</span>':'')+'</div>';
 el.querySelectorAll('button').forEach(b=>b.onclick=()=>{pick(b.dataset.issue);$('speech').scrollIntoView({block:'nearest'})});
}
const catalog=/*CATALOG*/;
function renderProjects(m){
 const panel=$('projects'), live=!pinned&&!demo&&Array.isArray(data.projects),src=live?data:m;
 const list=src.projects?.filter(p=>Object.hasOwn(catalog.projects,p.key));
 panel.hidden=!list||step>=0;
 if(panel.hidden){panel.replaceChildren();return}
 const active=list.filter(x=>x.state==='open').length,done=list.length-active;
 function describe(x){
  const [lead,indicator,trend]=catalog.projects[x.key],metric=x.indicator==='Wellbeing'?'福祉原值':x.indicator==='TaxOffice'?'办公税收':indicator,dir=x.indicator?1:trend,closed=x.state!=='open';
  const state=({closed:'市长结项',removed:'撤下'})[x.state]||(x.writes?'有操作回执':x.failed?'操作未确认':'已立项');
  const delta=Number.isFinite(x.base)&&Number.isFinite(x.value)?x.value-x.base:null;
  const tag=delta===null?'待复查':delta===0?'持平':(dir*delta>0?'向好':'不利')+' '+diff(delta);
  return {lead,metric,closed,state,delta,tag,dir}
 }
 panel.innerHTML='<div class="alertTop"><h2>'+ico('board',19)+' 市政项目</h2><span>'+(demo?'演示 · ':live?'实时 · ':'本轮记录 · ')+active+' 在办 · '+done+' 近期结项或撤下</span>'+
   '<button id="aboutProjects">怎么看进度'+ico('newer',14)+'</button></div>'+
   (src.projectUncertain?'<div class="projectWarning">批量操作的回执不完整，待市长核对项目清单。</div>':'')+
   (list.length?'<div class="projectGrid">'+list.map((x,i)=>{
     const {lead,metric,closed,state,delta,tag,dir}=describe(x);
     return '<button class="projectCard'+(closed?' ended':'')+'" data-project="'+i+'"><span class="projectHead">'+portrait(lead)+'<b>'+safe(x.key)+' · '+deptName(lead,m)+'</b><em>'+state+'</em></span>'+
       '<strong>'+safe(x.title||x.key+'项目 #'+x.id)+'</strong><span class="projectFact">'+safe(metric)+'　'+fmt(x.base)+' → '+fmt(x.value)+'</span>'+
       '<span class="projectFoot"><b class="'+(delta===null||!delta?'':dir*delta>0?'up':'down')+'">'+tag+'</b><span>详情 '+ico('newer',13)+'</span></span></button>'
   }).join('')+'</div>':'<p class="sub">等待市长登记项目。未登记的讨论和查询不计入施工。</p>');
 $('aboutProjects').onclick=()=>dialog('怎么看项目进度','<p>市长可以同时安排多个目标。各局提供建议，市长在同一次模拟推进前核实依赖，分别执行可行操作。</p><p>这里只显示以项目类别登记的游戏待办。同一类别只有一个在办项目时，才将能核实的同类操作记作相关回执。立项或结项都不能证明目标达成。</p><p>箭头表示基线与最近一次复查。缺少完整全市警报时保留旧读数和轮次。多项改动同时发生时，读数只能反映共同变化。</p>');
 panel.querySelectorAll('[data-project]').forEach(b=>b.onclick=()=>{
  const x=list[+b.dataset.project],{lead,metric,state,tag}=describe(x);
  const line=(label,val)=>'<div class="signal"><b>'+label+'</b><span>'+safe(val)+'</span></div>';
  const turn=n=>Number.isInteger(n)?'第 '+n+' 轮':'暂无记录';
  dialog(x.key+'项目 #'+x.id,'<p>'+safe(x.title||'市长已登记此类别的任务')+'</p><div class="projectFacts">'+
    line('牵头部门',deptName(lead,m))+line('登记',turn(x.start))+line('任务',state+(x.end?' · '+turn(x.end):''))+
    line('相关操作',x.writes?x.writes+' 次 · 最近 '+x.verb+' · '+turn(x.lastWrite):'暂无可核实的对应回执')+
    (x.failed?line('未确认操作',x.failed+' 次'):'')+line('复查指标',metric)+line('基线',fmt(x.base)+' · '+turn(x.baseAt))+
    line('最近实测',fmt(x.value)+' · '+turn(x.readAt))+line('相对基线',tag)+'</div>'+
    '<p class="sub">'+(x.mixedAt?turn(x.mixedAt)+'有多项操作，不能单独归因。':'指标变化不能单独证明项目成效。')+
    '登记和推进前的取数归入即将召开的轮次，警报读数需全市计数完整。</p>')
 });
 paint();
}
function renderMarket(m){
 const panel=$('market');
 panel.hidden=m.cabinet!==3;
 if(panel.hidden){panel.replaceChildren();return}
 const cur=m.demand,old=m.previousDemand;
 const freshness=cur?(demo?'演示数据':cur.turn===m.id?'本轮推进前':'最近采样 · 第 '+cur.turn+' 轮'):'还未取得需求读数';
 const caption=old&&cur?' · 对比第 '+old.turn+' 轮':'';
 panel.innerHTML='<div class="alertTop"><h2>'+ico('chart',20)+' 市场需求</h2><span>'+safe(freshness+caption)+'</span>'+
   '<button id="inspectCoverage">指标分工与缺项 '+ico('newer',15)+'</button></div><div class="meters">'+
   Object.entries(catalog.demands).map(([k,name])=>{
    const n=cur?.values[k],b=old?.values[k],delta=Number.isFinite(n)&&Number.isFinite(b)?n-b:null;
    return '<button class="meter" data-market="'+k+'" aria-label="'+name+' '+(n??'未采样')+'，查看市场研究局意见"><span>'+name+'</span><strong>'+fmt(n)+
      (delta===null?'':'<small>'+diff(delta)+'</small>')+'</strong><span class="track"><i style="width:'+(Number.isFinite(n)?n/2.55:0)+'%"></i></span></button>'
   }).join('')+'</div><div class="marketNote">建筑需求按游戏原值显示，范围 0–255。横线表示缺少读数。点击查看市场研究局意见。</div>';
 panel.querySelectorAll('.meter').forEach(b=>b.onclick=()=>{pick('market');$('speech').scrollIntoView({block:'nearest'})});
 $('inspectCoverage').onclick=()=>showCoverage(m)
}
function showCoverage(m){
 const c=m.coverage||{},current=k=>c[k]===m.id;
 const overview=catalog.stats.filter(current).length;
 let body='<p class="sub">'+(demo?'演示 · ':'')+'第 '+m.id+' 轮推进前，62 项城市统计中本轮采到 '+overview+' 项。按需查询的项目不必每轮读取。下方还列出其他游戏接口，旧读数保留采样轮次。</p>';
 body+='<div class="coverList">'+catalog.groups.map(([k,label,codes])=>{
   const rows=Object.entries(codes).map(([code,name])=>'<div class="signal"><div>'+safe(name)+'<small>'+safe(code)+'</small></div><span class="'+(current(code)?'fresh':c[code]?'past':'absent')+'">'+(current(code)?'本轮已读':c[code]?'第 '+c[code]+' 轮':'暂无记录')+'</span></div>').join('');
   return '<details><summary>'+safe(label)+' <b>'+deptName(k,m)+'</b><span>'+Object.keys(codes).filter(current).length+' / '+Object.keys(codes).length+'</span></summary>'+rows+'</details>'
 }).join('')+'</div>';
 body+='<p class="sub">记录从十局启用时开始。统计只登记默认参数的有效数值，未采样不代表为零。分区占用格不等于实际入住户数。垃圾日产量不代表积压量。审计局复查结果，市长决定是否执行。</p>';
 dialog('指标分工与缺项',body)
}
function archive(){
 const m=data.meetings;
 $('ledger').innerHTML='<div class="sectiontitle"><h1>会议记录</h1><span>'+(demo?'离线演示':'本次会话')+' · '+m.length+' 轮</span></div><div class="paper">'+m.map((x,i)=>
 '<button class="entry" data-row="'+i+'"><span class="tag">第 '+x.id+' 轮</span><span class="grow"><strong>'+safe(x.subject)+'</strong><span class="sub">'+safe(x.time)+'　'+safe(x.action)+(Object.hasOwn(platforms,x.style)?' · '+platforms[x.style][0]:'')+' · '+safe(x.hours)+' 小时</span></span><span>'+phase[x.phase]+'</span>'+ico('newer',19)+'</button>').join('')+'</div>';
 $('ledger').querySelectorAll('button').forEach(b=>b.onclick=()=>go(m[b.dataset.row].id));
 let found=new Set(),cards=[];
 for(const x of m)for(const s of x.skills){
 if(found.has(s.id))continue;
 found.add(s.id);
 cards.push('<article class="paper"><h2><span class="tag">'+safe(({'cs2-treasury':'财政','cs2-occupancy':'入住','cs2-review':'复盘','cs2-utilities':'水电','cs2-network':'路网'})[s.skill]||s.skill)+'</span>第 '+x.id+' 轮 · 实测补充</h2><p>'+safe(s.tip)+'</p><div class="sub">规则 '+safe(s.id)+'　·　'+safe(s.skill)+'</div></article>')
 }
 $('skills').innerHTML='<div class="sectiontitle"><h1>实测技能</h1><span>'+(demo?'历史样例':'本次出现过的规则')+'</span></div><p class="sub">按最近出现的轮次展示。相同条件下至少通过三次，最近八次达标率不低于 75%，最近一次也要通过。历史记录只用于风险提示。</p>'+(cards.join('')||'<div class="paper">还没有观察到匹配的实测技能。</div>');
}
function dialog(title,body){$('detail').innerHTML='<h2>'+safe(title)+'</h2>'+body;$('sheet').showModal();$('detail').parentElement.scrollTop=0}
$('close').onclick=()=>$('sheet').close();
$('sheet').onclick=e=>{if(e.target===$('sheet'))$('sheet').close()};
$('help').onclick=()=>dialog('市政厅旁听指南',
 '<p>'+(demo?'这里是离线预览。第 21、22 轮采用历史城市读数，项目、需求、警报、人物发言和裁决是为预览编写的示例。不会连接游戏或调用模型。':'用顶栏的执政风格按钮调整下一次决策。各局可独立发言、互相质疑，市长执行操作。旧会议保留当时的部门。')+'</p><h3>点选角色</h3><p>点击画面中的局长或右侧提案查看依据和复查条件。点击市长即可回到裁决。</p><h3>看懂数字</h3><p>彩色数值是本轮推进前后的差，供电满足率是全城已满足需求的比例。缺少采样时显示未采样。</p><h3>各局如何开会</h3><p>市长沿用当前思考设置。千问模式下，审计局、发展局和财政局有较多思考时间，其他局使用中档。点顶栏的模型按钮可切换执政团队，也可单次邀请 DeepSeek 参谋。特邀意见不直接执行。每次推进时十局并行参会，近一小时次数仅供统计。市长依据新读数决策，会后送达的发言会单独标注，不会混入下一轮。</p><p>采纳标记只根据市长明确给出的裁决。技能生效还需要实测验证。</p>');
$('insights').onclick=()=>{
 const m=display(),b=m.before,a=m.after||{};
 let fields=[['cash','城市资金'],['balance','月度结余'],['population','居民人口'],['upkeep','维护费'],['tax','税收'],['loan','贷款'],['powerNeed','用电需求'],['powerServed','实际供电']];
 let t=fields.filter(([k])=>k in b||k in a).map(([k,v])=>{
 let d=a[k]-b[k];
 return '<tr><td>'+v+'</td><td>'+fmt(b[k])+'</td><td>'+fmt(a[k])+'</td><td>'+diff(d)+'</td></tr>'
 }).join('');
 dialog('第 '+m.id+' 轮 · 数据复盘','<p>'+safe(m.action)+(Object.hasOwn(platforms,m.style)?' · '+platforms[m.style][0]+' · 施工回执 '+fmt(m.works)+' 笔':'')+'　·　推进 '+safe(m.hours)+' 个游戏小时</p><table><thead><tr><th>指标</th><th>推进前</th><th>推进后</th><th>变化</th></tr></thead><tbody>'+t+'</tbody></table><h3>观测记录</h3>'+
 m.events.map(x=>'<p>'+safe(x)+'</p>').join('')+m.checks.map(x=>'<p>'+safe(x)+'</p>').join('')+
 (!m.after?'<p>本轮还没有可对比的读数。</p>':'')+(m.sample?'<p class="sub">样本 '+safe(m.sample)+'</p>':'')+(demo?'<p class="sub">历史读数 · 部门台词与裁决为演示内容。</p>':''))
};
async function poll(){
 try{
 let r=await fetch('state',{cache:'no-store',signal:AbortSignal.timeout(9000)});
 if(r.status===401||r.status===403){
  data={meetings:[],mode:'live'};offline=true;
  if($('sheet').open)$('sheet').close();
  document.body.classList.remove('reading');render();
  $('blank').querySelector('p').textContent='请重新打开本页并登录。';return
 }
 if(!r.ok)throw new Error('offline');
 const next=await r.json();if(next.mode!=='live')throw new Error('unexpected');
 if(next.syncedAt&&Math.abs(Date.parse(r.headers.get('Date'))-next.syncedAt)>30000)throw new Error('stale');
 if(next.version!==data.version||next.calls!==data.calls||next.styleRev!==data.styleRev||next.modelRev!==data.modelRev||next.cloudUsed!==data.cloudUsed||offline){
 if(data.meetings.length&&next.meetings[0]?.id!==data.meetings[0]?.id&&!pinned){selected='mayor';playTone(660)}
 data=next;offline=false;
 if(pinned&&!data.meetings.some(x=>x.id===pinned))pinned=null;
 render()
 }
 }catch(e){offline=true;render()}
 finally{setTimeout(poll,1800)}
}
navigate('hall');
if(!demo)poll();
