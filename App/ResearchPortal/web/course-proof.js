// Optional observer for the local course. No storage, network calls or launch methods.
// Only feed live events from dispatch.js, never sessionStorage or imported reports.
const published='neuron:variant:Fig5', snapshot='project:variant:Fig5';
const uuid=v=>typeof v==='string' && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(v) && /[1-9a-f]/.test(v);
const digest=v=>typeof v==='string' && /^[a-f0-9]{64}$/.test(v) && /[1-9a-f]/.test(v);
const idle=r=>r?.state==='paused' && r.ticks===0;
const native=r=>r?.initiatedBy==='window' && r.experiment===snapshot && !r.mode && !r.replayOf;
const original=r=>r?.experiment===published && !r.initiatedBy && !r.replayOf;
const distinct=items=>new Set(items).size===items.length;
const keys=(obj,names)=>obj && Object.keys(obj).sort().join(' ')===names.split(' ').sort().join(' ');

async function hash(values) {
  const bytes=new TextEncoder().encode(JSON.stringify(values));
  const result=await crypto.subtle.digest('SHA-256',bytes);
  return [...new Uint8Array(result)].map(b=>b.toString(16).padStart(2,'0')).join('');
}

// Compare against the actual supplied reference with the same tolerances as browserResult.
// A value change after the leading edge need not change PGenerator.Output.
function difference(rows,archive) {
  if(!Array.isArray(archive) || archive.length!==3200) return undefined;
  let first=-1;
  for(let i=0;i<3200;i++) {
    const ref=archive[i];
    if(!Array.isArray(ref) || ref.length!==9) return undefined;
    for(let c=0;c<9;c++) {
      if(!Number.isFinite(ref[c])) return undefined;
      const epsilon=(c===3 || c===6 || c===8) ? 0 : 1e-12;
      if(first===-1 && Math.abs(rows[i][c]-ref[c])>epsilon) first=i;
    }
  }
  return first;
}

function variant(reply,tick,actor,first) {
  const d=tick===2400;
  if((!d && tick!==2401) || first!==(d?2400:-1) || reply.changes?.length!==1) return false;
  const [event]=reply.changes;
  // validResult already checks channel, target, tick time, order and both pulse widths.
  if(event.actor!==actor || event.completedTicks!==String(tick) || event.previous!==1 ||
     event.accepted!==.5 || event.commandId!=='1') return false;
  const samples=reply.data.samples;
  if(samples[2399][8]!==0 || ![2400,2401,2407].every(k=>samples[k][8]===(d ? .5 : 1))) return false;
  return [3,6].every(col=>samples.slice(2400).reduce((n,r)=>n+r[col],0)===(d?0:1));
}

