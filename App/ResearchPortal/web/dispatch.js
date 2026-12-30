import {createPlot, fmt, limit, maxima, potential, time, validFig5, views} from './plot.js';

const $ = id => document.getElementById(id);
const experiment='neuron:variant:Fig5';
const pendingKey='NeuroModeler.dispatch.pending.v1';
const states={
  queued:'В очереди', checking:'Проверка', starting:'Запуск', running:'Выполняется',
  pausing:'Переход к паузе', paused:'На паузе', resuming:'Возобновление',
  cancelling:'Отмена…', cancelled:'Отменён', failed:'Ошибка', completed:'Завершён',
  disconnected:'Потеряна связь с вычислителем'
};
const cancellable=['queued','checking','starting','running','pausing','paused','resuming','disconnected'];
const messages=new Map([
  ['command_conflict','Другая команда уже зарегистрирована с этим идентификатором.'],
  ['unknown_run','Запуск не найден в рабочей области.'],
  ['queue_full','Достигнуто предельное число запусков в рабочей области.'],
  ['run_already_finished','Расчёт уже завершён.'],
  ['cancellation_pending','Диспетчер уже получил запрос на отмену.'],
  ['invalid_transition','Состояние расчёта изменилось. Проверьте очередь.'],
  ['result_unavailable','Для этого запуска пока нет полного результата.'],
  ['Waiting for confirmed worker progress','Ожидаем от вычислителя подтверждения числа тактов.'],
  ['Unable to establish worker status','Не удалось установить состояние вычислителя.'],
  ['Unexpected input set','Изменился состав файлов исходного снимка. Проверьте каталог запуска.'],
  ['Snapshot mismatch','Снимок эксперимента не совпадает с исходными данными запуска.'],
  ['Console ended or could not start without a verified receipt','Нет подтверждения результата. Проверьте журнал консольной программы.'],
  ['Failed to start console','Не удалось запустить консольную программу.'],
  ['Console rejected the configuration; see validation.log','Консольная программа отклонила конфигурацию. Подробности в validation.log.']
]);
const isId=id=>typeof id==='string' && /^[1-9]\d*$/.test(id);
const active=()=>!$('control').hidden && !document.hidden;
const dates=new Intl.DateTimeFormat('ru-RU',{dateStyle:'short',timeStyle:'medium'});
let timer, polling, pending, sending=false, loading=false;
let followId;

function setText(node,value) {
  if(node.textContent!==value) node.textContent=value;
}

// Only the dispatcher's reply is definitive. The HTTP bridge can lose contact
// after forwarding a command, including when it returns a 5xx error.
class Rejection extends Error {}
async function request(path,command,controller=new AbortController()) {
  const headers={'X-NeuroModeler':'portal'};
  const options={headers,signal:controller.signal,cache:'no-store',redirect:'error'};
  if(command) {
    options.method='POST';
    headers['Content-Type']='application/json';
    options.body=JSON.stringify(command);
  }
  const timeout=setTimeout(()=>controller.abort(),6000);
  try {
    const reply=await fetch(path,options);
    const value=await reply.json();
    if(reply.status===409 && value?.ok===false && typeof value.error==='string')
      throw new Rejection(messages.get(value.error) || value.error);
    if(!reply.ok || value?.ok!==true) throw Error();
    return value;
  } finally {clearTimeout(timeout);}
}

// Window registration is read-only. Its availability never gates the run queue.
const scenarios={
  designer:'Проектировщик', 'neuron-lab':'Нейронные эксперименты',
  'structural-training':'Структурное обучение'
};
let instanceTimer, instanceRequest;

