// Public, offline course. No model control and no access to the launch queue.
export const storageKey='NeuroModeler.course.v1';
export const skills={desktop:'Штатное окно',browser:'Браузер',console:'Консоль',
  network:'Локальная сеть',model:'Понимание модели',interpretation:'Научный вывод'};

// Bump just the affected entry for a change to the problem or the skill.
// Spelling, tips and page layout are independent of these versions.
export const editions={'01a':1,'01b':1,'02a':1,'02b':1,'03a':1,'03b':1,'04a':1,'04b':1,
  '05a':1,'05b':1,'06a':1,'06b':1,'07a':1,'07b':1,'08a':1,'08b':1,'09a':1,'09b':1};
export const actions={
  '01:browser':['archive-source','browser','В архиве Fig5 проверены источник, частота и первый фронт входного сигнала.'],
  '05:browser':['archive-stages','browser','В архиве Iris2022 сопоставлены ответы на этапах 4 и 5. Найдены исправление и новая ошибка.'],
  '06:browser':['archive-peaks','browser','По архиву Fig5 измерены времена максимумов CSNM и IaF в двух окнах восстановления.'],
  '01:desktop':['first-step','window','После одного шага получен и проверен отсчёт Fig5.'],
  '02:desktop':['compare-tempo','window','При двух темпах сверены границы одного такта.'],
  '03:desktop':['reopen-diagram','window','После сохранения и открытия проверены обе связи и параметры.'],
  '04:desktop':['amplitude','window','Сверены входы опоры и изменённой копии и оба усиления.'],
  '05:desktop':['iris-stage','window','Завершён этап Iris2022, сверены структура и ответы на два объекта.'],
  '06:desktop':['readback','window','После экспорта и открытия сверены каналы и отсчёты.'],
  '07:desktop':['resume-series','window','Проверены продолжение серии и повтор выбранной точки.'],
  '08:browser':['submit','browser','Из браузера запущен Fig5 и продолжено задание штатного окна. Оба результата сверены.'],
  '08:desktop':['resume','window','Штатное окно продолжило тот же приостановленный расчёт.'],
  '08:console':['direct','console','Сверены самостоятельный процесс консоли и его три выходных ряда.'],
  '08:network':['compatibility','browser','Для выбранного сервера подтверждена совместимость с проектом Fig5.'],
  '09:browser':['replay','browser','Для D и E сверены журналы и сигналы первичных расчётов, повторов и исходной записи.']
};

const object=v=>v!==null && typeof v==='object' && !Array.isArray(v);
const keys=(v,fields)=>object(v) && Object.keys(v).length===fields.length &&
  fields.every(f=>Object.hasOwn(v,f));