export function createCourseProofs({validRun,validResult,currentResult}) {
  let queue='', active=new Map(), pending=null, epoch=0;
  const tracked=new Map(), sent=new Set(), earned=new Map();

  // All event handles expire together on workspace change or explicit clearing.
  function reset() {
    queue=''; active=new Map(); pending=null; ++epoch;
    tracked.clear(); sent.clear(); earned.clear();
  }

  function observe(key,runs) {
    if(!digest(key) || !Array.isArray(runs) || !runs.every(validRun) || !distinct(runs.map(r=>r.id))) {
      reset();
      return;
    }
    if(queue!==key) reset();
    queue=key;
    active=new Map(runs.map(r=>[r.id,r]));
    for(const [id,t] of tracked) {
      const row=active.get(id);
      if(!row || ['cancelled','failed','cancelling'].includes(row.state) ||
         (t.receipt && (t.receipt!==row.receiptSha256 || !currentResult(t.row,active)))) {
        tracked.delete(id);
        continue;
      }
      if(idle(row)) {
        if(t.kind==='control' && original(row) && !row.mode) t.zero=true;
        if(t.kind==='primary' && original(row) && row.mode==='interactive' &&
           row.applied===0 && row.scheduled===0 && row.confirmed===0) t.zero=true;
      }
    }
  }

  function track(id,t) {
    // Limit temporary data even in a long-lived tab.
    if(tracked.size>=16) tracked.delete(tracked.keys().next().value);
    tracked.set(id,t);
  }

  function accept(c,id,before) {
    const r=active.get(id), t=tracked.get(id);
    if(c.action==='submit' || c.action==='replay') {
      if(before.has(id) || t) return;
      if(c.action==='submit' && c.experiment===published && typeof c.paused==='boolean') {
        if(keys(c,'action command queue experiment paused'))
          track(id,{kind:'control',submit:c.command,paused:c.paused});
        if(keys(c,'action command queue experiment paused mode') && c.mode==='interactive' && c.paused)
          track(id,{kind:'primary',submit:c.command});
      }
      if(c.action==='replay' && keys(c,'action command queue replayOf originalReceiptSha256 paused') &&
         typeof c.paused==='boolean') {
        const parent=tracked.get(c.replayOf);
        if(parent?.kind==='primary' && parent.receipt && parent.receipt===c.originalReceiptSha256)
          track(id,{kind:'replay',submit:c.command,parent:c.replayOf,receiptOf:parent.receipt,paused:c.paused});
      }
      return;
    }
    if(c.id!==id || !idle(r)) return;
    if(c.action==='stimulate' && keys(c,'action command queue id tick amplitude') &&
       t?.kind==='primary' && t.zero && !t.stimulus && original(r) && r.mode==='interactive' &&
       r.scheduled===0 && r.confirmed===0 && c.amplitude===.5 && [2400,2401].includes(c.tick)) {
      t.stimulus=c.command;
      t.tick=c.tick;
    }
    if(c.action!=='resume' || !keys(c,'action command queue id')) return;
    if(native(r) && !t) track(id,{kind:'native',resume:c.command,source:{...r.source}});
    else if(t?.kind==='primary' && t.stimulus && original(r) && r.mode==='interactive' &&
            r.scheduled===1 && r.confirmed===1 && r.applied===0) t.resume=c.command;
    else if(t?.kind==='replay' && r.replayOf===t.parent && r.originalReceiptSha256===t.receiptOf)
      t.resume=c.command;
  }

  // Capture before the request. A restored request without a live local click is ineligible.
  // A retry can only acknowledge exactly the original command, once.
  function issued(command,retry=false) {
    if(!queue || command?.queue!==queue || !uuid(command.command)) return null;
    const raw=JSON.stringify(command);
    if(retry) {
      if(pending?.raw!==raw) return null;
    } else {
      if(sent.has(command.command) || sent.size>=512) return null;
      sent.add(command.command);
      pending={raw,before:new Set(active.keys())};
    }
    const token=pending;
    return reply=>{
      if(!token || pending!==token || !keys(reply,'ok id') || reply.ok!==true ||
         typeof reply.id!=='string' || !/^[1-9]\d{0,19}$/.test(reply.id) ||
         (reply.id.length===20 && reply.id>'18446744073709551615')) return;
      pending=null;
      accept(JSON.parse(raw),reply.id,token.before);
    };
  }

  function result(key,run,reply,reference) {
    if(!queue || key!==queue || !run || reply?.ok!==true) return false;
    const t=tracked.get(run.id);
    if(!t || !validRun(run) || run.state!=='completed' || !currentResult(run,active) ||
       !validResult(reply,run) || !digest(run.receiptSha256)) return false;
    const first=difference(reply.data.samples,reference);
    if(first===undefined || reply.matchesArchive!==(first===-1)) return false;
    if(t.kind==='native') {
      if(!native(run) || run.source.amplitude!==1 || first!==-1 ||
         !Object.keys(t.source).every(k=>t.source[k]===run.source[k])) return false;
    } else if(t.kind==='control') {
      if(!original(run) || run.mode || first!==-1 || (t.paused && !t.zero)) return false;
      if(Object.hasOwn(reply,'windowResume')) {
        if(!t.paused || !t.zero || !digest(reply.windowResume)) return false;
        if(!t.receipt) t.windowResume=reply.windowResume;
      }
    } else if(t.kind==='primary') {
      if(!original(run) || !t.resume || !variant(reply,t.tick,'browser',first)) return false;
      t.samples=JSON.stringify(reply.data.samples);
    } else if(t.kind==='replay') {
      const primary=tracked.get(t.parent);
      if(!primary?.samples || !primary.receipt || primary.receipt!==t.receiptOf ||
         (t.paused && !t.resume) || run.initiatedBy || run.experiment!==published ||
         run.replayOf!==t.parent || run.originalReceiptSha256!==primary.receipt ||
         run.comparison!=='match' || !variant(reply,primary.tick,'replay',first) ||
         JSON.stringify(reply.data.samples)!==primary.samples) return false;
    } else return false;
    if(!t.receipt) Object.assign(t,{receipt:run.receiptSha256,row:run,at:Date.now()});
    return true;
  }

  // Keep the first completed set per topic in this tab. The key denotes the complete
  // set in role order, not a count of individual calculations or an interface owner.
  function evidence(topic,action,group,desktop=false) {
    const skill=desktop?'desktop':'browser', keyForSkill=topic+':'+skill;
    if(earned.has(keyForSkill) || group.some(x=>!x?.receipt) ||
       !distinct(group.map(x=>x.row.id)) || !distinct(group.map(x=>x.receipt))) return;
    const ids=group.map(x=>[x.row.id,x.receipt]);
    const commands=group.map(x=>[x.submit||'',x.stimulus||'',desktop?x.windowResume:x.resume||'']);
    const completedAt=Math.max(...group.map(x=>x.at));
    const key=queue;
    earned.set(keyForSkill,(async()=>{
      const runKey=await hash(['course-evidence/1',key,ids]);
      const proofKey=await hash(['course-practice/1',topic,action,runKey,commands]);
      return Object.freeze({topic,skill,action,interface:desktop?'window':'browser',runKey,proofKey,completedAt});
    })());
  }

  async function gather() {
    const ticket=epoch;
    const done=[...tracked.values()].filter(x=>x.receipt);
    const fixed=done.filter(x=>x.kind==='control');
    evidence('08','resume',[fixed.find(x=>x.windowResume)],true);
    evidence('08','submit',[fixed.find(x=>x.paused && x.zero),done.find(x=>x.kind==='native')]);
    const pair=tick=>{
      const replay=done.find(x=>x.kind==='replay' && tracked.get(x.parent)?.tick===tick &&
        x.receiptOf===tracked.get(x.parent)?.receipt);
      return [tracked.get(replay?.parent),replay];
    };
    evidence('09','replay',[fixed[0],...pair(2400),...pair(2401)]);
    const proofs=await Promise.all(earned.values());
    return epoch===ticket ? proofs : [];
  }
  // course.js emits this event after a confirmed deletion here or in a related tab.
  globalThis.addEventListener?.('nm-course-clear',reset);
  return {observe,issued,result,gather,reset};
}


