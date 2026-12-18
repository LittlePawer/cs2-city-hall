// Original low-resolution sprites, scenery and tabletop model. All coordinates in art pixels.
const art=(()=>{
const W=400,H=222, ink='#212f40', white='#fff8d8', wood='#995039',lite='#f4b45d',dark='#593641';
const oldPos={finance:[43,111],planning:[111,93],mayor:[200,84],utility:[289,93],audit:[357,111]};
const councilPos={finance:[32,94],economy:[91,79],planning:[150,72],mayor:[211,68],utility:[282,79],audit:[362,94],
 welfare:[39,164],sanitation:[108,149],transport:[292,149],services:[361,164]};
const marketPos={...councilPos,finance:[30,93],economy:[86,81],planning:[142,75],mayor:[200,70],market:[258,75],utility:[314,81],audit:[370,93]};
let pos=oldPos;
function arrange(expanded){
 const next=expanded===3?marketPos:expanded?councilPos:oldPos;
 if(next!==pos){pos=next;bg=fg=null}
 return pos
}
let g;
const r=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(Math.round(x),Math.round(y),w,h)};
function box(x,y,w,h,c,b=ink,t=1){r(x,y,w,h,b);r(x+t,y+t,w-2*t,h-2*t,c)}
function rect(x,y,w,h,c,t=2){r(x+t,y,w-2*t,h,c);r(x,y+t,w,h-2*t,c)}
function oval(x,y,rx,ry,c){for(let j=-ry;j<=ry;j++){let dx=Math.round(rx*Math.sqrt(1-j*j/(ry*ry)));r(x-dx,y+j,dx*2+1,1,c)}}
function ln(x,y,X,Y,c,n=1){let l=Math.max(Math.abs(X-x),Math.abs(Y-y),1);for(let i=0;i<=l;i++)r(x+(X-x)*i/l,y+(Y-y)*i/l,n,n,c)}
function poly(p,c){for(let j=Math.min(...p.map(a=>a[1]));j<Math.max(...p.map(a=>a[1]));j++){
 const xs=[];for(let i=0;i<p.length;i++){let a=p[i],b=p[(i+1)%p.length];if((a[1]<=j&&b[1]>j)||(b[1]<=j&&a[1]>j))xs.push(Math.round(a[0]+(b[0]-a[0])*(j-a[1])/(b[1]-a[1])))}
 xs.sort((a,b)=>a-b);for(let i=1;i<xs.length;i+=2)r(xs[i-1],j,xs[i]-xs[i-1]+1,1,c)
}}
function shine(x,y,c){r(x-2,y,5,1,c);r(x,y-2,1,5,c)}
function face(id,x,y,blink=false){
 const mayor=id==='mayor', fin=id==='finance', plan=id==='planning', util=id==='utility',audit=id==='audit';
 const [coat,shirt,hair,hl,skin,shade]={
 finance:['#218574','#76c9a1','#6c3732','#b85a38','#ffdcaa','#ef9966'],
 planning:['#35689b','#70b8d0','#283c51','#496079','#f3b47d','#d77650'],
 mayor:['#274864','#47769b','#242c40','#444e67','#ffda9d','#e89865'],
 utility:['#d76535','#ffb13a','#603731','#824836','#c9875d','#a6543f'],
 market:['#14786f','#69cda0','#592e3c','#b85845','#ffd5a2','#d78665'],
 economy:['#704432','#daa352','#332a31','#6a4040','#e9b387','#c87b52'],
 welfare:['#bc4367','#ff98a2','#512642','#963f5b','#ffd6a8','#e88a6f'],
 sanitation:['#36805a','#9fc94e','#253733','#497155','#df9b69','#bf6246'],
 transport:['#254985','#618ee7','#242d38','#475466','#ffce92','#e48958'],
 services:['#389da2','#acedef','#704133','#ab6448','#ffdcbd','#ea9c73'],
 audit:['#745597','#ad88cb','#493657','#71567c','#ffdebb','#ea947d']
 }[id];
 g.save();g.translate(x,y);
 // jackets, collars and sleeves
 rect(-20,10,40,23,ink,5);rect(-18,12,36,20,coat,4);
 rect(-16,13,32,9,shirt,4);r(-11,16,22,16,coat);
 poly([[-10,12],[10,12],[0,30]],white);poly([[-4,16],[4,16],[2,19],[4,26],[0,30],[-4,26],[-2,19]],mayor?'#de5247':fin?'#e99030':coat);
 if(util){for(let k of [-12,9]){r(k,14,4,16,'#ffe355');r(k,22,4,3,white)}}
 if(mayor){r(10,18,4,5,'#eb972b');r(10,18,4,3,'#ffe47b');r(11,19,2,1,white)}
 if(fin){oval(7,-20,10,9,ink);oval(7,-20,8,7,hair);r(4,-26,6,2,hl);r(1,-18,13,3,'#fac33f')}
 if(audit||fin){rect(-19,-12,38,29,ink,4);rect(-17,-12,34,28,hair,4)}
 rect(-17,-16,34,28,ink,5);rect(-19,-11,38,15,ink);rect(-14,-19,28,27,ink,4);
 rect(-12,6,24,10,ink,4);r(-7,14,14,3,ink);
 rect(-17,-12,34,21,hair,4);rect(-13,-17,26,21,hair);
 rect(-15,-8,30,19,shade,3);rect(-12,4,24,10,shade,3);r(-6,13,12,2,shade);
 for(let a of [-1,1]){rect(17*a-3,0,6,8,ink);r(17*a-1,2,3,4,shade)}
 rect(-13,-8,26,17,skin,2);rect(-11,1,22,11,skin,3);r(-7,11,14,2,skin);
 if(!util){
  r(-15,-13,29,5,hair);r(-12,-16,23,3,hair);
  if(audit){r(-14,-9,28,5,hair);r(-13,-4,7,2,hair);r(3,-5,11,2,hair);r(-16,-5,3,18,hair);r(14,-6,3,20,hair);r(-13,-12,17,3,hl);r(5,-12,4,3,hl);r(8,-6,6,2,'#ffcc61');r(10,-8,2,6,'#ffcc61')}
  else {
   poly([[-16,-12],[10,-15],[3,-9],[-7,-3],[-11,-3],[-14,2]],hair);
   poly([[3,-14],[14,-12],[15,1],[10,-5]],hair);
   rect(-9,-20,16,8,ink,2);r(-8,-18,15,6,hair);
   r(-10,-14,12,3,hl);r(-13,-12,5,3,hl);r(3,-14,4,2,hl);
   if(plan){r(-12,-20,7,4,ink);r(-14,-21,5,2,ink);r(-5,-9,14,3,hair)}
   if(mayor){r(-12,-18,16,4,hair);r(-15,-17,5,3,ink);r(-14,-14,7,3,hl);r(-9,-16,10,2,hl);r(7,-12,5,2,hl)}
  }
 }else{
  rect(-18,-20,36,16,ink,5);rect(-14,-23,28,12,ink,4);rect(-16,-18,32,12,'#eda126',3);
  rect(-12,-21,24,14,'#ffd452',2);r(-11,-18,6,3,white);
  box(-4,-24,9,18,'#ffc534','#9f5b28');r(-2,-22,2,14,'#fff095');
  rect(-21,-9,42,6,ink);r(-19,-8,38,3,'#ffb627');r(-16,-8,27,1,'#fff193');
  r(-2,-18,5,6,'#fff4bb');r(0,-17,1,4,'#eb7732')
 }
 if(id==='welfare'){
  rect(-17,-12,35,5,'#f9889b');oval(-13,-12,4,4,'#ffcf64');r(-14,-13,3,3,white);
  for(let x of [-17,15])rect(x,5,4,11,hair,1);
 }
 if(id==='services'){
  rect(-13,-22,26,13,ink,3);rect(-11,-21,22,10,white,2);r(-1,-20,3,8,'#d34941');r(-4,-18,9,3,'#d34941')
 }
 if(id==='transport'||id==='sanitation'){
  rect(-18,-21,36,14,ink,4);rect(-16,-19,32,10,coat,3);r(-16,-13,32,3,shirt);box(-18,-10,38,4,coat);r(-3,-18,6,5,'#fcda6b');
  if(id==='sanitation'){r(-15,16,4,9,'#efea74');r(11,16,4,9,'#efea74')}
 }
 if(id==='market'){
   rect(-17,-21,30,7,ink,2);r(-15,-20,27,6,'#1d8f7b');r(-12,-19,12,2,'#80dbaa');
   r(-17,-15,32,3,'#115257');r(6,-16,2,3,'#f4cc4f');r(9,-18,2,5,'#ffe583');r(12,-20,2,7,'#ffbd49');
   r(-13,16,4,3,'#ffc548');r(-12,15,2,5,'#ffed9d')
 }
 if(id==='economy'){
   r(-15,-14,6,10,'#d4d6b7');r(12,-12,4,9,'#d4d6b7');r(-9,9,7,3,hair);r(2,9,7,3,hair);
 }
 for(let a of [-1,1]){
  const k=7*a;
  r(k-3,-2,5,1,hair);
  r(k-2,blink?4:1,4,blink?1:6,ink);if(!blink)r(k-1,1,1,2,'#fffde0');
  r(k-3,7,6,2,util?'#b9563d':'#ef8967');
  if(fin||plan||id==='economy'||id==='market'){let frame=fin?'#7d412c':ink;
   r(k-6,-1,12,2,frame);r(k-6,1,2,5,frame);r(k+4,1,2,5,frame);r(k-4,6,8,2,frame);r(k-4,1,2,1,white);r(-2,1,4,2,frame)}
 }
 if(fin){r(-18,6,3,4,'#ffcf42');r(16,6,3,4,'#ffcf42')}
 if(util){r(-6,9,12,3,hair);r(-8,10,3,3,hair);r(5,10,3,3,hair);r(-3,11,6,1,white)}
 else {r(-2,10,4,1,'#873e3b');if(!audit){r(-3,9,1,1,'#873e3b');r(2,9,1,1,'#873e3b')}}
 g.restore()
}
function chair(x,y){rect(x-24,y-14,48,55,dark,5);rect(x-22,y-12,44,51,'#ab643e',5);rect(x-20,y-11,40,50,'#24424b',5);rect(x-19,y-10,38,47,'#357378',5);r(x-15,y-9,30,2,'#5f9890')}
function tree(x,y,s){r(x-1,y,3,s,'#664535');oval(x,y,s,s+2,'#315c54');oval(x-1,y-2,s-1,s,'#4f9462');oval(x-2,y-4,s-3,s-3,'#a9c357')}
function plant(x,y){
 const leaf=['#305946','#43815d','#83a950','#a5c95b'];
 for(let i=0;i<9;i++){
 let a=x+Math.round(Math.sin(i*4.1)*(i%2?19:13)),b=y-17-Math.round(Math.cos(i*3.4)*12)-i*2;
 ln(x,y,a,b,'#235447',2);oval(a,b,6,9,leaf[i%3]);r(a-2,b-5,2,5,leaf[i%3+1]);r(a,b,2,8,'#356146')
 }
 box(x-10,y,21,21,'#d2623f',dark,2);r(x-7,y+4,5,13,'#f39853');box(x-12,y-2,25,7,'#ffae66',dark,2)
}
function backdrop(){
 r(0,0,W,H,'#ffd693');
 for(let x=0;x<W;x+=9)r(x,0,1,147,'#eebc7c');
 // Lights over timber panelling
 r(0,0,400,10,dark);r(0,1,400,6,wood);r(0,8,400,2,'#b76d3b');r(0,9,400,1,lite);
 r(0,92,400,62,'#753e35');for(let i=0;i<400;i+=17){box(i,96,17,50,'#b66a3d','#713d32');r(i+2,98,2,42,'#df8f49')}
 r(0,92,400,3,'#f2ab5a');
 // Bay window with a coastal skyline
 box(46,0,308,101,'#72c6dc',dark,3);
 for(let i=0;i<8;i++)r(49,14+i*9,302,9,['#78c9df','#85d4e4','#92dbe7','#a1e2e9','#b3e9e7','#c4eee3','#d6f3e0','#ffefc1'][i]);
 oval(263,31,15,15,'#ffe193');oval(263,31,12,12,'#fff3b2');
 for(let [x,y] of [[74,34],[121,20],[176,39],[234,16],[299,43],[326,23]]){
   rect(x-17,y,35,4,'#d9f1e9');rect(x-8,y-3,21,5,'#fff8dc');rect(x-4,y-5,11,5,'#fff8dc')
 }
 for(let i=0;i<21;i++){
  let x=47+i*15,y=45+(i*17)%27;
  r(x,y,14,89-y,'#82b4c3');r(x,y,3,90-y,'#a7d2cf');r(x+5,y-4,5,4,'#90bcc3')
 }
 for(let i=0;i<16;i++){
  const x=49+19*i, y=46+(i*13)%29, c=['#47919e','#668fa7','#65959b','#458a9a'][i%4];
  if(i===4||i===13){r(x+8,y-20,1,20,c);r(x+5,y-9,7,11,c)}
  r(x,y,17,90-y,c);r(x,y,4,89-y,'#97c9c1');r(x,y,17,2,'#bee0ce');
  for(let k=y+5;k<86;k+=5)for(let j=x+6;j<x+16;j+=4)r(j,k,2,2,(k+j)%3?'#a0d5cc':'#ffe297')
 }
 for(let i=50;i<355;i+=6)oval(i,89,6,6+i%7,i%4?'#55997a':'#87b764');
 for(let x of [79,147,183,217,253,321]){r(x-2,0,5,98,dark);r(x-1,1,2,95,'#bd7352')}
 r(49,26,302,4,dark);r(49,27,302,1,'#e2955e');
 for(let x of [46,111,289,351]){box(x-4,0,11,99,'#a65b36',dark,2);r(x-1,1,3,96,lite)}
 box(40,94,320,8,lite,dark,2);r(43,96,313,2,'#ffda88');
 for(let j of [0,1]){
  g.save();if(j){g.translate(400,0);g.scale(-1,1)}
  // curtains
  poly([[32,0],[85,0],[69,38],[52,66],[65,119],[26,119]],'#243e4b');
  poly([[34,0],[81,0],[65,36],[49,68],[59,116],[28,116]],'#237578');
  poly([[37,0],[69,0],[55,44],[46,61],[50,112],[35,112]],'#369590');
  poly([[42,0],[57,0],[43,49]],'#55b2a1');poly([[62,0],[68,0],[51,49]],'#236069');
  box(31,59,23,7,'#ef9c38',dark);r(33,60,18,2,'#ffe48e');r(53,63,2,11,lite);r(52,72,4,5,'#ffce62');
  r(0,0,12,136,wood);r(1,0,5,128,'#ad673d');r(9,0,2,128,dark);
  // wall sconce
  box(15,34,10,19,'#a56c38',dark);box(14,25,13,16,'#fff0a2',dark,2);r(17,27,5,11,'#fff9d6');box(12,23,17,5,lite,dark);r(19,18,3,5,dark);r(19,41,3,7,lite);
  g.restore()
 }
 // municipal pennant, clock
 poly([[174,0],[225,0],[225,41],[200,56],[174,41]],dark);
 poly([[176,0],[223,0],[223,39],[200,53],[176,39]],'#efad4a');
 poly([[178,0],[221,0],[221,37],[200,50],[178,37]],'#1e6671');
 r(176,2,47,4,'#ffcb5d');r(181,7,1,30,'#6ca59b');r(217,7,1,30,'#6ca59b');
 oval(200,25,16,16,dark);oval(200,25,15,15,'#ec9e35');oval(200,25,13,13,'#fff5c9');
 for(let i=0;i<12;i++)r(199+11*Math.cos(i*Math.PI/6),24+11*Math.sin(i*Math.PI/6),2,2,'#70473b');
 ln(200,25,194,21,ink,2);ln(200,25,208,20,ink,1);r(199,24,3,3,'#cd5f35');
 // parquet
 for(let j=0;j<8;j++)for(let i=-1;i<10;i++){
  let x=47*i+(j%2)*23,y=145+j*10;box(x,y,48,11,(j+i)%3?'#bd7043':'#aa593d','#8b4b36');r(x+1,y+1,45,1,'#e6904a');r(x+4,y+4,13,1,'#985138')
 }
 plant(17,117);plant(383,117);
 for(const [x,y] of Object.values(pos))if(y<125)chair(x,y);
}

function desk(){
 // curved oak dais
 for(const [y,h,c] of [[208,89,dark],[203,88,'#774337'],[195,89,'#945135']])oval(200,y,192,h,c);
 for(let i=15;i<385;i+=15){r(i,154,2,61,'#693a30');r(i+2,154,1,61,'#d38147')}

 for(const [depth,c] of [[14,ink],[12,'#8f4933'],[9,'#c26b3c'],[6,'#f4ad51'],[3,'#753e32'],[1,'#ffdc88'],[0,'#ffbb65']]){
  for(let i=5;i<=395;i++){
   let v=(i-200)/196, top=108+Math.round(56*(1-Math.sqrt(1-v*v)));
   let bottom=161+Math.round(80*Math.sqrt(1-v*v));
   r(i,top+depth,1,bottom-top,c)
  }
 }
 for(let y=109;y<222;y++){
  let left=200-Math.min(194,Math.round(Math.sqrt(Math.max(0,1-((y-164)/(y<164?56:80))**2))*196));
  if(y%11===0)r(left,y,400-2*left,1,'#e79a53');
  for(let x=left+7+(y*17)%33;x<388-left;x+=42)if((x+y)%4===0)r(x,y,6+y%7,1,'#f0a357');
  r(left,y,2,1,'#9b5031');r(left+2,y,4,1,'#ffe4a2');r(398-left,y,2,1,'#9b5031');r(394-left,y,4,1,'#ffe4a2')
 }
}
function hands(){
 // desktop pads and hands
 for(let [id,[x,y]] of Object.entries(pos)){
   let Y=y+25;
   oval(x,Y+2,28,4,'#ce8240');
   for(let a of [-1,1]){let u=x+a*16;rect(u-6,Y-5,12,8,ink);rect(u-4,Y-4,9,6,'#ffd29a');r(u-3,Y,6,2,'#df9564')}
   box(x-22,Y+2,44,14,'#a56332','#562e2d',2);r(x-21,Y+3,42,1,'#ecaf5c')
 }
}
function papers(x,y){
 box(x+2,y-2,23,14,'#f2e7bf','#a2673c');box(x,y,22,14,'#fff5d2','#ad7248');r(x+3,y+3,10,2,'#658e9a');for(let i=0;i<3;i++)r(x+3,y+7+i*2,14-i%2*3,1,'#a2b5a5');ln(x+12,y+12,x+21,y+3,'#c06031',2);ln(x+12,y+11,x+20,y+3,'#e8a537')
}
function mug(x,y,c){
 oval(x+1,y+4,8,3,'#c2753c');box(x+4,y-4,6,7,white,dark);r(x+6,y-2,2,3,'#ed9957');box(x-5,y-6,11,11,c,dark);r(x-4,y-5,2,8,white);oval(x,y-6,5,2,white);r(x-3,y-6,7,2,'#624334')
}
function house(x,y,w,h,c,roof){
 r(x+1,y-2,w+3,4,'#50917c');box(x,y-h,w,h+1,c,'#2d5055');r(x+2,y-h+1,2,h-1,'#ffedb3');r(x+w-4,y-h+1,3,h-1,'#987760');
 for(let j=4;j<h-2;j+=5)for(let k=3;k<w-3;k+=4)r(x+k,y-h+j,2,3,'#397389');
 r(x+Math.floor(w/2)-1,y-4,3,5,'#3f5058');
 box(x-1,y-h-3,w+2,5,roof,'#334153');r(x+1,y-h-2,w-4,1,'#ffe3a5')
}
function model(t){
 poly([[105,183],[197,150],[298,183],[209,222],[105,193]],'#a95f35');
 poly([[105,179],[197,150],[294,179],[294,186],[204,221],[105,186]],ink);
 poly([[108,177],[199,152],[291,177],[291,185],[204,218],[108,185]],'#47879d');
 poly([[105,178],[198,143],[294,178],[204,214]],'#fff3c7');
 poly([[110,178],[199,146],[289,178],[204,211]],'#59b6bf');
 poly([[122,176],[200,149],[276,178],[204,206]],'#99bf73');
 poly([[144,185],[201,161],[243,176],[240,186],[207,200]],'#50976c');
 ln(134,176,209,202,'#ffeda5',3);ln(209,202,264,178,'#ffeda5',3);
 poly([[142,176],[182,166],[224,180],[251,171],[261,175],[225,191],[183,175],[151,183]],'#95e0df');
 for(let p of [[155,172,5],[163,171,6],[240,171,6],[252,177,4],[225,191,5],[203,194,4],[165,183,4],[235,186,4]])tree(...p);
 house(173,173,13,17,'#dbebcf','#4e7797');house(213,171,16,23,'#ffd578','#cd5140');house(207,178,13,12,'#d7eef2','#4b8099');house(180,181,15,10,'#fff0b1','#ea6351');
 house(191,171,16,30,'#acddea','#317693');r(198,131,2,9,ink);r(200,131,7,4,'#eb5842');
 house(192,191,13,10,'#fff4cc','#db5742');house(221,183,11,8,'#ffcc70','#b34f39');
 r(147,155,2,22,white);r(149,155,1,22,'#47676d');r(144,176,9,2,'#41655b');
 for(let a=0;a<3;a++){let q=t/1500+a*2*Math.PI/3;ln(148,154,148+Math.cos(q)*13,154+Math.sin(q)*13,white,2)}
 rect(146,152,5,5,'#4797ae',1);r(147,153,3,3,white);
}
let bg,fg;
function layer(fn){let c=document.createElement('canvas');c.width=W;c.height=H;g=c.getContext('2d');fn();return c}
function draw(canvas,t,selected){
 if(!bg&&pos!==oldPos){
  bg=layer(()=>{backdrop();desk();for(const [x,y] of Object.values(pos))if(y>=125)chair(x,y)});
  fg=layer(()=>{hands();papers(89,196);papers(291,200);mug(133,203,'#be412a');mug(267,204,'#477fa1');mug(170,122,white);mug(227,122,'#57926b')})
 }
 if(!bg){bg=layer(()=>{backdrop();desk()});fg=layer(()=>{hands();papers(45,179);papers(85,150);papers(296,149);papers(322,186);mug(79,184,'#e64836');mug(325,164,'#4e9a98');mug(274,153,'#e6efca');mug(126,148,'#cdf0db');
  box(93,187,29,20,'#56838b',ink,2);r(97,190,20,5,'#d8e6ba');for(let i=0;i<4;i++)for(let k=0;k<2;k++)r(97+6*i,197+4*k,4,3,i==3?'#ffc759':'#f3ebce');
  for(let i=0;i<3;i++){box(282+i,195-i*5,29,6,['#b85c36','#287a76','#c0393a'][i],dark);r(286+i,196-i*5,24,3,'#ffefc9')}
  box(246,133,18,8,'#6e4137',dark);r(248,135,14,3,'#efa343');ln(247,127,260,135,dark,3);box(241,121,10,11,'#bc743d',dark);r(243,123,6,2,'#ffc458')
 })}
 g=canvas.getContext('2d');g.drawImage(bg,0,0);
 let n=0;
 for(let [id,[x,y]] of Object.entries(pos)){
  let phase=t+n++*910;
  let bob=Math.sin(phase/440)>(selected===id?0:.72)?-1:0;
  g.save();g.beginPath();g.rect(x-24,y-31,48,57);g.clip();
  face(id,x,y+bob,phase%4600<160);g.restore();
 }
 g.drawImage(fg,0,0);
 if(pos!==oldPos){g.save();g.translate(63,59);g.scale(.69,.69);model(t);g.restore()}else model(t);
 if(pos[selected]){let [x,y]=pos[selected];y-=selected==='mayor'?29:34;
  if(selected==='mayor'){shine(x-27,63+Math.round(Math.sin(t/450)),white);shine(x+26,66,'#fff28a')}
  else {y+=Math.round(Math.sin(t/380)*1.5);poly([[x-7,y-4],[x+7,y-4],[x,y+4]],ink);poly([[x-4,y-3],[x+4,y-3],[x,y+1]],'#ffdd4f')}
 }
 for(let i=0;i<5;i++){let k=(Math.floor(t/730)+i)%9;if(k===0)shine(72+i*65,34+i*9,'#ffffdf')}
}
function portrait(canvas,id){
 canvas.width=52;canvas.height=54;g=canvas.getContext('2d');face(id,26,27)
}
return {arrange,draw,portrait}
})();
