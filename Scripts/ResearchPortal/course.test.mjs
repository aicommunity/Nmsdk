// Run with Node 22+ (built-in test runner, no third-party modules).
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {accept, actions, addAttempt, assess, destination, draftValues, empty, evaluate, latest, localRecord,
        passed, readState, revision, route, storageKey, validProof, validate} from '../../App/ResearchPortal/web/course-model.js';

const read=file=>JSON.parse(readFileSync(new URL(file,import.meta.url)));
const course=read('../../App/ResearchPortal/web/course.json');
const tasks=course.topics.flatMap(t=>t.tasks);
const fixtures=read('CourseAnswers.json');
const proof={topic:'08',skill:'browser',action:'submit',interface:'browser',runKey:'1'.repeat(64),
  proofKey:'2'.repeat(64),completedAt:1760000000000};

test('independent access and exact topic/task routing',()=>{
  validate(course);
  for(const t of course.topics) {
    assert.equal(route('course/'+t.id).topic,t.id);
    for(const a of t.tasks) assert.equal(route('course/'+t.id+'/'+a.id).task,a.id);
    for(const l of t.links) assert.ok(destination(l).startsWith('#'));
  }
  for(const hash of ['course/10','course/09/08a','course/99','course/1','course/02/02a/'])
    assert.equal(route(hash).missing,true);
  assert.throws(()=>destination({guide:'../index.html#test',label:'bad'}));
  assert.throws(()=>destination({section:'https://example.invalid',label:'bad'}));
});

test('series lists use dots, individual answers also support decimal commas',()=>{
  const topic=course.topics.find(t=>t.id==='07');
  const series=text=>text.trim().split(/[,;\s]+/).map(Number);
  const x=topic.steps[0].match(/\b0\.015 0\.060 0\.090\b/)[0];
  assert.deepEqual(series(x).map(n=>n*1000),[15,60,90]);
  assert.deepEqual(series('0,015 0,060 0,090'),[0,15,0,60,0,90]);
  assert.ok(topic.steps[0].includes('запятая разделяет значения'));
  assert.ok(topic.steps[1].includes('«max»'));
  const actions=topic.steps.join(' ');
  const repeat=actions.indexOf('«Повтор точки»');
  assert.ok(repeat>actions.indexOf('«Продолжить»') && repeat>=0);
  assert.ok(actions.indexOf('«Показать подтверждения»')>repeat);
  assert.ok(actions.indexOf('«Добавить в личный журнал»')>actions.indexOf('«Показать подтверждения»'));
  assert.ok(topic.tasks[1].hint.includes('0.25 0.5 1'));
  const answer=tasks.find(t=>t.id==='04a').fields[0];
  for(const s of ['2.181','2,181']) assert.equal(evaluate(answer,s),'correct');
});

test('entire answer key including transfer, decimal boundaries and realistic wrong answers',()=>{
  assert.equal(fixtures.length,18);
  let count=0;
  for(const c of fixtures) {
    const task=tasks.find(t=>t.id===c.task),f=task.fields.find(f=>f.id===c.field);
    count+=task.fields.length;
    assert.equal(f.unit,c.unit);
    assert.ok(assess(task,c.accepted).every(s=>s==='correct'));
    assert.equal(evaluate(f,c.wrong),'wrong');
    assert.equal(evaluate(f,c.boundary.accepted),'correct');
    assert.notEqual(evaluate(f,c.boundary.rejected),'correct');
    const changed={...c.accepted,[c.field]:c.wrong};
    const history=addAttempt([],task,changed);
    assert.equal(passed(history,task),false);
    assert.equal(passed(addAttempt(history,task,c.accepted),task),true);
  }
  assert.equal(count,53);
});

test('no empty, boolean, exponent, mixed-unit or truncated answers',()=>{
  const f=tasks[0].fields[1];
  for(const input of ['',' ','\t',0,false,null,'0x0','0abc','0 ms','0e0','+','0.0,0','NaN','0'.repeat(33)])
    assert.equal(evaluate(f,input),'invalid');
  assert.equal(evaluate(f,'0,5'),'integer');
  assert.equal(evaluate(f,'-.0'),'correct');
  const g=tasks.find(t=>t.id==='04a').fields[0];
  for(const v of ['2.1805','2,1815','2.180594']) assert.equal(evaluate(g,v),'correct');
  for(const v of ['2.18049999999999999','2.1815000000000001']) assert.equal(evaluate(g,v),'wrong');
  assert.equal(draftValues(tasks[0],{last:'192.0.2.1',started:'name'}).last,'');
});