// Separate namespace for active readings of a public archive. These are never
// model starts. No credit from render, restore, saved answers or a URL alone.
const archiveChecks={
  '01':['archive-source','fig5-signals'],
  '05':['archive-stages','iris2022'],
  '06':['archive-peaks','fig5-signals']
};
const fig5Bytes='a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e';
const irisRecords='79d93a191938afe9701306d75a9bb81fcd8c520249f149037dd83c675d310b31';
async function sameFig5(archive) {
  if(archive?.kind!=='archive' || archive.version!==1 || archive.hz!==8000 ||
     archive.rows!==3200 || archive.samples?.length!==3200) return false;
  return sameFig5Samples(archive.samples);
}

export async function sameFig5Samples(samples) {
  if(!Array.isArray(samples) || samples.length!==3200) return false;
  const bytes=new DataView(new ArrayBuffer(3200*9*8));
  let pos=0;
  for(const row of samples) {
    if(row.length!==9 || !row.every(Number.isFinite)) return false;
    for(const v of row) { bytes.setFloat64(pos,v,true); pos+=8; }
  }
  const digest=await crypto.subtle.digest('SHA-256',bytes);
  return [...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,'0')).join('')===fig5Bytes;
}

// Counts alone cannot identify which objects changed. Use the same
// canonical record order as the independently installable Iris reader.
export async function sameIrisRecords(records) {
  const canonical=records.map(r=>r.D.join(',')+'|'+r.S.join(',')+'|'+r.bits+'\n').join('');
  const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical));
  return [...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,'0')).join('')===irisRecords;
}

