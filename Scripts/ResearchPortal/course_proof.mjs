// Read-only Node 22+ test. No browser, simulation or real command is launched.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {inflateSync} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import {createCourseProofs} from '../../App/ResearchPortal/web/course-proof.js';
import {accept,validProof,readState,empty} from '../../App/ResearchPortal/web/course-model.js';

const [pairs]=process.argv.slice(2);
if(!pairs) throw Error('usage: node Scripts/ResearchPortal/course_proof.mjs <pilot/pairs>');
const src=fileURLToPath(new URL('../../',import.meta.url));
const url=path=>pathToFileURL(resolve(path)).href;
const web=src+'/App/ResearchPortal/web/';
const read=f=>JSON.parse(readFileSync(f,'utf8'));
// Use production validators. Redirect relative ES module imports from the test data URL.
const js=readFileSync(web+'dispatch.js','utf8').replace(/from '\.\/([a-z-]+\.js)'/g,
    (_,name)=>'from '+JSON.stringify(url(web+name)));
globalThis.document=Object.assign(new EventTarget(),{querySelectorAll:()=>[],getElementById:()=>null});
globalThis.window=new EventTarget();
const validators=await import('data:text/javascript;base64,'+
  Buffer.from(js+'\nexport {validRun,validResult,currentResult};').toString('base64'));
delete globalThis.document;
delete globalThis.window;
const cases=read(pairs+'/fig5-pairs.json').cases;
const data=inflateSync(readFileSync(src+'/Bin/Configs/NeuronLab/References/Fig5.dat').subarray(4));
const reference=Array.from({length:3200},(_,i)=>Array.from({length:9},(_,j)=>data.readDoubleLE(8*(9*i+j))));
const queue='1'.repeat(64), published='neuron:variant:Fig5', uid=()=>crypto.randomUUID();
const samples={};
for(const name of ['D','E']) for(const role of ['primary','replay']) {
  const {id}=cases[name][role];
  samples[name+role]=read(pairs+'/http/'+id+'.json');
}
const source={id:'2',pid:'23',command:uid(),channel:uid(),project:uid(),revision:uid(),amplitude:1,dirty:false};
const fixed=(native=false)=>({ok:true,id:native?'12':'11',
  experiment:native?'project:variant:Fig5':published,...(native?{initiatedBy:'window',source}:{}),
  receiptSha256:(native?'b':'a').repeat(64),matchesArchive:true,data:samples.Eprimary.data});
const summary=reply=>{
  const {ok,matchesArchive,data,changes,windowResume,...r}=reply;
  return {...r,created:'2026-01-01T00:00:00Z',state:'completed',ticks:3200,targetTicks:3200,
    diagnostic:'',...(changes ? {scheduled:changes.length,confirmed:changes.length,applied:changes.length}:{})};
};
const event=(action,fields)=>({action,command:uid(),queue,...fields});
const ok=id=>({id,ok:true});
const submit=(interactive=false)=>event('submit',{experiment:published,paused:true,...(interactive?{mode:'interactive'}:{})});

function session() {
  const proof=createCourseProofs(validators);
  const runs=new Map();
  const refresh=()=>proof.observe(queue,[...runs.values()]);
  function update(row) {
    assert(validators.validRun(row),'bad test fixture');
    runs.set(row.id,row);
    refresh();
  }
  function paused(reply,count=0,confirmed=count) {
    const {receiptSha256,...r}=summary(reply);
    update({...r,state:'paused',ticks:0,...(r.mode?{scheduled:count,confirmed,applied:0}:{})});
  }
  function opened(reply,archive=reference) {
    const row=summary(reply);
    update(row);
    return proof.result(queue,row,reply,archive);
  }
  function give(c,id) {
    const delivery=proof.issued(c);
    assert.equal(typeof delivery,'function');
    delivery(ok(id));
    delivery(ok(id));
    assert.equal(proof.issued(c,true),null);
    assert.equal(proof.issued(c),null);
  }
  refresh();
  return {proof,runs,paused,opened,give,update};
}

