// Confirmed game readings only. A selected historical meeting keeps its original figures.
function drawRoadmap(){
 const plan=data.roadmap,el=$('roadmap'),btn=$('goals');
 const visible=!!plan&&!pinned&&step<0;
 el.hidden=btn.hidden=!visible;
 if(!visible)return null;
 const s=plan.current,x=plan.level;
 const progress=(n,d)=>d>0?Math.min(100,Math.max(0,Math.round(n*1000/d)/10)):0;
 const pop=progress(s.population,plan.target);
 const xp=progress(x.xp-x.base,x.threshold-x.base);
 const levelOK=[x.level,x.next,x.base,x.threshold,x.xp].every(Number.isFinite);
 const levelText=levelOK?'等级 '+x.level+' → '+x.next:'等待里程碑读数';
 function rail(label,value,pc,kind,note){
  return '<div class="routeTrack '+kind+'"><div><b>'+label+'</b><strong>'+value+'</strong></div><div class="rail" aria-hidden="true"><i style="width:'+pc+'%"></i></div><small>'+note+'</small></div>'
 }
 const ready=levelOK&&x.xp>=x.threshold;
 const xpText=levelOK?fmt(x.xp)+' / '+fmt(x.threshold)+' XP':'';
 const next=ready?'已达到经验门槛，等待游戏确认晋级':levelOK?'本级 '+xp+'%　还差 '+fmt(x.threshold-x.xp)+' XP':'由游戏确认等级与解锁项';
 btn.textContent='发展目标';
 const checks=[[s.population>=plan.target,'人口'],[s.cash>=0&&s.balance>=0,'财政'],[s.powerNeed>0&&s.powerServed>=s.powerNeed&&s.shortages?.length===0,'水电排污']];
 el.innerHTML='<div class="routeTop"><b><span aria-hidden="true">⚑</span> 城市发展路线图</b><span>'+(demo?'离线示例':(offline?'离线 · ':'')+'采样 '+safe(plan.at.slice(-8)))+'</span></div>'+
 '<div class="routePair">'+rail(levelText,xpText,xp,'xp',next)+rail('居民人口',fmt(s.population)+' / '+fmt(plan.target)+' 人',pop,'homes','完成 '+pop+'%　下一站 '+fmt(plan.upcoming)+' 人')+'</div>'+
 '<div class="routeFoot"><div>'+checks.map(([ok,name])=>'<span class="'+(ok?'met':'todo')+'">'+(ok?'✓ ':'○ ')+name+'</span>').join('')+'</div><b>连续达标 '+plan.streak+' / '+plan.required+'</b><button class="go" id="viewPath">验收记录 ›</button></div>';
 $('viewPath').onclick=btn.onclick=openRoadmap;
 return demo?null:s
}
function openRoadmap(){
 const v=data.roadmap;if(!v)return;
 const s=v.current,l=v.level;
 const steps=[...v.earned.map(r=>[r.goal,'通过',r.at.slice(5,16)]),[v.target,'当前',v.streak+' / '+v.required+' 次达标'],[v.upcoming,'下一站','']];
 const advances=(v.upgrades||[]).map(r=>'<div class="routeStep"><span>晋级</span><b>等级 '+fmt(r.level)+'</b><small>'+safe(r.at.slice(5,16))+'</small></div>').join('');
 const marks=steps.map(([n,title,detail])=>'<div class="routeStep '+(title==='当前'?'active':'')+'"><span>'+title+'</span><b>'+fmt(n)+' 人</b><small>'+safe(detail)+'</small></div>').join('');
 const rows=v.recent.map(r=>'<tr><td>'+safe(r.at.slice(-8))+'</td><td>'+fmt(r.population)+'</td><td>'+fmt(r.balance)+'</td><td>'+(r.ok&&r.population>=v.target?'达标':'未达标')+'</td></tr>').join('');
 dialog('城市发展路线图','<p class="sub">'+(demo?'离线示例。':'')+''+(v.focus?safe(v.focus)+'。':'')+'当前人口 '+fmt(s.population)+' 人。每次成功推进游戏后核验一次，连续 '+v.required+' 次人口达到 '+fmt(v.target)+'、资金和月结余非负、供电满足且水电排污无短缺，自动转入下一阶段。已通过的阶段保留记录。</p>'+
 '<div class="routeSteps">'+marks+advances+'</div><h3>最近验收 · 按当前目标</h3>'+
 (rows?'<table class="goalTable"><thead><tr><th>回执时间</th><th>人口</th><th>月结余</th><th>验收</th></tr></thead><tbody>'+rows+'</tbody></table>':'<p>等待首次推进回执。</p>')+
 '<p class="sub">重复查询不增加次数。发展阶段由市政厅验收，游戏等级由游戏确认。升级后市长复查解锁项和发展点，重新安排各局项目。</p>')
}