function instanceRow(item) {
  const {id,pid,connection,active,switching,windows,project}=item;
  if(!isId(id) || !isId(pid) || !['online','checking','disconnected'].includes(connection) ||
     !Object.hasOwn(scenarios,active) || typeof switching!=='boolean' ||
     !Array.isArray(windows) || !windows.some(w=>w.scenario===active) ||
     new Set(windows.map(w=>w.scenario)).size!==windows.length ||
     typeof project.open!=='boolean' || typeof project.label!=='string' || /[\\/]/.test(project.label) ||
     !Number.isInteger(project.channels) || project.channels<0) throw Error();
  const row=$('instanceRow').content.firstElementChild.cloneNode(true);
  const current=connection==='online' && !switching;
  Object.assign(row.dataset,{instanceId:id,pid,connection,active,switching,current});
  const status=connection==='disconnected' ? 'Нет связи' : connection==='checking' ? 'Проверяем связь' :
    switching ? 'Смена режима' : 'На связи';
  row.querySelector('.instanceStatus').textContent=current ? status : status+' · данные не подтверждены';
  row.querySelector('.instanceId').textContent='ID '+id;
  row.querySelector('.instancePid').textContent='PID '+pid;

  const list=row.querySelector('.instanceWindows');
  for(const {scenario,visible,minimized} of windows) {
    if(!Object.hasOwn(scenarios,scenario) || typeof visible!=='boolean' || typeof minimized!=='boolean')
      throw Error();
    const entry=document.createElement('li');
    const selected=scenario===active;
    Object.assign(entry.dataset,{scenario,active:selected,visible,minimized});
    const name=document.createElement('span');
    name.textContent=scenarios[scenario];
    const state=document.createElement('span');
    const visibility=visible ? 'видно' : 'скрыто';
    const detail=minimized ? (visible ? 'свёрнуто' : 'скрыто и свёрнуто') : visibility;
    state.textContent=(selected ? 'режим выбран · ' : '')+'окно '+detail;
    entry.append(name,state);
    if(selected) list.prepend(entry);
    else list.append(entry);
  }
  row.querySelector('.instanceProject').dataset.open=project.open;
  row.querySelector('.projectLabel').textContent=project.open ? (project.label.trim() || 'Без названия') : 'Не открыт';
  if(project.open) row.querySelector('.projectChannels').textContent='Число каналов — '+project.channels;
  return row;
}

function showInstances(state,note,rows=[]) {
  $('instancePanel').dataset.state=state;
  setText($('instanceNote'),note);
  const list=$('instances');
  // Keep the text selection and accessibility tree stable between unchanged polls.
  list.hidden=!rows.length;
  if(rows.length!==list.children.length || rows.some((row,i)=>!row.isEqualNode(list.children[i])))
    list.replaceChildren(...rows);
}

async function pollInstances() {
  clearTimeout(instanceTimer);
  instanceRequest?.abort();
  instanceRequest=null;
  if(!active()) return;
  const controller=instanceRequest=new AbortController();
  try {
    const {instances}=await request('/api/instances',null,controller);
    if(controller!==instanceRequest) return;
    if(!Array.isArray(instances) || new Set(instances.map(item=>item.id)).size!==instances.length) throw Error();
    if(instances.length) {
      showInstances('ready','Общий проект используют Проектировщик и «Структурное обучение». К режиму «Нейронные эксперименты» эти данные не относятся.',instances.map(instanceRow));
    } else {
      showInstances('empty','Зарегистрированных экземпляров с графическим интерфейсом пока нет.');
    }
  } catch {
    if(controller===instanceRequest)
      showInstances('offline','Сведения об окнах недоступны. Повторяем запрос автоматически.');
  } finally {
    if(controller===instanceRequest) {
      instanceRequest=null;
      if(active()) instanceTimer=setTimeout(pollInstances,2000);
    }
  }
}

function enableControls() {
  const offline=$('connection').dataset.state!=='online';
  const locked=offline || !!pending || sending;
  $('submitRun').disabled=locked;
  $('startPaused').disabled=locked;
  $('retryCommand').hidden=!pending || sending;
  $('retryCommand').disabled=offline;
  $('refreshRuns').disabled=sending;
  for(const button of $('runs').querySelectorAll('button:not([hidden])')) {
    const disabled=button.dataset.action==='result' ? offline || loading : locked;
    if(button.disabled!==disabled) button.disabled=disabled;
  }
}

