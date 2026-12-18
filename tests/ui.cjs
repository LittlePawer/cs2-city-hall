// Offline browser test. No navigation outside the checked-in demo.
const {chromium} = require('playwright');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const assert = require('node:assert/strict');

(async () => {
 const browser = await chromium.launch({headless:true,executablePath:process.env.BROWSER_PATH || undefined});
 try {
  const page = await browser.newPage({reducedMotion:'reduce'});
  const errors=[],requests=[];
  const url = pathToFileURL(path.resolve(__dirname,'../demo.html')).href;
  page.setDefaultTimeout(4500);
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*', route=>{
    if (route.request().url()===url) return route.continue();
    requests.push(route.request().url());
    return route.abort();
  });
  for(const width of [1320,1015,360]){
   await page.setViewportSize({width,height:1000});
   await page.goto(url);
   await page.waitForSelector('#proposals .slot');
   assert.equal(await page.locator('#proposals .slot').count(),10);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
   if(process.env.SNAPSHOT && width===1320){
     await page.screenshot({path:process.env.SNAPSHOT,clip:{x:0,y:0,width,height:849}});
   }
   for (const id of ['models','govern','goals']){
     await page.click('#'+id);
     await page.waitForSelector('#sheet[open]');
     await page.keyboard.press('Escape');
   }
   await page.click('#older');
   assert.ok(await page.isHidden('#roadmap'));
   await page.click('#newer');
   await page.click('#expandChat');
   await page.keyboard.press('Escape');
   for(const section of ['ledger','skills','hall']){
     await page.click('[data-page="'+section+'"]');
     await page.waitForSelector('#'+section+':visible');
   }
   await page.click('#play');
   await page.evaluate(()=>{
     demo=false;
     Object.assign(data,{model:'deepseek',cloudModel:'deepseek-flash',cloudUsed:12,cloudLimit:100,mayorEffort:'max',advisorEffort:'low'});
     refreshModel();
   });
   assert.equal(await page.textContent('#models'),'DeepSeek 云端');
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
   await page.click('#models');
   assert.match(await page.textContent('#detail'),/deepseek-flash.*12 \/ 100/);
   assert.match(await page.textContent('#detail'),/市长思考「最高」.*十局思考「低」/);
   await page.keyboard.press('Escape');
   console.log('OK',width);
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(requests,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
