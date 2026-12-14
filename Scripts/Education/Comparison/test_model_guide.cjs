const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({channel:'msedge',headless:true});
try{
 const page=await browser.newPage({viewport:{width:1250,height:840}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(require('url').pathToFileURL('Docs/Audit/Neuron-Models-Comparison/Model-History/Guide-RU.html').href);
 const count=()=>page.locator('#items button').count();
 assert.equal(await count(),120);
 for (const [k,v] of [['both',71],['curve',38],['fail',11],['',120]]){
 await page.selectOption('#mode',k);assert.equal(await count(),v)}
 for (const [k,v] of [['N01',11],['N02',65],['N03',6],['2015',2],['2022',36],['',120]]){
 await page.selectOption('#paper',k);assert.equal(await count(),v)}
 for(const size of [{width:380,height:780},{width:1250,height:840}]){
 await page.setViewportSize(size);
 const totals=await page.evaluate(()=>{
  let panels=0,profiles=0,measured=0,direct=0;
  for(const btn of document.querySelectorAll('#items button')){
   btn.click();document.querySelector('details').open=true;
   const box=document.querySelector('#detail');
   if(document.documentElement.scrollWidth>innerWidth||!box.innerText.includes(btn.textContent.split(' · ')[0])) throw Error(btn.innerText);
   if(box.innerText.includes('Средняя частота разрядов, Гц')){
    measured++;
    if(!box.innerText.includes('Межимпульсные интервалы'))throw Error(btn.innerText);
    if(!box.innerText.includes('от минимальной частоты'))throw Error(btn.innerText);
   }else if(!box.innerText.includes('Частота разрядов'))throw Error(btn.innerText);
   if(btn.innerText.includes('Y2021T200K2')){
    const panel=box.querySelector('.feedback');
    if(!panel||!panel.innerText.includes('K = 2')||box.innerText.includes('128 кГц'))throw Error(btn.innerText);
   }
   if(box.querySelector('.direct')){
    direct++;
    const panel=box.querySelector('.direct');
    const rate=btn.innerText.includes('Long')?'4096000':'512000';
    if(panel.querySelectorAll('a').length!==2||!panel.querySelector('a').href.includes('-'+rate+'/Protocol.json'))throw Error(panel.innerText);
   }
   if(!box.querySelector('.study'))continue;
   panels++;
   if(!box.querySelector('details').innerText.includes('ZeroInitialChannels')||
      !box.querySelector('details').innerText.includes('Article2022/'))throw Error(btn.innerText);
   for(const option of box.querySelectorAll('.choices button')){
    option.click();profiles++;
    const rows=box.querySelectorAll('tbody tr');
    if(option.getAttribute('aria-pressed')!=='true'||document.documentElement.scrollWidth>innerWidth||
      rows.length!==(btn.innerText.includes('IaF')?3:4))throw Error(btn.innerText);
    const width=box.querySelector('.widths');
    if(!width||!!width.querySelector('a')!==(Number(rows[0].children[1].innerText)>0&&!btn.innerText.includes('IaF')))throw Error(btn.innerText);
    if(btn.innerText.includes('CSNM')){
     const count={C2:1,C2Swap:4,C3Swap:3,C3:11}[option.dataset.profile];
     for(const row of rows)if(Number(row.children[1].innerText)!==count)throw Error(row.innerText);
    }
   }
  }
  return [panels,profiles,measured,direct];
 });
 assert.deepEqual(totals,[36,74,78,4]);
 }
 if(process.argv[3]){
  await page.fill('#query','Fig5 CSNM');
  await page.locator('[data-profile=C3]').click();
  await page.locator('.study').screenshot({path:process.argv[3]});
 }
 await page.fill('#query','SixA');assert.equal(await count(),1);
 if(process.argv[2])await page.screenshot({path:process.argv[2]});
 await page.fill('#query','ZZZZZZZ');assert.equal(await count(),0);
 assert.deepEqual(errors,[]);console.log('120 x 2, filters OK')
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