function connection(state,note='') {
  $('connection').dataset.state=state;
  setText($('connection'),{
    connecting:'Подключение к диспетчеру…',
    online:'Диспетчер на связи',
    offline:'Нет связи с диспетчером'
  }[state]);
  setText($('connectionNote'),note);
  $('connectionNote').hidden=!note;
  enableControls();
}

function validRun(r) {
  return isId(r?.id) && r.experiment===experiment && Object.hasOwn(states,r.state) &&
    Number.isInteger(r.ticks) && r.ticks>=0 && r.targetTicks===3200 && r.ticks<=r.targetTicks &&
    typeof r.created==='string' && Number.isFinite(Date.parse(r.created)) &&
    typeof r.diagnostic==='string';
}

function renderRuns(runs) {
  if(!Array.isArray(runs) || !runs.every(validRun) || new Set(runs.map(r=>r.id)).size!==runs.length)
    throw Error();
  // Update existing controls in place so polling does not steal keyboard focus.
  const list=$('runs');
  const firstView=!list.children.length;
  const current=new Map([...list.children].map(node=>[node.dataset.runId,node]));
  let follow;
  for(const [i,run] of runs.entries()) {
    const row=current.get(run.id) || $('runRow').content.firstElementChild.cloneNode(true);
    current.delete(run.id);
    if(run.id===followId) follow=row;
    if(list.children[i]!==row) list.insertBefore(row,list.children[i]||null);
    // History can be long. Do not rewrite unchanged rows at every poll.
    const previous=row.lastRun;
    if(previous && previous.state===run.state && previous.ticks===run.ticks &&
        previous.created===run.created && previous.diagnostic===run.diagnostic) continue;
    row.lastRun=run;
    row.dataset.runId=run.id;
    row.dataset.state=run.state;
    const name='Запуск №'+run.id;
    setText(row.querySelector('strong'),name);
    const date=row.querySelector('time');
    date.dateTime=run.created;
    date.title=run.created;
    setText(date,dates.format(new Date(run.created)));
    setText(row.querySelector('.runState'),states[run.state]);
    setText(row.querySelector('.tickCount'),run.ticks+' / '+run.targetTicks+' тактов');
    const progress=row.querySelector('progress');
    progress.value=run.ticks;
    progress.setAttribute('aria-label',name+', выполнено тактов');
    const diagnostic=row.querySelector('.diagnostic');
    setText(diagnostic,messages.get(run.diagnostic) || run.diagnostic);
    diagnostic.hidden=!run.diagnostic;
    const allowed={
      pause:run.state==='running', resume:run.state==='paused',
      cancel:cancellable.includes(run.state), result:run.state==='completed'
    };
    row.querySelector('.runActions').setAttribute('aria-label',name);
    for(const button of row.querySelectorAll('button')) button.hidden=!allowed[button.dataset.action];
  }
  for(const row of current.values()) row.remove();
  if(follow || firstView) {
    list.scrollTop=follow ? follow.offsetTop-list.offsetTop : list.scrollHeight;
    followId=null;
  }
  $('noRuns').hidden=!!runs.length;
  setText($('noRuns'),'Запусков пока нет.');
  setText($('queueSize'),runs.length?' · '+runs.length:'');
}

function stopPolling() {
  clearTimeout(timer);
  polling?.abort();
  polling=null;
}

