const cityTV = (() => {
 const id=k=>document.getElementById(k);
 const player=id('cityVideo'), box=id('broadcast'), flag=id('liveFlag'), hint=id('videoHint');
 const buttons=[...document.querySelectorAll('[data-view]')];
 const MSE=window.MediaSource || window.ManagedMediaSource;
 const format='video/mp4; codecs="avc1.42C028"';
 let allowed=false, view='hall';
 let active=null, retry=0, timer=0, blocked=false, away=false;

 function status(title,description=''){
  flag.textContent=title;
  flag.dataset.play=String(!description);
  hint.textContent=description;
  hint.hidden=!description;
 }
 function close(){
  clearTimeout(timer);timer=0;
  if(!active)return;
  const old=active;active=null;
  old.abort.abort();clearInterval(old.watch);
  player.pause();player.removeAttribute('src');player.load();
  URL.revokeObjectURL(old.url);
 }
 function fail(session,reason){
  if(active!==session)return;
  close();
  retry++;
  blocked=retry>=4;
  status('未连接',reason+(blocked?'，请稍后重试':'，正在重连…'));
  id('retryVideo').hidden=false;
  if(!blocked)timer=setTimeout(()=>{timer=0;sync()},Math.min(12000,1500*retry));
 }
 async function start(){
  id('retryVideo').hidden=true;
  if(!MSE?.isTypeSupported(format)){
   status('不支持','当前浏览器不支持此直播格式，请使用新版 Edge、Chrome 或 Safari');
   blocked=true;return;
  }
  const source=new MSE(), abort=new AbortController(), url=URL.createObjectURL(source);
  const session=active={abort,url}, signal=abort.signal;
  status('连接中','正在连接城市摄像机…');
  let last=performance.now(), received=last, progressed=0, ready=false;
  session.watch=setInterval(()=>{
   if(active!==session)return;
   if(player.currentTime!==progressed){progressed=player.currentTime;last=performance.now()}
   if(performance.now()-Math.min(last,received)>(ready?9000:17000))fail(session,'游戏画面暂不可用');
  },1000);
  try{
   player.muted=true;player.disableRemotePlayback=true;
   player.addEventListener('playing',()=>{
    if(active!==session)return;
    box.style.setProperty('--screen',player.videoWidth+'/'+player.videoHeight);
    ready=true;retry=0;status('直播中');
   },{signal});
   player.addEventListener('error',()=>fail(session,'解码中断'),{signal});
   const opened=new Promise(resolve=>{
    source.addEventListener('sourceopen',resolve,{once:true,signal});
    signal.addEventListener('abort',resolve,{once:true});
   });
   player.src=url;
   await opened;
   if(signal.aborted)return;
   const buffer=source.addSourceBuffer(format);
   buffer.mode='sequence';
   const resp=await fetch('video',{headers:{'X-City-Hall':'live-v1'},signal,cache:'no-store',credentials:'same-origin'});
   if(resp.status===503){
    close();blocked=true;id('retryVideo').hidden=false;
    status('未启用','请先运行「安装本机直播.cmd」，并保持游戏窗口打开。');return;
   }
   if(resp.status===429 || resp.status===409){
    retry=4;fail(session,'另一个页面正在播放');return;
   }
   if(!resp.ok || !resp.body || !resp.headers.get('content-type')?.startsWith('video/mp4'))throw Error();
   const reader=resp.body.getReader();
   function idle(){
    if(!buffer.updating||signal.aborted)return Promise.resolve();
    return new Promise(resolve=>{
     function done(){signal.removeEventListener('abort',done);resolve()}
     signal.addEventListener('abort',done,{once:true});
     buffer.addEventListener('updateend',done,{once:true});
    });
   }
   while(!signal.aborted){
    const {value,done}=await reader.read();
    if(done||signal.aborted)break;
    received=performance.now();
    buffer.appendBuffer(value);
    await idle();
    if(signal.aborted||!buffer.buffered.length)continue;
    const end=buffer.buffered.end(buffer.buffered.length-1);
    if(end-player.currentTime>2.3)player.currentTime=Math.max(0,end-.85);
    if(player.paused)player.play().catch(()=>{if(!signal.aborted)status('已暂停','点击画面继续播放')});
    if(player.currentTime>14 && buffer.buffered.start(0)<player.currentTime-12){
     buffer.remove(0,player.currentTime-6);
     await idle();
    }
   }
  }catch(_){}
  if(!signal.aborted)fail(session,'直播信号中断');
 }
 function sync(){
  const visible=allowed && view!=='hall';
  id('viewbar').hidden=!allowed;
  id('hall').dataset.tv=visible?view:'hall';
  id('room').hidden=visible;box.hidden=!visible;
  for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.view===view));
  if(!visible||away||document.hidden){
   close();blocked=false;retry=0;
   if(!visible&&document.fullscreenElement===box)document.exitFullscreen().catch(()=>{});
   return;
  }
  if(!active&&!timer&&!blocked)start();
 }
 function choose(which){
  view=which;blocked=false;retry=0;
  sync();
 }
 for(const b of buttons)b.onclick=()=>choose(b.dataset.view);
 id('exitVideo').onclick=()=>choose('hall');
 id('retryVideo').onclick=()=>{close();choose(view)};
 hint.onclick=()=>{if(active)player.play().catch(()=>{})};
 id('zoomVideo').onclick=async()=>{
  try{
   if(document.fullscreenElement===box)await document.exitFullscreen();
   else if(box.requestFullscreen)await box.requestFullscreen();
   else player.webkitEnterFullscreen?.();
  }catch(_){}
 };
 document.addEventListener('fullscreenchange',()=>{
  const label=document.fullscreenElement===box?'退出全屏':'全屏观看';
  id('zoomVideo').title=label;id('zoomVideo').setAttribute('aria-label',label);
 });
 document.addEventListener('visibilitychange',sync);
 window.addEventListener('pagehide',()=>{away=true;sync()});
 window.addEventListener('pageshow',()=>{away=false;sync()});
 return {update(enabled){allowed=enabled&&location.hostname==='127.0.0.1';sync()}};
})();