const text=v=>typeof v==='string' && v.trim().length>0;
const time=v=>Number.isSafeInteger(v) && v>0 && v<8640000000000000;
const id=v=>typeof v==='string' && /^[a-f0-9]{64}$/.test(v) && !/^0+$/.test(v);
const check=v=>{if(!v) throw new Error('Invalid local course record');};
export function route(hash) {
  if(hash==='course') return {};
  const m=/^course\/(0[1-9])(?:\/(\1[ab]))?$/.exec(hash);
  return m?{topic:m[1],task:m[2]}:{missing:true};
}
export function destination(link) {
  if(keys(link,['section','label']) && ['control','servers','fig5','fig5-signals','iris2022'].includes(link.section))
    return '#'+link.section;
  if(keys(link,['guide','label']) && /^[a-z0-9-]+\.html#[a-z0-9-]+$/.test(link.guide))
    return '#help/'+link.guide.replace('.html#','/');
  throw new Error('Invalid course reference');
}
export function validate(data) {
  check(data.schema===1 && data.language==='ru' && data.topics.length===9);
  data.topics.forEach((topic,i)=>{
    check(topic.id==='0'+(i+1) && [topic.goal,topic.start,topic.title,topic.concept,topic.reflection.question].every(text));
    check(topic.steps.length>0 && topic.steps.every(text) && topic.reflection.criteria.every(text));
    check(topic.evidence.every(e=>Object.hasOwn(skills,e.skill) && text(e.title) && text(e.check)));
    check(topic.links.every(l=>text(l.label) && destination(l)));
    check(topic.tasks.length===2);
    topic.tasks.forEach((task,k)=>{
      check(task.id===topic.id+(k?'b':'a') && task.kind===(k?'transfer':'practice'));
      check([task.title,task.prompt,task.hint,task.solution,task.pitfall].every(text));
      const fields=task.fields;
      check(fields.length>0 && fields.length<=10 && fields.every(f=>/^[a-z][a-zA-Z0-9]*$/.test(f.id) &&
        text(f.label) && text(f.unit) && Number.isFinite(f.answer) && Number.isFinite(f.tolerance) && f.tolerance>=0));
      check(new Set(fields.map(f=>f.id)).size===fields.length);
    });
  });
  return data;
}

// Exact decimal arithmetic at the inclusive boundary. No Number("") or parseFloat("12abc").
const decimal=/^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)$/;
function numeric(s) {
  s=s.replace(',','.');
  const [whole,part='']=s.split('.');
  return [BigInt(whole+part),part.length];
}
export function evaluate(field,answer) {
  if(typeof answer!=='string' || answer.length>32 || !decimal.test(answer.trim())) return 'invalid';
  const values=[answer.trim(),String(field.answer),String(field.tolerance)].map(numeric);
  const digits=Math.max(...values.map(v=>v[1]));
  const [value,expected,epsilon]=values.map(([c,n])=>c*10n**BigInt(digits-n));
  if(!['мс','безразмерно'].includes(field.unit) && value%10n**BigInt(digits)!==0n) return 'integer';
  return value>=expected-epsilon && value<=expected+epsilon?'correct':'wrong';
}
export function assess(task,inputs) {
  return task.fields.map(f=>evaluate(f,inputs[f.id]));
}
export function revision(task) {
  return editions[task.id];
}
export function latest(history,task) {
  return history.find(entry=>entry.revision===revision(task));
}
export function passed(history,task) {
  return history.some(a=>a.revision===revision(task) && a.ok && assess(task,a.inputs).every(x=>x==='correct'));
}
export function addAttempt(history,task,inputs,at=Date.now()) {
  const states=assess(task,inputs);
  check(states.every(x=>x==='correct'||x==='wrong'));
  const entry={revision:revision(task),at,inputs:{...inputs},ok:states.every(x=>x==='correct')};
  const list=[entry,...history];
  // Retain a previous success even if followed by many retries.
  const keep=list.slice(0,40);
  if(!passed(keep,task)&&passed(list,task)) keep[39]=list.find(e=>passed([e],task));
  return keep;
}

const validInputs=inputs=>object(inputs) && Object.keys(inputs).length<=10 &&
  Object.entries(inputs).every(([k,s])=>/^[a-z][a-zA-Z0-9]*$/.test(k) && typeof s==='string' &&
    s.length<=32 && /^[0-9., +\-]*$/.test(s) && (s.match(/[.,]/g)||[]).length<=1);