async function refresh() {
  stopPolling();
  if(!active() || sending) return;
  const controller=polling=new AbortController();
  let interval=2000;
  try {
    const response=await request('/api/runs',null,controller);
    if(controller!==polling) return;
    renderRuns(response.runs);
    connection('online');
    if(response.runs.some(run=>cancellable.includes(run.state) || run.state==='cancelling')) interval=750;
  } catch(error) {
    if(controller!==polling) return;
    $('noRuns').hidden=true;
    const details=error instanceof Rejection ? error.message+' ' : '';
    const stale=$('runs').children.length ? 'Показаны последние доступные данные. ' : '';
    connection('offline','Не удалось обновить очередь. '+details+stale+'Повторяем подключение автоматически.');
  } finally {
    if(controller===polling) {
      polling=null;
      if(active()) timer=setTimeout(refresh,interval);
    }
  }
}

function remember(command) {
  pending=command;
  try {
    if(command) sessionStorage.setItem(pendingKey,JSON.stringify(command));
    else sessionStorage.removeItem(pendingKey);
  } catch { /* The same command remains available in this tab until reload. */ }
}

function describe({action,id,paused}) {
  if(action==='submit') return paused?'запуск Fig5 с паузы':'запуск Fig5';
  return ({pause:'пауза',resume:'продолжение',cancel:'отмена'})[action]+' для №'+id;
}

function uncertain() {
  $('commandNote').textContent='Нет подтверждения команды «'+describe(pending)+'». Можно повторить отправку той же команды.';
}

function restorePending() {
  try {
    const saved=JSON.parse(sessionStorage.getItem(pendingKey));
    if(!saved || !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(saved.command)) return;
    const {action,id,command,paused}=saved;
    if(action==='submit' && saved.experiment===experiment && typeof paused==='boolean')
      pending={action,command,experiment,paused};
    else if(['pause','resume','cancel'].includes(action) && isId(id))
      pending={action,command,id};
    if(pending) uncertain();
  } catch { /* No readable session storage. Never infer a new command. */ }
}

async function send(command) {
  if(sending || (pending && pending!==command) || $('connection').dataset.state!=='online') return;
  stopPolling();
  sending=true;
  remember(command);
  enableControls();
  $('commandNote').textContent='Отправляем команду «'+describe(command)+'»…';
  try {
    const reply=await request('/api/runs',command);
    if(!isId(reply.id) || (command.id && reply.id!==command.id)) throw Error();
    remember(null);
    if(command.action==='submit') followId=reply.id;
    $('commandNote').textContent=command.action==='submit'
      ? 'Диспетчер принял запуск №'+reply.id+'.'
      : 'Принята команда «'+describe(command)+'».';
  } catch(error) {
    if(error instanceof Rejection) {
      remember(null);
      $('commandNote').textContent='Команда отклонена. '+error.message;
    } else {
      uncertain();
      connection('offline','Проверяем связь с диспетчером…');
    }
  } finally {
    sending=false;
    enableControls();
    refresh();
  }
}

// The result has its own cursor, marks and pointer listeners. It only reads
// samples from the archive and never writes to the lesson's personal record.
let reference, result, peaks, draw, pointers;
let view='detail', index=895;
const scales=[...document.querySelectorAll('[data-run-zoom]')];
const peakButtons=[$('peakCsnm'),$('peakIaf')];

function select(i) {
  const {lo,hi}=views[view];
  index=limit(i,lo,hi);
  const moment=time(index), csnm=potential(result,index,0), iaf=potential(result,index,1);
  $('runCursor').min=lo;
  $('runCursor').max=hi;
  $('runCursor').value=index;
  $('runCursor').setAttribute('aria-valuetext',moment+', CSNM '+csnm+', IaF '+iaf);
  $('runEarlier').disabled=index===lo;
  $('runLater').disabled=index===hi;
  $('runMoment').textContent=moment;
  $('runCsnm').textContent=csnm;
  $('runIaf').textContent=iaf;
  if(reference) {
    $('refCsnm').textContent=potential(reference,index,0);
    $('refIaf').textContent=potential(reference,index,1);
  }
  draw(view,index,peaks);
}