export function createArchiveProofs(record) {
  let live;
  const trusted=e=>e instanceof Event && e.isTrusted && !document.hidden;
  function reset() {
    const old=live;
    live=null;
    old?.close();
  }
  function begin(e,topic,show,close) {
    if(!trusted(e) || e.type!=='click' || !archiveChecks[topic] ||
       !location.hash.startsWith('#course/'+topic) || document.getElementById('course').hidden) return false;
    reset();
    const [action,route]=archiveChecks[topic];
    live={topic,route,action,show,close,typed:new Map(),ticks:new Set(),ids:new Set()};
    return true;
  }
  function visible(s) {
    return live===s && location.hash==='#'+s.route && !document.getElementById(s.route).hidden;
  }
  function allowed(e) {
    return live && !live.saving && trusted(e) && visible(live);
  }
  // Existing lesson fields may contain answers from localStorage. Each value
  // has to be entered again, in this attempt, before the built-in check.
  document.addEventListener('input',e=>{
    if(!allowed(e) || !(e.target instanceof HTMLInputElement) || e.target.closest('[hidden]')) return;
    if(e.target.closest('#signalSeek,#peakStudy,#irisChangesTask,#archiveTask')) {
      live.typed.set(e.target,e.target.value);
    }
  });
  const fresh=(s,fields)=>fields.every(f=>f && s.typed.get(f)===f.value);
  async function finish(s,measurements,archive) {
    s.saving=true;
    try {
      if(s.topic!=='05' && !await sameFig5(archive)) throw Error();
      const runKey=await hash(['archive-reading/1',s.topic,s.topic==='05'?irisRecords:fig5Bytes,measurements]);
      const proofKey=await hash(['archive-proof/1',s.action,runKey,crypto.randomUUID()]);
      if(!visible(s)) return;
      record({topic:s.topic,skill:'browser',action:s.action,interface:'browser',
              runKey,proofKey,completedAt:Date.now()});
      s.show('Работа с архивом подтверждена. Собственный запуск в этой проверке не выполнялся.',true);
    } catch {
      if(!visible(s)) return;
      s.saving=false;
      s.show('Не удалось подтвердить архив или записать отметку. Повторите проверку по исходным данным.');
    }
  }
  // Called from signalReader only after selection in the verified plot.
  function sample(e,archive,pulses,tick,view) {
    if(!allowed(e) || live.topic==='05') return;
    const s=live;
    if(e.type==='submit') {
      const field=document.getElementById('signalTick');
      const entered=s.typed.get(field);
      s.typed.delete(field);
      if(!entered || Number(entered)!==tick) return;
    }
    if(s.archive && s.archive!==archive) return reset();
    s.archive=archive;
    if(s.topic==='01') {
      const front=pulses[0].start;
      s.chosen=tick;
      if(tick===front || tick===front-1) s.ticks.add(tick);
    } else {
      const n=view==='early'?0:view==='late'?1:-1;
      if(n<0) return;
      for(const [k,r] of pulses[n].responses.entries()) {
        if(tick===r.peak) s.ticks.add(2*n+k);
      }
    }
  }
  function source(e) {
    if(allowed(e) && live.topic==='01' && e.type==='click') live.source=true;
  }
  function identify(e,choice,hz) {
    if(!allowed(e) || live.topic!=='01') return;
    const s=live;
    if(!s.source) return s.show('Откройте «Условия и источники» и сверьте частоту записи.');
    if(!choice || !fresh(s,[choice,hz]) || choice.value!=='reference' || !/^8[ \u00a0\u202f]?000$/.test(hz.value.trim()))
      return s.show('Выберите источник и введите частоту в герцах. Проверьте, где получена запись.');
    if(!s.ticks.has(799) || !s.ticks.has(800) || s.chosen!==800 ||
       document.getElementById('signalSlider').value!=='800' || document.getElementById('signalTick').value!=='800')
      return s.show('Выберите такт до переднего фронта и следующий за ним. Оставьте выбранным первый такт с единичным входом.');
    void finish(s,['reference',8000,799,800],s.archive);
  }
  function peak(e,fields,archive,pulses) {
    if(!allowed(e) || live.topic!=='06') return;
    const s=live;
    if(s.archive!==archive || s.ticks.size!==4)
      return s.show('В каждом из двух окон восстановления выберите такты максимумов обеих моделей.');
    if(!fresh(s,fields)) return s.show('Заново введите все четыре значения времени в этой проверке.');
    const values=pulses.flatMap(p=>p.responses.map(r=>[r.peak,r.ms]));
    if(values.length!==4 || !values.every(([tick,ms],i)=>tick===[913,924,2513,2524][i] &&
       Math.abs(ms-Number(fields[i].value.trim().replace(',','.')))<=1e-9)) return;
    void finish(s,values,archive);
  }
  function stages(e,a,b) {
    if(!live || live.topic!=='05' || live.saving) return;
    live.ids.clear();
    live.typed.clear();
    live.pair=a==='4' && b==='5' && allowed(e);
  }
  function object(e,a,b,id) {
    if(allowed(e) && live.topic==='05' && live.pair && a==='4' && b==='5' && (id===54 || id===57))
      live.ids.add(id);
  }
  function changes(e,fields,answers,origin) {
    if(!allowed(e) || live.topic!=='05' || origin!==irisRecords) return;
    const s=live;
    if(!s.pair || s.ids.size!==2) return s.show('Сравните этапы 4 и 5 и самостоятельно выберите объекты № 54 и № 57.');
    if(!fresh(s,fields)) return s.show('Введите четыре ответа заново. Готовые значения не учитываются.');
    if(answers.length===4 && answers.every((v,i)=>v===[12,6,1,0][i])) void finish(s,[4,5,54,57,...answers]);
  }
  window.addEventListener('nm-course-clear',reset);
  window.addEventListener('hashchange',()=>{if(live && location.hash!=='#'+live.route) reset();});
  return {begin,reset,sample,source,identify,peak,stages,object,changes};
}

