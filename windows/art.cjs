// Render the project's original pixel scene into local Windows resources.
const { chromium } = require("playwright");
const path = require("path"), fs = require("fs");
const {pathToFileURL}=require("url");
(async () => {
 const b=await chromium.launch({headless:true, executablePath:process.env.BROWSER_PATH||undefined});
 try{
  const p=await b.newPage({reducedMotion:'reduce', viewport:{width:1320,height:950}});
  const uri=pathToFileURL(path.resolve(__dirname,'../demo.html')).href;
  await p.route('**/*',r=>r.request().url()===uri?r.continue():r.abort());
  await p.goto(uri);
  await p.waitForSelector('#scene');
  const [scene, face]=await p.evaluate(()=>{
    const c=document.getElementById('scene');
    art.draw(c,1234,'mayor');
    const icon=document.createElement('canvas'), tmp=document.createElement('canvas');
    icon.width=icon.height=64;
    art.portrait(tmp,'mayor');
    let ctx=icon.getContext('2d');
    ctx.fillStyle='#f9c356';ctx.fillRect(0,0,64,64);
    ctx.imageSmoothingEnabled=false;ctx.drawImage(tmp,6,5);
    return [c.toDataURL().split(',')[1],icon.toDataURL().split(',')[1]];
  });
  fs.writeFileSync(path.join(__dirname,'council.png'), Buffer.from(scene,'base64'));
  const png=Buffer.from(face,'base64'), hdr=Buffer.alloc(22);
  hdr[2]=1;hdr[4]=1;hdr[6]=64;hdr[7]=64;hdr[10]=1;hdr[12]=32;
  hdr.writeUInt32LE(png.length,14);hdr.writeUInt32LE(22,18);
  fs.writeFileSync(path.join(__dirname,'mayor.ico'),Buffer.concat([hdr,png]));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
