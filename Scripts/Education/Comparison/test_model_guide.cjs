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
 await page.evaluate(()=>{for(const btn of document.querySelectorAll('button')){
 btn.click();document.querySelector('details').open=true;
 if(document.documentElement.scrollWidth>innerWidth||!document.querySelector('#detail').innerText.includes(btn.textContent.split(' · ')[0])) throw Error(btn.innerText);
 }});
 }
 await page.fill('#query','SixA');assert.equal(await count(),1);
 if(process.argv[2])await page.screenshot({path:process.argv[2]});
 await page.fill('#query','ZZZZZZZ');assert.equal(await count(),0);
 assert.deepEqual(errors,[]);console.log('120 x 2, filters OK')
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