// A new request belongs only to this page. The two lines are never stored,
// sent over HTTP or accepted separately. Digests catch mix-ups, not forgery.
export function createConsoleProof() {
  let issued=null;
  const reset=()=>{issued=null;};
  globalThis.addEventListener?.('nm-course-clear',reset);
  function begin() {
    const bytes=crypto.getRandomValues(new Uint8Array(16));
    const code=[...bytes].map(b=>b.toString(16).padStart(2,'0')).join('');
    issued={code,at:Date.now()};
    return code;
  }
  async function check(validation,execution) {
    const ticket=issued;
    if(!ticket || Date.now()-ticket.at>3600000)
      throw new Error('Получите новый код и повторите обе команды в чистой копии.');
    const first=validation.trim(), second=execution.trim();
    const a=/^NM08-C1\.(\d{13})\.([a-f0-9]{64})\.([a-f0-9]{64})$/.exec(first);
    const b=/^NM08-R1\.(\d{13})\.(\d{13})\.([a-f0-9]{64})\.([a-f0-9]{64})$/.exec(second);
    if(!a || !b || !digest(a[2]) || !digest(b[3]))
      throw new Error('Скопируйте полностью одну строку NM08-C1 и одну NM08-R1, без остального вывода.');
    const checked=Number(a[1]), started=Number(b[1]), ended=Number(b[2]);
    if(!(ticket.at<=checked && checked<=started && started<ended && ended<=Date.now()))
      throw new Error('Проверьте порядок команд и время. Сначала получите код, затем проверьте проект и запустите расчёт.');
    const seal=async line=>{
      const text=[ticket.code,a[2],line.slice(0,-65)].join('\n');
      const buf=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
      return [...new Uint8Array(buf)].map(v=>v.toString(16).padStart(2,'0')).join('');
    };
    if(await seal(first)!==a[3] || await seal(second)!==b[4])
      throw new Error('Строки не согласуются. Используйте один код, одну программу и ту же копию Fig5.');
    const runKey=await hash(['course-console/1',a[2],b[3],started,ended]);
    const proofKey=await hash(['course-practice/1','08','direct',runKey,a[3],b[4]]);
    if(ticket!==issued || Date.now()-ticket.at>3600000)
      throw new Error('Код проверки больше не действует.');
    reset();
    return {topic:'08',skill:'console',action:'direct',interface:'console',runKey,proofKey,completedAt:ended};
  }
  return {begin,check,current:()=>issued?.code};
}
