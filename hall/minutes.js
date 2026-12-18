// Render reported statements and facts only. No inference from hidden model output.
let fullHistory=!initial,scrollSession='',flowStamp='',stickyChat=true;
function statements(m){
 const entries=[];
 const post=(role,time,title,body,extra='')=>entries.push({role,time,title,body,extra,name:deptName(role,m)});
 post('',m.time,'第 '+m.id+' 轮 · '+(Object.hasOwn(desks,m.model)?desks[m.model]+' · ':'')+m.action,'推进 '+m.hours+' 个游戏小时');
 const speakers=Object.entries(m.advisors).filter(([,a])=>a.status==='ready').sort((a,b)=>(a[1].seconds||0)-(b[1].seconds||0));
 for(const [k,a] of speakers){
  post(k,a.at||(a.seconds!=null?'+'+a.seconds+' 秒':''),a.stance,a.advice,a.check?'复查 · '+a.check:'');
 }
 const failed=Object.entries(m.advisors).filter(([,a])=>!a.late&&['error','expired','capped'].includes(a.status));
 if(failed.length)post('','','简报状态',failed.map(([k,v])=>deptName(k,m)+' · '+(v.category==='incomplete'?'回复未完整返回':statusLabels[v.status])).join('　'));
 if(m.after){
  const d=k=>diff(m.after[k]-m.before[k]);
  post('',m.readAt||'','读数更新','人口 '+d('population')+'　资金 '+d('cash')+'　月结余 '+d('balance'));
 }
 let later=(m.events||[]).map((t,i)=>({time:m.eventTimes?.[i]||'',text:t}));
 for(const [k,a] of Object.entries(m.advisors))if(a.late)later.push({role:k,time:a.at,text:a.advice,check:a.check});
 if(m.expert)later.push({time:m.expert.at,guest:m.expert});
 if(m.resolution)later.push({time:m.decidedAt||'',verdict:true,text:m.resolution});
 const relative=t=>t?(t<m.time?'1':'0')+t:'';
 later.sort((a,b)=>relative(a.time).localeCompare(relative(b.time)));
 for(const v of later){
  if(v.guest){
   const g=v.guest;
   entries.push({role:'expert',time:v.time,title:'DeepSeek · 特邀专家',body:g.status==='ready'?g.advice:g.status==='working'?'正在咨询…':'本次未收到有效建议，未重试。',extra:g.status==='ready'?(g.check?'复核 · '+g.check+'　':'')+(g.delivered?'已送达千问':'仅供参考'):''});
  }else if(v.role)post(v.role,v.time,'会后补充 · 未交市长',v.text,v.check);
  else if(v.verdict)post('mayor',v.time,'裁决',v.text);
  else post('',v.time,'记录',v.text);
 }
 return entries;
}
function bubble(v){
 const t=v.time?'<time>'+safe(v.time)+'</time>':'';
 if(v.role==='expert')return '<div class="line guestLine"><span class="guestBadge">DS</span><div class="words"><div class="by"><strong>'+safe(v.title)+'</strong>'+t+'</div><div class="bubble">'+safe(v.body)+(v.extra?'<div class="test">'+safe(v.extra)+'</div>':'')+'</div></div></div>';
 if(!v.role)return '<div class="notice">'+t+'<b>'+safe(v.title)+'</b><span>'+safe(v.body.replaceAll('**',''))+'</span></div>';
 let k=v.role;
 return '<div class="line '+(k==='mayor'?'right':'')+'">'+portrait(k)+'<div class="words"><div class="by"><strong>'+v.name+'</strong>'+plate(k,v.title)+t+'</div><div class="bubble">'+safe(v.body.replaceAll('**',''))+(v.extra?'<div class="test">'+safe(v.extra)+'</div>':'')+'</div></div></div>'
}
function newest(){
 let l=$('chatlog');stickyChat=true;l.scrollTop=l.scrollHeight;$('catchUp').classList.remove('hot')
}
function renderMinutes(m){
 const list=$('chatlog'),thread=fullHistory?data.meetings.slice().reverse().map(x=>x.id===m.id?m:x):[m];
 if(!$('talkIcon').firstChild){
  $('talkIcon').innerHTML='<svg width="23" height="22" viewBox="0 0 24 22" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 2h20v14H11l-5 4v-4H2Z" fill="#fff7d7"/><path d="M6 9h2m3 0h2m3 0h2"/></svg>';
  $('thisRound').onclick=()=>{fullHistory=false;flowStamp='';renderMinutes(display())};
  $('allRounds').onclick=()=>{fullHistory=true;flowStamp='';renderMinutes(display())};
  $('catchUp').onclick=newest;
  list.onscroll=()=>{stickyChat=list.scrollTop+list.clientHeight>=list.scrollHeight-20;if(stickyChat)$('catchUp').classList.remove('hot')};
  const expand=()=>{
   const big=$('minutes').classList.toggle('maximized');document.body.classList.toggle('reading',big);
   $('expandChat').textContent=big?'×':'⤢';$('expandChat').title=big?'收起对话':'展开对话';
   $('expandChat').setAttribute('aria-label',$('expandChat').title);
   if(stickyChat)requestAnimationFrame(newest)
  };
  $('expandChat').onclick=expand;
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('reading'))expand()});
 }
 $('thisRound').setAttribute('aria-pressed',String(!fullHistory));$('allRounds').setAttribute('aria-pressed',String(fullHistory));
 const latest=fullHistory?thread[thread.length-1]:m;
 const busy=Object.keys(latest.advisors).filter(k=>latest.advisors[k].status==='working');
 $('talkStatus').textContent=demo?'演示台词':offline?'连接中断':latest===row()&&!pinned?'实时同步':'会议回看';
 $('chatNote').textContent=offline?'同步中断，当前显示最后一份记录':busy.length?busy.map(k=>deptName(k,latest)).join('、')+' 正在准备发言':demo?'离线演示 · 点击顶部回放会议':latest.activity||'按送达顺序展示公开发言、裁决与操作记录';
 const lines=thread.flatMap(statements);
 const key=fullHistory?'all':String(m.id);
 const content=JSON.stringify(lines);
 if(flowStamp===content&&scrollSession===key)return;
 const follow=stickyChat||scrollSession!==key;
 const top=list.scrollTop;
 const children=[...list.children];
 let equal=scrollSession===key?0:-1;
 if(equal>=0)while(equal<children.length&&equal<lines.length&&children[equal].dataset.fingerprint===JSON.stringify(lines[equal]))equal++;
 for(let i=children.length-1;i>=Math.max(0,equal);i--)children[i].remove();
 for(const v of lines.slice(Math.max(0,equal))){
  list.insertAdjacentHTML('beforeend',bubble(v));const child=list.lastElementChild;child.dataset.fingerprint=JSON.stringify(v);
  const c=child.querySelector('canvas');if(c)art.portrait(c,c.dataset.face)
 }
 flowStamp=content;scrollSession=key;
 if(follow)newest();else{list.scrollTop=top;$('catchUp').classList.add('hot')}
}