function zoom(next,i=index) {
  view=next;
  for(const button of scales) button.setAttribute('aria-pressed',String(button.dataset.runZoom===view));
  select(i<views[view].lo || i>views[view].hi ? 895 : i);
}

function showResult({id,data,matchesArchive}) {
  pointers?.abort();
  pointers=new AbortController();
  result=data.samples;
  peaks=maxima(result);
  draw=createPlot($('runPlot'),result,select,pointers.signal);
  $('runResult').dataset.runId=id;
  $('runTitle').textContent='Результат запуска №'+id+' · Fig5';
  $('runMatch').dataset.match=String(matchesArchive);
  $('runMatch').textContent=matchesArchive
    ? 'Расчёт совпадает с архивом в пределах допуска.'
    : 'В расчёте есть расхождения с архивом.';
  peakButtons.forEach((b,k)=>{b.querySelector('strong').textContent=time(peaks[k]);});
  $('runDelay').textContent=fmt((peaks[1]-peaks[0])/8)+' мс';
  $('runResult').hidden=false;
  zoom('window',peaks[0]);
  if(active()) $('runTitle').focus();
}

async function openResult(id) {
  if(loading) return;
  loading=true;
  enableControls();
  $('resultNote').textContent='Читаем результат запуска №'+id+'…';
  $('runResult').hidden=true;
  try {
    const reply=await request('/api/runs/'+id+'/result');
    if(reply.id!==id || reply.experiment!==experiment || typeof reply.matchesArchive!=='boolean' ||
       !validFig5(reply.data,'run')) throw new Rejection('Получены неполные или неверные данные.');
    showResult(reply);
    $('resultNote').textContent='';
  } catch(error) {
    $('resultNote').textContent='Не удалось открыть результат №'+id+'. '+
      (error instanceof Rejection ? error.message : 'Проверьте связь и повторите запрос.');
    refresh();
  } finally {
    loading=false;
    enableControls();
  }
}

export function start(archiveReady) {
  $('dispatch').hidden=false;
  restorePending();
  $('submitRun').onclick=()=>send({action:'submit',command:crypto.randomUUID(),experiment,paused:$('startPaused').checked});
  $('retryCommand').onclick=()=>{if(pending) send(pending);};
  $('refreshRuns').onclick=refresh;
  $('runs').onclick=e=>{
    const button=e.target.closest('button');
    if(!button || button.disabled || button.hidden) return;
    const {action}=button.dataset, id=button.closest('li').dataset.runId;
    if(action==='result') openResult(id);
    else send({action,command:crypto.randomUUID(),id});
  };
  $('backToQueue').onclick=()=>$('queueTitle').focus();
  $('runCursor').oninput=e=>select(Number(e.target.value));
  $('runEarlier').onclick=()=>select(index-1);
  $('runLater').onclick=()=>select(index+1);
  scales.forEach(b=>{b.onclick=()=>zoom(b.dataset.runZoom);});
  peakButtons.forEach((b,k)=>{b.onclick=()=>{
    const i=peaks[k];
    zoom(i<views[view].lo || i>views[view].hi ? 'window' : view,i);
  };});
  new ResizeObserver(()=>{if(draw) draw(view,index,peaks);}).observe($('runPlot'));
  archiveReady.then(samples=>{
    reference=samples;
    $('reference').hidden=!reference;
    if(reference) {
      const [a,b]=maxima(reference);
      $('referenceNote').textContent='В архиве максимум CSNM приходится на '+time(a)+', IaF — на '+time(b)+'.';
      if(result) select(index);
    } else {
      $('referenceNote').textContent='Архив не прочитан в браузере. Показан итог сверки диспетчером.';
    }
  });
  function visibility() {
    if(active()) showInstances('loading','Запрашиваем сведения об окнах…');
    pollInstances();
    if(!active()) {stopPolling();return;}
    connection('connecting');
    refresh();
  }
  window.addEventListener('hashchange',visibility);
  document.addEventListener('visibilitychange',visibility);
  visibility();
}