function control(ctx,flag='') {
  const r=fixed();
  if(flag!=='observer') ctx.give(submit(),r.id);
  if(flag!=='noPause') ctx.paused(r);
  if(flag!=='notOpened') ctx.opened(r);
}
function native(ctx,flag='') {
  const r=structuredClone(fixed(true));
  if(flag==='half' || flag==='drift') {
    // These are legitimate completed jobs, but neither repeats the reference experiment.
    if(flag==='half') {
      r.source.amplitude=.5;
      for(const row of r.data.samples) row[8]*=.5;
    } else r.data.samples[817][2]+=1e-6;
    r.matchesArchive=false;
    assert(validators.validResult(r,summary(r)),flag);
  }
  ctx.paused(r);
  if(flag!=='viewer') ctx.give(event('resume',{id:r.id}),r.id);
  if(flag==='swap') r.source={...source,project:uid()};
  if(flag==='cancelled') {
    const {receiptSha256,...row}=summary(r);
    ctx.update({...row,state:'cancelled',ticks:2100});
  }
  if(flag!=='notOpened') ctx.opened(r);
}
function primary(ctx,name,flag='') {
  const r=structuredClone(samples[name+'primary']), id=r.id;
  const tick=name==='D'?2400:2401;
  if(flag!=='viewer') ctx.give(submit(true),id);
  if(flag!=='noPause') ctx.paused(r);
  if(flag!=='noStimulus') ctx.give(event('stimulate',{id,tick:flag==='late'?tick+1:tick,amplitude:.5}),id);
  ctx.paused(r,1,flag==='unconfirmed'?0:1);
  if(flag!=='noResume') ctx.give(event('resume',{id}),id);
  if(flag==='otherActor') r.changes[0].actor='window';
  if(flag==='cancelled') {
    const {receiptSha256,...row}=summary(r);
    ctx.update({...row,state:'cancelled',ticks:2500});
  }
  if(flag==='newQueue') ctx.proof.observe('2'.repeat(64),[]);
  if(flag==='wrongReceipt') {
    const row=summary(r);
    ctx.update(row); r.receiptSha256='7'.repeat(64);
    ctx.proof.result(queue,row,r,reference);
  } else ctx.opened(r, flag==='noArchive'?null:reference);
}
function replay(ctx,name,flag='') {
  const r=structuredClone(samples[name+'replay']);
  if(flag!=='viewer') ctx.give(event('replay',{replayOf:r.replayOf,paused:false,
    originalReceiptSha256:flag==='wrongLink'?'3'.repeat(64):r.originalReceiptSha256}),r.id);
  if(flag==='different') { r.comparison='different'; r.firstDifference='test'; }
  if(flag==='swapped') r.originalReceiptSha256='3'.repeat(64);
  if(flag==='manual') r.changes[0].actor='browser';
  if(flag==='foreign') r.initiatedBy='window';
  if(flag==='omitted') r.changes=[];
  if(flag==='smallDrift') r.data.samples[2500][2]+=1e-14;
  if(flag==='truncated') r.data.samples.pop();
  if(flag==='newOrigin') {
    const parent=ctx.runs.get(r.replayOf);
    ctx.update({...parent,receiptSha256:'2'.repeat(64)});
  }
  if(flag!=='notOpened') ctx.opened(r);
}
function experiment(ctx,area,flag) {
  if(area!=='noControl') control(ctx);
  for(const name of ['D','E']) {
    primary(ctx,name,name==='D' && area==='primary'?flag:'');
    if(name!=='E' || area!=='oneReplay') replay(ctx,name,name==='E' && area==='replay'?flag:'');
  }
}
let rejected=0;
async function absent(ctx,note) {
  assert.deepEqual(await ctx.proof.gather(),[],note);
  rejected++;
}
// The single native resume is independent of the second, browser-side action.
for(const flag of ['correct','unseen','bad','zero','notPaused','noSubmit','late','ordinary']) {
  const ctx=session(), r=fixed();
  if(flag!=='noSubmit') ctx.give({...submit(),paused:flag!=='notPaused'},r.id);
  if(flag!=='unseen') ctx.paused(r);
  if(flag==='late') ctx.opened(r);
  if(flag!=='ordinary') r.windowResume=flag==='bad' ? uid() : (flag==='zero'?'0':'5').repeat(64);
  ctx.opened(r);
  if(flag!=='correct') await absent(ctx,'window action '+flag);
  else {
    const [windowMark]=await ctx.proof.gather();
    assert(validProof(windowMark));
    assert.deepEqual([windowMark.topic,windowMark.skill,windowMark.interface,windowMark.action],
                     ['08','desktop','window','resume']);
    native(ctx);
    const marks=await ctx.proof.gather();
    assert.deepEqual(marks.map(p=>p.skill),['desktop','browser']);
    assert.deepEqual(marks[0],windowMark);
    assert.notEqual(marks[0].runKey,marks[1].runKey);
  }
}
const state=empty();
for(const topic of ['08','09']) {
  const ctx=session();
  if(topic==='08') {control(ctx);native(ctx);} else experiment(ctx);
  const selected=await ctx.proof.gather();
  assert.equal(selected.length,1,topic);
  const [proof]=selected;
  assert.equal(proof.topic,topic);
  assert(validProof(proof));
  assert(accept(state,proof));
  assert(!accept(state,(await ctx.proof.gather())[0]));
  assert(!JSON.stringify(proof).includes(source.project));
  assert(!JSON.stringify(proof).includes(source.command));
  assert(!JSON.stringify(proof).includes(queue));
  ctx.proof.reset();
  assert.deepEqual(await ctx.proof.gather(),[]);
}
assert.deepEqual(readState(JSON.stringify(state)),state);
for(const flag of ['observer','noPause','notOpened']) {
  const ctx=session(); control(ctx,flag); native(ctx); await absent(ctx,'submit '+flag);
}
for(const flag of ['viewer','cancelled','notOpened','swap','half','drift']) {
  const ctx=session(); control(ctx); native(ctx,flag); await absent(ctx,'native '+flag);
}
for(const flag of ['viewer','noPause','noStimulus','noResume','unconfirmed','otherActor','cancelled',
                   'wrongReceipt','late','newQueue','noArchive']) {
  const ctx=session(); experiment(ctx,'primary',flag); await absent(ctx,'primary '+flag);
}
for(const flag of ['viewer','wrongLink','swapped','foreign','different','manual','omitted','smallDrift',
                   'truncated','newOrigin','notOpened']) {
  const ctx=session(); experiment(ctx,'replay',flag); await absent(ctx,'replay '+flag);
}
for(const flag of ['oneReplay','noControl']) {
  const ctx=session(); experiment(ctx,flag); await absent(ctx,flag);
}
{
  const ctx=session(), c=submit();
  assert.equal(ctx.proof.issued(c,true),null);
  const lost=ctx.proof.issued(c);
  ctx.paused(fixed()); // The first GET can reveal the job before the idempotent retry.
  assert.equal(ctx.proof.issued({...c,paused:false},true),null);
  const retry=ctx.proof.issued(c,true);
  retry(ok('11'));
  lost(ok('12'));  // late prior delivery cannot overwrite the accepted identity
  ctx.paused(fixed()); ctx.opened(fixed()); native(ctx);
  assert.equal((await ctx.proof.gather())[0].topic,'08');
}
{
  const ctx=session(); control(ctx);
  for(const reply of Object.values(samples)) ctx.opened(reply);
  await absent(ctx,'view two valid primary runs and both replays');
}
{
  const ctx=session(); control(ctx); native(ctx);
  const old=ctx.proof.gather();
  ctx.proof.reset();
  ctx.proof.observe(queue,[]);
  assert.deepEqual(await old,[]);
  rejected++;
}
{
  const ctx=session(); ctx.paused(fixed());
  ctx.give(submit(),'11'); ctx.paused(fixed()); ctx.opened(fixed()); native(ctx);
  await absent(ctx,'the submit receipt cannot claim a run from before the click');
}
{
  const bus=new EventTarget();
  globalThis.addEventListener=bus.addEventListener.bind(bus);
  const ctx=session(); control(ctx); native(ctx);
  bus.dispatchEvent(new Event('nm-course-clear'));
  delete globalThis.addEventListener;
  await absent(ctx,'cleared progress must not return from tab memory');
}
console.log(JSON.stringify({tests:'course-proof',positive:['08:browser','08:desktop','09:browser','retry'],
  rejected, deduplicated:true, actualDispatchValidators:true}));
