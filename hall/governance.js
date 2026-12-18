const platforms={
 cautious:['保守型','先稳财政','优先修复现有设施。赤字期只做刚需和低风险补缺。','M3 5h2V4h3V3h4v1h3v1h2v7h-2v3h-2v2h-2v1H9v-1H7v-2H5v-3H3z'],
 balanced:['均衡型','稳步发展','兼顾入住、就业和收支。先看上一片的吸纳情况，再扩下一片。','M9 3h2v2h7v2h-2l3 6h-8l3-6h-3v9h4v2H5v-2h4V7H6l3 6H1l3-6H2V5h7z'],
 aggressive:['进取型','优先扩建','优先增加实际入住和就业，允许短期赤字。给市长设定 10 万现金储备目标。','M2 17v-5h4v5zm6 0V9h4v8zm6 0V6h-3V4h2V2h4v2h2v2h-1v11z']
};
let pendingStyle=null,styleTimeout,previewStyle='aggressive',toastTimeout;
function insignia(style){
 return '<svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path d="'+platforms[style][3]+'"/></svg>';
}
function announceStyle(text){
 const note=$('styleNotice');
 note.textContent=text;note.hidden=false;
 clearTimeout(toastTimeout);
 toastTimeout=setTimeout(()=>note.hidden=true,4800)
}
function currentStyle(){return demo?previewStyle:Object.hasOwn(platforms,data.style)?data.style:null}
function styleReady(){return demo||(!offline&&currentStyle()&&/^[a-f0-9]{24}$/.test(data.styleRev))}
function refreshStyle(){
 const b=$('govern'),style=currentStyle();
 if(pendingStyle&&data.styleRev&&pendingStyle.rev!==data.styleRev){
  announceStyle(style===pendingStyle.style?'已切换到'+platforms[style][0]+'，从下一次决策起采用。':'风格已在其他页面更新，请重新选择。');
  clearTimeout(styleTimeout);pendingStyle=null
 }
 const label=pendingStyle?'确认中':style?platforms[style][0]:'待连接';
 b.innerHTML=(style?insignia(style):'')+'<span>'+label+'</span><i></i>';
 b.dataset.style=style||'';
 b.setAttribute('aria-label','切换执政风格，当前'+label);
 b.disabled=!!pendingStyle||!styleReady();
 b.title=b.disabled?'等待市政厅确认连接':'切换执政风格'
}
function openStyle(){
 const current=currentStyle(),rev=data.styleRev,latest=data.meetings[0];
 if(!styleReady()||pendingStyle)return;
 const state=data.roadmap?.current||latest?.after||latest?.before;
 let summary='';
 if(!demo&&state&&Number.isFinite(state.population)){
  let goal=data.roadmap?.target||(state.population<500?500:1000*(Math.floor(state.population/1000)+1));
  summary='<div class="goalLine"><b>进取目标</b> '+fmt(state.population)+' → '+fmt(goal)+' 人'+(Number.isInteger(latest.idle)?'<br>截至第 '+latest.id+' 轮推进前，'+(latest.idle?'连续 '+latest.idle+' 轮未确认施工':'已确认 '+latest.works+' 笔施工'):'')+'</div>'
 }
 const choices=Object.entries(platforms).map(([k,[label,title,desc]])=>
 '<button data-platform="'+k+'" aria-pressed="'+(k===current)+'" '+(k===current?'disabled':'')+'><span>'+insignia(k)+'</span><div><b>'+label+' · '+title+'</b><small>'+desc+'</small></div><em>'+(k===current?'当前':'切换')+'</em></button>').join('');
 dialog('执政风格','<p class="sub">'+(demo?'离线演示，仅预览按钮效果，不会改变游戏。':'点选后，市长从下一次决策开始采用，各局从下次开会开始采用。正在执行的操作会继续。')+'</p><div id="choices">'+choices+'</div>'+summary+
 (demo?'':'<p class="sub">风格调整决策优先级，具体项目由市长决定。现金储备是决策目标，施工回执也不等于居民已入住。</p>'));
 $('choices').querySelectorAll('button').forEach(b=>b.onclick=()=>setStyle(b.dataset.platform,rev))
}
async function setStyle(style,rev){
 $('sheet').close();
 if(!Object.hasOwn(platforms,style))return;
 if(demo){previewStyle=style;refreshStyle();announceStyle('预览'+platforms[style][0]+' · 未连接游戏');return}
 if(!styleReady()||rev!==data.styleRev||pendingStyle){announceStyle('状态已变化，请重新打开执政风格。');return}
 const request={style,rev};
 pendingStyle=request;refreshStyle();
 function failed(text){
  if(request!==pendingStyle)return;
  pendingStyle=null;clearTimeout(styleTimeout);refreshStyle();announceStyle(text)
 }
 styleTimeout=setTimeout(()=>failed('暂未收到市长端确认，请稍后核对当前风格。'),15000);
 try{
  let r=await fetch('style',{method:'POST',credentials:'same-origin',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(6500),
   headers:{'Content-Type':'application/json','X-City-Hall':'style-v1'},body:JSON.stringify(request)});
  if(![202,204].includes(r.status))failed(r.status===409?'当前风格已更新，请重新选择。':r.status===401?'请重新登录市政厅。':'未能提交，请核对连接。')
 }catch{failed('连接中断，请核对当前风格。')}
}
document.getElementById('govern').onclick=openStyle;

const desks={qwen:'自备模型',deepseek:'DeepSeek 云端'};
function refreshModel(){
 const b=$('models');
 const effort=x=>({off:'关闭',low:'低',high:'高',max:'最高'})[x]||'未设置';
 b.disabled=false;
 b.dataset.model=data.model==='deepseek'?'deepseek':'qwen';
 b.textContent=demo?'模型说明':(data.model==='deepseek'?desks.deepseek:desks.qwen);
 b.onclick=()=>dialog(b.textContent,demo?'<p>本页是离线回放，不会调用模型或修改城市。想让市长上任，可以在 Windows 启动器中选择本机模型、SSH 连接或 DeepSeek 云端。</p>':
  data.model==='deepseek'?'<p><strong>'+safe(data.cloudModel)+'</strong> · 本次已请求 '+fmt(data.cloudUsed)+' / '+fmt(data.cloudLimit)+' 次</p>'+
  '<p>市长思考「'+effort(data.mayorEffort)+'」　十局思考「'+effort(data.advisorEffort)+'」</p>'+
  '<p>思考强度可在下次启动前分别调整。市长和十局共用你的 DeepSeek 账户，按用量计费。请求上限只限制次数。请在启动器中停止市长，关闭网页后仍会继续运行。</p>':
  '<p>市长和十个部门使用你选择的推理服务。停止市长后，可在启动器中更换模型。</p>');
}