test('editorial changes preserve prior progress, a changed exercise requires rechecking',()=>{
  const task=tasks[0],f=fixtures[0], ok=addAttempt([],task,f.accepted);
  assert.ok(passed(ok,{...task,prompt:task.prompt+' !'}));
  assert.equal(passed(ok,{...task,fields:task.fields.map(x=>({...x,answer:x.answer+1}))}),false);
  let old=ok.map(e=>({...e,revision:revision(task)+1}));
  assert.equal(passed(old,task),false);
  assert.equal(latest(old,task),undefined);
  let history=ok;
  for(let n=0;n<50;++n) history=addAttempt(history,task,{...f.accepted,[f.field]:f.wrong});
  assert.equal(history.length,40);
  assert.equal(latest(history,task).ok,false);
  assert.ok(passed(history,task));
});

test('view, archive and exercise never provide practical evidence',()=>{
  const state=empty(),task=tasks[0];
  state.attempts[task.id]=addAttempt([],task,fixtures[0].accepted);
  const updated=readState(JSON.stringify(state));
  assert.deepEqual(updated.evidence,[]);
  for(const action of ['view','archive','answer','click','']) assert.throws(()=>accept(updated,{...proof,action}));
  for(const change of [{topic:'05'},{skill:'desktop'},{interface:'window'},{runKey:'abc'},
    {proofKey:'0'.repeat(64)},{completedAt:0},{owner:'unknown'},{machine:'machineName'},{path:'local'}])
    assert.equal(validProof({...proof,...change}),false);
  assert.deepEqual(updated.evidence,[]);
});

test('one run, two independent actions, idempotent redelivery, conflicting proof rejected',()=>{
  const state=empty();
  assert.equal(accept(state,proof),true);
  assert.equal(accept(state,proof),false);
  assert.equal(accept(state,{...proof,proofKey:'3'.repeat(64)}),false);
  assert.throws(()=>accept(state,{...proof,runKey:'a'.repeat(64)}));
  const other={...proof,skill:'desktop',interface:'window',action:'resume',proofKey:'4'.repeat(64)};
  assert.equal(accept(state,other),true);
  assert.equal(new Set(state.evidence.map(e=>e.runKey)).size,1);
  assert.deepEqual(readState(JSON.stringify(state)),state);
  for(const t of course.topics) for(const e of t.evidence) {
    const a=actions[t.id+':'+e.skill];
    if(a) assert.ok(validProof({...proof,topic:t.id,skill:e.skill,action:a[0],interface:a[1]}));
  }
});

test('private state survives reload and is independent of unrelated keys',()=>{
  const saved=new Map([['archive','unchanged']]);
  const storage=()=>({getItem:k=>saved.get(k)??null,setItem:(k,v)=>saved.set(k,v),removeItem:k=>saved.delete(k)});
  const first=localRecord(storage,()=>{}),second=localRecord(storage,()=>{});
  first.change(state=>state.drafts['01a']={revision:1,inputs:{last:'319'}});
  second.change(state=>accept(state,proof));
  assert.equal(first.load().evidence.length,1);
  assert.equal(first.load().drafts['01a'].inputs.last,'319');
  assert.ok(saved.has(storageKey));
  first.clear();
  assert.equal(saved.size,1);
  assert.equal(saved.get('archive'),'unchanged');
});

test('no overwriting corrupted data or disabled storage',()=>{
  let warnings=[],writes=0;
  const store=localRecord(()=>({getItem:()=>'{',setItem:()=>writes++}),v=>warnings.push(v));
  store.change(s=>accept(s,proof));
  assert.equal(writes,0);
  assert.equal(warnings.length,1);
  assert.equal(store.load().evidence.length,1);
  const quota=localRecord(()=>({getItem:()=>null,setItem:()=>{throw Error();}}),v=>warnings.push(v));
  quota.change(s=>accept(s,proof));
  assert.equal(quota.load().evidence.length,1);
  assert.equal(warnings.length,2);
  assert.throws(()=>readState(JSON.stringify({...empty(),version:2})));
  assert.throws(()=>readState(JSON.stringify({...empty(),evidence:[proof,proof]})));
});