export function draftValues(task,inputs) {
  return Object.fromEntries(task.fields.map(f=>[f.id,validInputs({v:inputs[f.id]})?inputs[f.id]:'']));
}
export function empty() {return {version:1,drafts:{},attempts:{},evidence:[]};}
export function validProof(row) {
  if(!keys(row,['topic','skill','action','interface','runKey','proofKey','completedAt']) ||
      ![row.topic,row.skill,row.action,row.interface].every(text) || !id(row.runKey) || !id(row.proofKey) ||
      !time(row.completedAt) || row.completedAt>Date.now()+300000) return false;
  const contract=actions[row.topic+':'+row.skill];
  return !!contract && contract[0]===row.action && contract[1]===row.interface;
}
export function accept(state,proof) {
  check(validProof(proof));
  const seen=state.evidence.find(r=>r.proofKey===proof.proofKey);
  if(seen) {
    check(Object.keys(proof).every(k=>seen[k]===proof[k]));
    return false;
  }
  if(state.evidence.some(r=>r.runKey===proof.runKey && r.topic===proof.topic && r.action===proof.action &&
    r.interface===proof.interface)) return false;
  state.evidence.unshift({...proof});
  return true;
}
export function readState(raw) {
  if(raw===null) return empty();
  const state=JSON.parse(raw);
  check(keys(state,['version','drafts','attempts','evidence']) && state.version===1 &&
    object(state.drafts) && object(state.attempts) && Array.isArray(state.evidence));
  for(const [key,d] of Object.entries(state.drafts))
    check(Object.hasOwn(editions,key) && keys(d,['revision','inputs']) && Number.isSafeInteger(d.revision) &&
      d.revision>0 && validInputs(d.inputs));
  for(const [key,items] of Object.entries(state.attempts))
    check(Object.hasOwn(editions,key) && Array.isArray(items) && items.length<=40 &&
      items.every(e=>keys(e,['revision','inputs','at','ok']) && Number.isSafeInteger(e.revision) &&
        e.revision>0 && validInputs(e.inputs) && time(e.at) && typeof e.ok==='boolean'));
  const hashes=new Set(), actionsSeen=new Set();
  for(const row of state.evidence) {
    check(validProof(row));
    const key=[row.topic,row.interface,row.action,row.runKey].join(':');
    check(!hashes.has(row.proofKey) && !actionsSeen.has(key));
    hashes.add(row.proofKey);
    actionsSeen.add(key);
  }
  return state;
}
// The .21 reader rejects additional fields. Keep its workbook readable on
// rollback. Only the browser part of topic 08 acquired a stricter rule.
export const amplitudeKey=storageKey+'.08.browser.unit.v2';
const unitCheck=row=>row.topic==='08' && row.skill==='browser';
function confirmedKeys(raw,rows) {
  if(!raw) return new Set();
  let keys;
  try { keys=JSON.parse(raw); } catch { return new Set(); }
  if(!Array.isArray(keys) || !keys.every(id)) return new Set();
  const live=new Set(rows.filter(unitCheck).map(r=>r.proofKey));
  return new Set(keys.filter(k=>live.has(k)));
}

export function localRecord(storage,notify) {
  let state=empty(),locked=false,confirmed=new Set();
  const load=()=>{
    if(!locked) {
      try {
        const store=storage();
        state=readState(store.getItem(storageKey));
        confirmed=confirmedKeys(store.getItem(amplitudeKey),state.evidence);
      }
      catch {
        locked=true;
        notify('Сохранённые ответы недоступны или повреждены. Изменения останутся в этой вкладке. Для начала новой истории можно удалить только данные курса.');
      }
    }
    return state;
  };
  return {
    load,
    verified(row) {return !unitCheck(row) || confirmed.has(row.proofKey);},
    record(proof) {
      // Only a new observation from the running portal can confirm the
      // amplitude. Never upgrade an old receipt on read or redelivery.
      const added=this.change(s=>accept(s,proof));
      if(added && unitCheck(proof)) {
        confirmed.add(proof.proofKey);
        if(!locked) {
          try {storage().setItem(amplitudeKey,JSON.stringify([...confirmed]));}
          catch {
            confirmed.delete(proof.proofKey);
            notify('Не удалось сохранить подтверждение амплитуды. Запись осталась в истории. Повторите практику после освобождения места.');
          }
        }
      }
      return added;
    },
    change(update) {
      const current=load();
      const changed=update(current);
      if(!locked && changed!==false) {
        try { storage().setItem(storageKey,JSON.stringify(current)); }
        catch {
          locked=true;
          notify('Не удалось записать историю. До перезагрузки изменения доступны только в этой вкладке.');
        }
      }
      return changed;
    },
    clear(){
      try {
        const store=storage();
        store.removeItem(amplitudeKey);
        store.removeItem(storageKey);
        confirmed.clear();
        locked=false;state=empty();notify('');
        return true;
      } catch {
        notify('Браузер запретил удаление истории. Данные не удалены.');
        return false;
      }
    }
  };
}
