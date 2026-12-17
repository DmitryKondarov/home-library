const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage();
 page.setDefaultTimeout(3500);
 const base='https://example.invalid/home-library/';
 const requests=[];
 await page.route('**/*',async r=>{
  const url=r.request().url();
  requests.push(url);
  const local=url.startsWith(base)?url.slice(base.length):null;
  if(['','script.js','style.css'].includes(local)) await r.fulfill({path:path.resolve(local||'index.html')});
  else await r.abort();
 });
 await page.goto(base);
 await page.click('#add');
 for (const [k,v] of Object.entries({title:'Детство',author:'Лев Толстой',genre:'Повесть',year:'1852'})) await page.fill('[name='+k+']',v);
 await page.click('form button:not(.cancel)');await page.reload();
 assert.equal(await page.textContent('article h2'),'Детство');
 assert.equal(await page.locator('article').evaluate(el=>getComputedStyle(el).display),'flex');
 assert(requests.every(x=>x.startsWith(base)));console.log(requests);
 }finally{await browser.close()}
})()
