// Only an explicit inspection may contact a compute server. The list is local.
import {createPlot,fmt,time,views,limit} from './plot.js';
const $=id=>document.getElementById(id);
const select=$('serverSelect'), inspect=$('inspectServer'), result=$('serverResult');
const components=new Map([
  ['NArticleNeuron','Модель нейрона'],
  ['NPGenerator','Генератор импульсов'],
  ['UStatisticDoubleMatrix','Запись результатов']
]);
const messages=new Map([
  ['server_unavailable','Сервер недоступен. Проверьте подключение к локальной сети.'],
  ['server_identity','Не удалось подтвердить подлинность сервера. Сверьте его настройки с администратором.'],
  ['server_changed','Настройки сервера изменились. Обновите список и выберите сервер заново.'],
  ['unknown_server','Сервер исключён из списка. Обновите список и выберите другой сервер.'],
  ['invalid_server_reply','Ответ не соответствует выбранному серверу или условиям проверки.'],
  ['project_changed','Версия общего проекта изменилась. Уточните версию Fig5 перед новой проверкой.'],
  ['local_project_changed','Новый расчёт не отправлен. Локальная копия Fig5 изменилась или недоступна. Сохраните правки отдельно и восстановите исходную модель для нового запуска. Уже отправленные расчёты доступны.'],
  ['server_timeout','Сервер не ответил вовремя. Проверьте связь и повторите проверку.'],
  ['access_denied','Нет доступа к этому серверу. Обратитесь к администратору.'],
  ['invalid_command','Сервер отклонил параметры команды.'],
  ['command_conflict','Номер команды уже относится к другому действию. Сверьте расчёты в списке.'],
  ['unknown_command','Команда с этим номером не найдена.'],
  ['unknown_run','Эксперимент не найден. Обновите список.'],
  ['invalid_transition','Состояние эксперимента изменилось. Обновите список.'],
  ['run_already_finished','Эксперимент уже завершён.'],
  ['cancellation_pending','Остановка уже запрошена.'],
  ['queue_full','В очереди нет места для нового эксперимента.'],
  ['snapshot_failed','Не удалось подготовить копию проекта.'],
  ['storage_failed','Не удалось сохранить данные на сервере.'],
  ['result_unavailable','Результат недоступен. Обновите список и проверьте выбор.'],
  ['parent_changed','Изменилась исходная версия эксперимента. Обновите список и выберите её заново.'],
  ['outcome_unknown','Нет подтверждения приёма команды.'],
  ['incompatible','Сервер не поддерживает этот эксперимент.']
]);
const exact=(value,keys)=>value && typeof value==='object' && !Array.isArray(value) &&
  Object.keys(value).length===keys.length && keys.every(key=>Object.hasOwn(value,key));
const digest=value=>typeof value==='string' && /^[0-9a-f]{64}$/.test(value);
const id=value=>typeof value==='string' && /^[1-9]\d{0,19}$/.test(value) &&
  (value.length<20 || value<='18446744073709551615');
function validList(value) {
  const seen=new Set(), titles=new Set();
  return exact(value,['ok','servers']) && value.ok===true && Array.isArray(value.servers) &&
    value.servers.length<=32 && value.servers.every(item=>{
      if(!exact(item,['id','title']) || typeof item.id!=='string' ||
         !/^[a-z][a-z0-9_-]{0,31}$/.test(item.id) || seen.has(item.id) ||
         typeof item.title!=='string' || item.title.trim()!==item.title || titles.has(item.title) ||
         !/^[0-9a-zA-Zа-яА-ЯёЁ .()_-]{1,60}$/.test(item.title)) return false;
      seen.add(item.id);
      titles.add(item.title);
      return true;
    });
}
function validReport(value,server) {
  return exact(value,['ok','server','member','machine','profileSha256','engineSha256','projectSha256',
                       'compatible','missing','platform','qt','binding','workspaceId']) &&
    typeof value.workspaceId==='string' && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(value.workspaceId) &&
    value.workspaceId!=='00000000-0000-0000-0000-000000000000' &&
    value.ok===true && value.server===server && id(value.member) && id(value.machine) &&
    [value.profileSha256,value.engineSha256,value.projectSha256,value.binding].every(digest) &&
    ['Windows','Linux'].includes(value.platform) && typeof value.qt==='string' &&
    /^[56]\.\d{1,2}\.\d{1,2}$/.test(value.qt) && Array.isArray(value.missing) &&
    value.missing.every(name=>components.has(name)) && new Set(value.missing).size===value.missing.length &&
    value.compatible===(value.missing.length===0);
}

let pending;
function status(state,text,code='') {
  const note=$('serverStatus');
  note.dataset.state=state;
  note.dataset.error=code;
  note.textContent=text;
}
function reset() {
  clearCourseServer();
  leaveShared();
  $('openShared').hidden=true;
  $('openShared').onclick=null;
  pending?.abort();
  pending=null;
  result.hidden=true;
  delete result.dataset.server;
  $('serverDetails').open=false;
  $('serverMissing').replaceChildren();
  result.querySelectorAll('dd,h3,p').forEach(field=>{field.textContent='';});
  inspect.disabled=!select.value;
  inspect.removeAttribute('aria-disabled');
  $('reloadServers').hidden=true;
}
function choose() {
  reset();
  status('ready',select.value?'Выбран сервер «'+select.selectedOptions[0].textContent+'». Совместимость ещё не проверена.':'Выберите сервер из списка.');
}
function show(value,title) {
  $('serverName').textContent=title;
  $('serverPlatform').textContent=value.platform+' · Qt '+value.qt;
  $('serverMember').textContent=value.member;
  $('serverMachine').textContent=value.machine;
  $('serverId').textContent=value.server;
  $('serverProfile').textContent=value.profileSha256;
  $('serverEngine').textContent=value.engineSha256;
  $('serverProject').textContent=value.projectSha256;
  $('serverBinding').textContent=value.binding;
  $('serverComponents').textContent=value.compatible
    ? 'Все три класса компонентов Fig5 зарегистрированы в программе расчёта.'
    : 'Отсутствующие классы компонентов';
  const missing=$('serverMissing');
  missing.hidden=value.compatible;
  for(const name of value.missing) {
    const item=document.createElement('li');
    item.textContent=components.get(name)+' · '+name;
    missing.append(item);
  }
  result.dataset.server=value.server;
  if(value.compatible) {
    $('courseServer').hidden=false;
    $('courseServerForm').onsubmit=e=>verifyCourseServer(e,value);
  }
  result.hidden=false;
  $('openShared').hidden=!value.compatible;
  if(value.compatible) $('openShared').onclick=()=>openShared(value,title);
  status(value.compatible?'compatible':'incompatible',
    'Сервер «'+title+'» '+(value.compatible?'прошёл проверку для Fig5.':'не поддерживает все компоненты Fig5.'));
}

// This is an opt-in, read-only recheck. Old sessions and hidden or changed
// selections must not receive credit when the user has left the exercise.
let courseRequest;
function clearCourseServer() {
  courseRequest?.abort();
  courseRequest=null;
  $('courseServerForm').reset();
  $('courseServerForm').onsubmit=null;
  $('courseServerNote').textContent='';
  $('courseInspect').disabled=false;
  $('courseServer').open=false;
  $('courseServer').hidden=true;
}
window.addEventListener('nm-course-clear',clearCourseServer);
window.addEventListener('storage',event=>{
  if((event.key===null || event.key==='NeuroModeler.course.v1') && event.newValue===null)
    clearCourseServer();
});
async function verifyCourseServer(event,report) {
  event.preventDefault();
  const note=$('courseServerNote');
  const current=()=>select.value===report.server && !result.hidden && !$('servers').hidden &&
    $('courseServer').open && $('courseSeparate').checked &&
    $('courseMachine').value.trim()===report.machine;
  if(!event.isTrusted || pending || courseRequest || !report.compatible) return;
  if(!current()) {
    note.textContent='Сверьте номер с настройками второго компьютера.';
    return;
  }
  const controller=courseRequest=new AbortController();
  const active=()=>courseRequest===controller && current();
  const timer=setTimeout(()=>controller.abort(),30000);
  $('courseInspect').disabled=true;
  note.textContent='Сверяем сведения о сервере…';
  try {
    const reply=await fetch('/api/servers',{method:'POST',cache:'no-store',redirect:'error',
      headers:{'X-NeuroModeler':'portal','Content-Type':'application/json'},signal:controller.signal,
      body:JSON.stringify({action:'courseServer',server:report.server})});
    const {externalAddress,...value}=await reply.json();
    if(!active()) return;
    if(reply.status!==200 || !validReport(value,report.server) || !value.compatible ||
       typeof externalAddress!=='boolean' ||
       ['machine','member','binding','profileSha256','engineSha256','projectSha256','workspaceId','platform','qt']
         .some(k=>value[k]!==report[k])) throw Error();
    if(!externalAddress) {
      note.textContent='Отдельный сетевой адрес не подтверждён. Для этой проверки выберите другой компьютер.';
      return;
    }
    const hash=async values=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',
      new TextEncoder().encode(JSON.stringify(values)))),b=>b.toString(16).padStart(2,'0')).join('');
    const runKey=await hash(['course-server/1',value.server,value.binding,value.workspaceId]);
    const proofKey=await hash(['course-verification/1',runKey,crypto.randomUUID()]);
    const {recordPractice}=await import('./course.js');
    if(!active()) return;
    const added=recordPractice({topic:'08',skill:'network',action:'compatibility',interface:'browser',
      completedAt:Date.now(),runKey,proofKey});
    note.textContent=added?'Совместимость проверена. Отметка добавлена.':'Эта проверка уже записана.';
  } catch {
    if(active()) note.textContent='Не удалось подтвердить совместимость. Проверьте выбранный сервер заново.';
  } finally {
    clearTimeout(timer);
    if(courseRequest===controller) {
      if(!current()) note.textContent='Сведения изменены. Повторите проверку.';
      courseRequest=null;
      $('courseInspect').disabled=false;
    }
  }
}

async function request(server='') {
  reset();
  const controller=pending=new AbortController();
  const options={cache:'no-store',redirect:'error',headers:{'X-NeuroModeler':'portal'},signal:controller.signal};
  const title=select.selectedOptions[0]?.textContent;
  if(server) {
    // Keep keyboard focus on the button while the operator can still change
    // the selection. Only the current request may update the result.
    inspect.setAttribute('aria-disabled','true');
    status('checking','Проверяем «'+title+'»…');
    options.method='POST';
    options.headers['Content-Type']='application/json';
    options.body=JSON.stringify({action:'inspectServer',server});
  } else {
    $('serverPicker').hidden=true;
    select.replaceChildren(new Option('Выберите сервер',''));
    status('loading','Читаем список серверов…');
  }
  const timer=setTimeout(()=>controller.abort(),30000);
  try {
    const reply=await fetch('/api/servers',options);
    const value=await reply.json();
    if(controller!==pending || select.value!==server) return;
    if(server) {
      if(reply.status===200 && validReport(value,server)) show(value,title);
      else {
        const code=!reply.ok && exact(value,['ok','error']) && value.ok===false && messages.has(value.error)
          ? value.error : 'invalid_server_reply';
        status('error','Сервер «'+title+'». '+messages.get(code),code);
        $('reloadServers').hidden=!['unknown_server','server_changed'].includes(code);
      }
    } else {
      if(reply.status!==200 || !validList(value)) throw Error();
      if(!value.servers.length) {
        status('empty','Серверы не настроены. Для подключения обратитесь к администратору.');
        $('reloadServers').hidden=false;
        return;
      }
      for(const row of value.servers) select.add(new Option(row.title,row.id));
      select.value='';
      $('serverPicker').hidden=false;
      inspect.disabled=true;
      status('ready','Выберите сервер из списка.');
    }
  } catch {
    if(controller!==pending) return;
    if(server) {
      const code=controller.signal.aborted?'server_timeout':'invalid_server_reply';
      status('error',controller.signal.aborted?messages.get(code):
        'Ответ не получен или повреждён. Проверьте соединение и повторите проверку.',code);
    } else {
      status('error','Не удалось получить список серверов от локального диспетчера.');
      $('reloadServers').hidden=false;
    }
  } finally {
    clearTimeout(timer);
    if(controller===pending) {
      pending=null;
      inspect.removeAttribute('aria-disabled');
    }
  }
}

export function close() {
  reset();
  select.replaceChildren();
  $('serverPicker').hidden=true;
  status('loading','Читаем список серверов…');
}
export function open(enabled) {
  if(!enabled) {
    status('off','В режиме автономного просмотра связь с серверами отключена.');
    return;
  }
  if(!pending) request();
}
select.onchange=choose;
inspect.onclick=()=>{
  if(!pending && select.value && !$('servers').hidden) request(select.value);
};
$('reloadServers').onclick=()=>request();

// Shared experiments are scoped to a verified server and member. Reads never
// submit calculations. A network failure leaves the exact outgoing bytes pending.
const phases=new Map([
  ['queued','В очереди'],['checking','Проверка'],['starting','Подготовка'],
  ['running','Расчёт'],['pausing','Переход на паузу'],['paused','Пауза'],
  ['resuming','Возобновление'],['cancelling','Остановка'],['disconnected','Нет связи с программой'],
  ['completed','Завершён'],['cancelled','Остановлен'],['failed','Ошибка']
]);
const finished=row=>['completed','cancelled','failed'].includes(row.state);
const key=row=>row.owner+'/'+row.id;
const sourceOk=row=>(row.parentOwner==='' && row.parentRun==='' && row.parentReceiptSha256==='') ||
  (id(row.parentOwner) && id(row.parentRun) && digest(row.parentReceiptSha256));
const common=['ok','server','binding'];
const bad='invalid_server_reply';
const numberOk=n=>Number.isInteger(n) && n>=0;
function validRows(value,offset) {
  const keys=new Set();
  return exact(value,[...common,'total','offset','runs']) && numberOk(value.total) && value.total<=128000 &&
    value.offset===offset && Array.isArray(value.runs) && value.runs.length===Math.min(50,Math.max(0,value.total-offset)) &&
    value.runs.every(r=>{
      if(!exact(r,['owner','id','created','state','ticks','desired','ns','parentOwner','parentRun',
                   'parentReceiptSha256','receiptSha256']) ||
         !id(r.owner) || !id(r.id) || keys.has(key(r)) || ![2,3].includes(r.ns) ||
         !sourceOk(r) || r.id===r.parentRun || !phases.has(r.state) || !['run','pause','cancel'].includes(r.desired) ||
         !numberOk(r.ticks) || r.ticks>3200 || typeof r.created!=='string' || r.created.length!==24 ||
         !Number.isFinite(Date.parse(r.created)) || new Date(r.created).toISOString()!==r.created ||
         (r.state==='completed' ? r.ticks!==3200 || !digest(r.receiptSha256) : r.receiptSha256!=='')) return false;
      keys.add(key(r));
      return true;
    });
}
const actions=new Map([['projectPause','Пауза'],['projectResume','Продолжить'],['projectCancel','Остановить']]);
const storageKey='nm.shared.pending.v1';
const panel=$('sharedProject'), dialog=$('sharedConfirmation');
const transfer=$('sharedTransfer'), layout=$('sharedLayout');
// Names are in canonical JSON order. The digest covers all five LF files,
// including the relative paths in project.ini, for this layout and Ns only.
const layouts=new Map([
  ['files',{
    names:['Interface.xml','Model_00.xml','Parameters_00.xml','README.md','project.ini'],
    hashes:{2:'0d11e78547d488bdfdd90018edf4da903fc3224a77911a32f45fd471b6648c9f',
            3:'508700eb4c456c8bc7b6ee3735ffa950f84b762ff9e98316f7d462e851e30fb3'},
    summary:'пять файлов в одной папке',
    hint:'Все файлы будут рядом с project.ini.'
  }],
  ['nested',{
    names:['Data/Model_00.xml','Data/Parameters_00.xml','README.md','View/Interface.xml','project.ini'],
    hashes:{2:'c9f38e8f753610f26d94f91ebc3dbfc077f1657da7925a3d51e47d0d45519f62',
            3:'b5f10fc9d534bbbdb366b4da6bb75e73fb44700e7fd09af8a8053f3a88237619'},
    summary:'пять файлов с папками Data и View',
    hint:'Модель и параметры попадут в Data, интерфейс в View. Диспетчер обновит три пути в project.ini.'
  }]
]);
function showLayout() {
  $('sharedLayoutPicker').hidden=!transfer.checked;
  layout.disabled=!transfer.checked || transfer.disabled;
  if(!transfer.checked) layout.value='files';
  $('sharedTransferHint').textContent=transfer.checked
    ? 'Диспетчер изменит число сегментов в копии Fig5 на этом компьютере и отправит пять файлов. '+layouts.get(layout.value).hint
    : 'Сервер изменит число сегментов в своей копии Fig5. Чтобы передать пять файлов с этого компьютера, отметьте «Передать изменённую модель».';
}
transfer.onchange=layout.onchange=showLayout;
let shared;
function message(target,state,text) {
  $(target).dataset.state=state;
  $(target).textContent=text;
}
function notice(state,text) {
  message('sharedStatus',state,text);
}
function payload(w,action,fields) {
  return {action,server:w.report.server,binding:w.report.binding,...fields};
}
function canSend(w,cmd) {
  const fields=['action','server','binding','command'];
  if(cmd?.server!==w.report.server || cmd.binding!==w.report.binding || typeof cmd.command!=='string' ||
      !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(cmd.command) ||
      cmd.command==='00000000-0000-0000-0000-000000000000') return false;
  return cmd.action==='projectStart'
    ? exact(cmd,[...fields,'ns','paused','parentOwner','parentRun','parentReceiptSha256',
                 ...(layouts.has(cmd.transfer)?['transfer']:[])]) &&
      [2,3].includes(cmd.ns) && typeof cmd.paused==='boolean' && sourceOk(cmd)
    : exact(cmd,[...fields,'owner','id']) && actions.has(cmd.action) && cmd.owner===w.report.member && id(cmd.id);
}
function words(cmd) {
  if(cmd.action!=='projectStart') return actions.get(cmd.action)+' · расчёт № '+cmd.id;
  return 'Новая копия · '+cmd.ns+' сегмента'+(cmd.paused?' · с паузы':' · без паузы')+
    ' · '+(cmd.transfer?'передать '+layouts.get(cmd.transfer).summary:'изменить копию на сервере')+
    (cmd.parentRun?' · по расчёту № '+cmd.parentRun+' участника '+cmd.parentOwner:'');
}
// Keep the original single-command format whenever only one entry remains.
// A renamed server or a replacement machine must not bypass a pending command.
function pendingCommands(report) {
  const raw=sessionStorage.getItem(storageKey);
  if(raw===null) return {others:[]};
  const value=JSON.parse(raw);
  const records=Array.isArray(value)?value:[value];
  const machines=new Set(), servers=new Set(), others=[];
  let record;
  if(!records.length) throw Error();
  for(const entry of records) {
    if(!exact(entry,['member','machine','body']) || !id(entry.member) || !id(entry.machine) ||
       typeof entry.body!=='string') throw Error();
    const cmd=JSON.parse(entry.body);
    if(typeof cmd?.server!=='string' || !/^[a-z][a-z0-9_-]{0,31}$/.test(cmd.server) ||
       !digest(cmd.binding) || machines.has(entry.machine) || servers.has(cmd.server)) throw Error();
    machines.add(entry.machine);
    servers.add(cmd.server);
    if(entry.machine===report.machine || cmd.server===report.server) {
      if(record) throw Error();
      record=entry;
    } else others.push(entry);
  }
  return {record,others};
}
function recover(w) {
  try {
    const {record}=pendingCommands(w.report);
    if(!record) return;
    const cmd=JSON.parse(record.body);
    if(record.member!==w.report.member || record.machine!==w.report.machine || !canSend(w,cmd)) {
      w.locked=true;
      notice('error','В этой вкладке осталась команда для другого подключения. Сверьте её на исходном сервере с прежними правами.');
      return;
    }
    w.body=record.body;
    if(cmd.action==='projectStart') {
      $('sharedNs').value=String(cmd.ns);
      $('sharedPaused').checked=cmd.paused;
      transfer.checked=!!cmd.transfer;
      layout.value=cmd.transfer || 'files';
    }
    notice('unknown','Исход прежней команды не подтверждён. Сначала сверьте её с сервером.');
  } catch {
    w.locked=true;
    notice('error','Нельзя прочитать сохранённую команду. Доступен только просмотр.');
  }
}
function stopList(w) {
  clearTimeout(w.timer);
  w.read?.abort();
  w.read=null;
}
function clearPlot(w) {
  w.plot?.abort();
  w.plot=null;
  $('sharedComparison').hidden=true;
  $('sharedPlot').querySelector('g').replaceChildren();
  $('sharedReport').textContent='';
}
function leaveShared() {
  const w=shared;
  if(!w) return;
  shared=null;
  stopList(w);
  w.controller?.abort();
  if(dialog.open) dialog.close();
  clearPlot(w);
  $('sharedRuns').replaceChildren();
  for(const name of ['Address','Connection','Choice','Status','Command','Summary']) $('shared'+name).textContent='';
  panel.hidden=true;
  document.querySelector('.serverGrid').hidden=false;
}
function openShared(report,title) {
  if(shared || !report.compatible || report.server!==select.value || result.hidden) return;
  const w=shared={report,title,offset:0,total:0,rows:[],picks:[],ready:false,busy:false};
  $('sharedAddress').textContent=title+' · машина '+report.machine+' · мой номер '+report.member;
  $('sharedNs').value='2';
  $('sharedPaused').checked=false;
  transfer.checked=false;
  notice('idle','');
  recover(w);
  showLayout();
  panel.hidden=false;
  document.querySelector('.serverGrid').hidden=true;
  $('sharedTitle').focus();
  refresh(w,0);
}
$('sharedLeave').onclick=()=>{
  choose();
  select.focus();
};
function interrupted(w,reason) {
  w.ready=false;
  w.retry=false;
  // Retry only the read against the existing binding. A different workspace
  // or an unverified response still requires explicit inspection.
  w.lost=reason!=='server_unavailable' && reason!=='server_timeout';
  if(!w.lost) {
    message('sharedConnection','error','Данные могли устареть. Когда связь восстановится, нажмите «Обновить список». Повторно запускать расчёт не нужно.');
    return;
  }
  message('sharedConnection','error','Данные могли устареть. Для продолжения вернитесь к выбору сервера и повторите проверку совместимости.');
}
async function post(w,body,controller) {
  const timer=setTimeout(()=>controller.abort(),30000);
  try {
    const reply=await fetch('/api/servers',{method:'POST',cache:'no-store',redirect:'error',
      headers:{'X-NeuroModeler':'portal','Content-Type':'application/json'},body,signal:controller.signal});
    const v=await reply.json();
    if(reply.status===200 && v?.ok===true && v.server===w.report.server && v.binding===w.report.binding) return v;
    if(!reply.ok && exact(v,['ok','error']) && v.ok===false && messages.has(v.error))
      return {error:v.error,refused:reply.status===409};
    throw Error();
  } catch {
    throw Error(controller.signal.aborted?'server_timeout':bad);
  } finally {
    clearTimeout(timer);
  }
}
function poll(w) {
  clearTimeout(w.timer);
  if(w===shared && w.ready && !w.busy && !dialog.open && !w.body && w.rows.some(r=>!finished(r)))
    w.timer=setTimeout(()=>refresh(w,w.offset,true),1500);
}
async function refresh(w,offset,automatic=false) {
  if(!w || w!==shared || w.busy || dialog.open || w.read) return;
  stopList(w);
  const c=w.read=new AbortController();
  if(!automatic) message('sharedConnection','loading','Читаем список экспериментов…');
  render(w);
  try {
    const v=await post(w,JSON.stringify(payload(w,'projectRuns',{offset})),c);
    if(w!==shared || c!==w.read) return;
    if(v.error || !validRows(v,offset)) throw Error(v.error || bad);
    w.rows=v.runs;
    w.total=v.total;
    w.offset=offset;
    w.ready=true;
    if(w.picks.some(p=>w.rows.some(r=>key(p)===key(r) && (p.receiptSha256!==r.receiptSha256 || p.ns!==r.ns)))) {
      w.picks=[];
      clearPlot(w);
      message('sharedReport','error','Изменился выбранный результат. Выберите пару заново.');
    }
    message('sharedConnection','ready',w.total?'':'Пока нет экспериментов.');
  } catch(e) {
    if(w!==shared || c!==w.read) return;
    interrupted(w,e.message);
    $('sharedConnection').textContent=messages.get(e.message)+' '+$('sharedConnection').textContent;
  } finally {
    if(w===shared && c===w.read) {
      w.read=null;
      render(w);
      poll(w);
    }
  }
}
// Queue view
const label=row=>'№ '+row.id+' · участник '+row.owner+' · '+row.ns+' сегмента';
function allowed(w,r,action) {
  if(!w.ready || w.busy || dialog.open || w.body || w.locked) return false;
  if(action==='repeat' || action==='snapshot') return r.state==='completed';
  if(r.owner!==w.report.member || finished(r) || r.desired==='cancel') return false;
  return action==='projectPause' ? r.state==='running' && r.desired==='run' :
         action==='projectResume' ? r.state==='paused' && r.desired==='pause' : action==='projectCancel';
}
function rowElement(w,k) {
  const li=document.createElement('li');
  li.innerHTML='<div><strong></strong><time></time><small></small></div><div><b></b><small></small></div><div class="sharedActions"></div>';
  for(const [name,title] of [...actions,['repeat','Повторить у себя'],['snapshot','Скачать модель'],['pick','Сравнить']]) {
    const b=document.createElement('button');
    b.type='button';
    b.className='quiet';
    b.dataset.action=name;
    b.textContent=title;
    b.onclick=()=>{
      const r=w.rows.find(row=>key(row)===k);
      if(!r || shared!==w || !w.ready || w.busy) return;
      if(name==='pick') {
        if(r.state!=='completed') return;
        const p=w.picks.findIndex(item=>key(item)===k);
        if(p!==-1) w.picks.splice(p,1);
        else if(w.picks.length<2) w.picks.push(r);
        clearPlot(w);
        render(w);
        return;
      }
      if(!allowed(w,r,name)) return;
      if(name==='snapshot') return saveProject(w,r);
      if(name==='repeat') prepare(w,r);
      else {
        const cmd=payload(w,name,{owner:r.owner,id:r.id,command:crypto.randomUUID()});
        if(name==='projectCancel') confirmAction(w,cmd);
        else issue(w,JSON.stringify(cmd));
      }
    };
    li.lastChild.append(b);
  }
  return li;
}
function renderRows(w) {
  const list=$('sharedRuns');
  const existing=new Map(Array.from(list.children,node=>[key(node.dataset),node]));
  for(const [index,r] of w.rows.entries()) {
    const k=key(r), own=r.owner===w.report.member, complete=r.state==='completed';
    const item=existing.get(k) || rowElement(w,k);
    existing.delete(k);
    if(list.children[index]!==item) list.insertBefore(item,list.children[index] || null);
    Object.assign(item.dataset,r);
    const [main,state,tools]=item.children;
    main.firstChild.textContent=(own?'Мой расчёт':'Участник '+r.owner)+' · '+r.ns+' сегмента';
    main.children[1].dateTime=r.created;
    main.children[1].textContent=new Date(r.created).toLocaleString('ru-RU');
    main.lastChild.textContent='№ '+r.id+(r.parentRun?' · по расчёту № '+r.parentRun+' участника '+r.parentOwner:'');
    state.firstChild.textContent=phases.get(r.state);
    const progress=r.ticks+' / 3 200 тактов · '+fmt(r.ticks/8)+' мс';
    state.lastChild.textContent=r.state==='failed'
      ? progress+'. Результат не подтверждён. Продолжить этот расчёт нельзя.'+
        (own?' Для нового запуска проверьте параметры и нажмите «Подготовить расчёт».':'')
      : r.state==='disconnected'
        ? progress+'. Дождитесь подтверждения состояния программы. Не запускайте расчёт повторно.'
        : progress;
    const selected=w.picks.findIndex(p=>key(p)===k);
    for(const button of tools.children) {
      const action=button.dataset.action;
      if(action==='pick') {
        button.hidden=!complete;
        button.textContent=selected<0?'К сравнению':'Убрать '+(selected===0?'А':'Б');
        button.setAttribute('aria-pressed',String(selected>=0));
        button.disabled=!w.ready || w.busy || (selected<0 && w.picks.length===2);
      } else {
        button.hidden=(action==='repeat' || action==='snapshot') ? !complete : !own || finished(r) ||
          (action==='projectResume' && r.state!=='paused') || (action==='projectPause' && r.state!=='running');
        button.disabled=!allowed(w,r,action);
      }
      button.setAttribute('aria-label',button.textContent+' · '+label(r));
    }
  }
  for(const old of existing.values()) old.remove();
}
function render(w) {
  const blocked=!w.ready || w.busy;
  const readonly=blocked || w.locked || !!w.body;
  for(const field of ['sharedStart','sharedNs','sharedPaused','sharedTransfer']) $(field).disabled=readonly;
  layout.disabled=readonly || !transfer.checked;
  $('sharedRefresh').disabled=!!w.read || w.busy || !!w.lost;
  $('sharedRecovery').hidden=!w.body;
  $('sharedLookup').disabled=blocked;
  $('sharedRetry').hidden=!w.retry;
  $('sharedRetry').disabled=blocked;
  if(w.body) {
    const cmd=JSON.parse(w.body);
    $('sharedCommand').textContent=words(cmd)+' · команда '+cmd.command;
  } else $('sharedCommand').textContent='';
  $('sharedPages').hidden=w.total<=50 && !w.offset;
  $('sharedRange').textContent=(w.rows.length?w.offset+1:0)+'–'+(w.rows.length?w.offset+w.rows.length:0)+' из '+w.total;
  $('sharedPrev').disabled=blocked || !!w.read || !w.offset;
  $('sharedNext').disabled=blocked || !!w.read || w.offset+50>=w.total;
  renderRows(w);
  const choice=w.picks.map((r,i)=>(i?'Б':'А')+' · '+label(r)).join('  /  ');
  const hint=choice || 'Выберите в списке два завершённых эксперимента.';
  if($('sharedChoice').textContent!==hint) $('sharedChoice').textContent=hint;
  $('sharedCompare').disabled=blocked || w.picks.length!==2;
  $('sharedClear').disabled=w.busy || !w.picks.length;
}
$('sharedRefresh').onclick=()=>refresh(shared,0);
$('sharedPrev').onclick=()=>refresh(shared,shared.offset-50);
$('sharedNext').onclick=()=>refresh(shared,shared.offset+50);
$('sharedClear').onclick=()=>{
  shared.picks=[];
  clearPlot(shared);
  render(shared);
};
function prepare(w,parent) {
  if(!w.ready || w.busy || w.body || w.locked || (transfer.checked && !layouts.has(layout.value))) return;
  confirmAction(w,payload(w,'projectStart',{
    ...(transfer.checked?{transfer:layout.value}:{}),
    command:crypto.randomUUID(),ns:parent?.ns ?? Number($('sharedNs').value),
    paused:parent ? false : $('sharedPaused').checked,parentOwner:parent?.owner ?? '',
    parentRun:parent?.id ?? '',parentReceiptSha256:parent?.receiptSha256 ?? ''
  }));
}
function confirmAction(w,cmd) {
  stopList(w);
  const start=cmd.action==='projectStart';
  $('sharedQuestion').textContent=start?'Запустить отдельный эксперимент?':'Остановить расчёт?';
  $('sharedSummary').textContent=$('sharedAddress').textContent+'. '+words(cmd)+'. '+
    (start?'Исходный проект и расчёты коллег останутся без изменений.':'Продолжить остановленный расчёт будет нельзя.');
  $('sharedAccept').textContent=start?'Запустить':'Остановить';
  $('sharedAccept').onclick=()=>{
    if(!dialog.open || w!==shared) return;
    dialog.close();
    issue(w,JSON.stringify(cmd));
  };
  dialog.showModal();
}
$('sharedStart').onclick=()=>prepare(shared);
$('sharedBack').onclick=()=>dialog.close();
dialog.onclose=()=>{ if(shared) poll(shared); };
// The only retry path follows an explicit lookup of this exact UUID.
function persist(w,body) {
  try {
    const {record,others}=pendingCommands(w.report);
    if(w.body) {
      if(record?.body!==w.body || record.member!==w.report.member || record.machine!==w.report.machine) return false;
    } else if(record) return false;
    if(body) others.push({member:w.report.member,machine:w.report.machine,body});
    if(others.length) sessionStorage.setItem(storageKey,JSON.stringify(others.length===1?others[0]:others));
    else sessionStorage.removeItem(storageKey);
    w.body=body;
    return true;
  } catch { return false; }
}
async function issue(w,body,lookup=false) {
  if(!w || w!==shared || !w.ready || w.locked || w.busy || dialog.open || !body ||
    (lookup ? body!==w.body : w.body && (!w.retry || body!==w.body))) return;
  const cmd=JSON.parse(body);
  if(!canSend(w,cmd)) return;
  if(!persist(w,body)) {
    w.locked=true;
    notice('error','Не удалось сохранить команду в этой вкладке. Запрос не отправлен.');
    render(w);
    return;
  }
  stopList(w);
  w.busy=true;
  w.retry=false;
  w.controller=new AbortController();
  notice('busy',lookup?'Сверяем номер команды…':'Ждём подтверждения сервера…');
  render(w);
  let reload=false;
  try {
    const query=lookup ? JSON.stringify(payload(w,'projectLookup',{command:cmd.command})) : body;
    const v=await post(w,query,w.controller);
    if(w!==shared) return;
    if(v.error) {
      if(lookup && v.refused && v.error==='unknown_command') {
        w.retry=true;
        notice('unknown','Сервер не нашёл эту команду. Можно отправить её повторно с тем же номером и параметрами.');
        return;
      }
      if(lookup || !v.refused || ['server_timeout','server_unavailable','invalid_server_reply','outcome_unknown'].includes(v.error))
        throw Error(v.error);
      if(!persist(w,null)) throw Error();
      notice('error',messages.get(v.error));
      if(['access_denied','server_changed','server_identity','unknown_server','project_changed','incompatible'].includes(v.error)) interrupted(w);
      else reload=true;
      return;
    }
    if(!exact(v,[...common,'id']) || !id(v.id) || (cmd.id && v.id!==cmd.id) || v.id===cmd.parentRun ||
       !persist(w,null)) throw Error(bad);
    notice('accepted','Приём команды подтверждён. '+words(cmd)+(cmd.id?'':' · расчёт № '+v.id)+'.');
    reload=true;
  } catch(e) {
    if(w!==shared) return;
    notice('unknown',(messages.get(e.message) || 'Ответ не получен.')+' Исход не подтверждён. Сверьте номер команды.');
    if(['access_denied','server_changed','server_identity','unknown_server','project_changed','incompatible'].includes(e.message)) interrupted(w);
  } finally {
    if(w===shared) {
      w.busy=false;
      render(w);
      if(reload) refresh(w,0);
    }
  }
}
$('sharedLookup').onclick=()=>issue(shared,shared.body,true);
$('sharedRetry').onclick=()=>issue(shared,shared.body);
// Produce a small, uncompressed ZIP containing only the reviewed Fig5 names.
// The project can be extracted in an empty directory on both platforms.
function projectZip(files,projectNames) {
  const local=[], central=[];
  let offset=0, size=0;
  const header=(n,fields)=>{
    const data=new DataView(new ArrayBuffer(n));
    for(const [at,value,bits=16] of fields) data['setUint'+bits](at,value,true);
    return data.buffer;
  };
  for(const name of projectNames) {
    const path=new TextEncoder().encode(name);
    const bytes=Uint8Array.from(atob(files[name]),c=>c.charCodeAt(0));
    let crc=0xffffffff;
    for(const byte of bytes) {
      crc^=byte;
      for(let bit=0;bit<8;bit++) crc=(crc>>>1)^((crc&1)?0xedb88320:0);
    }
    const common=[[4,20],[12,33],[14,~crc,32],[18,bytes.length,32],[22,bytes.length,32],[26,path.length]];
    local.push(header(30,[[0,0x04034b50,32],...common]),path,bytes);
    central.push(header(46,[[0,0x02014b50,32],[4,20],...common.map(([i,...fields])=>[i+2,...fields]),
                            [42,offset,32]]),path);
    offset+=30+path.length+bytes.length;
    size+=46+path.length;
  }
  const count=projectNames.length;
  const footer=header(22,[[0,0x06054b50,32],[8,count],[10,count],[12,size,32],[16,offset,32]]);
  return new Blob([...local,...central,footer],{type:'application/zip'});
}
async function saveProject(w,row) {
  stopList(w);
  w.controller=new AbortController();
  w.busy=true;
  render(w);
  let verified=false;
  message('sharedReport','loading','Сверяем файлы модели и квитанцию расчёта…');
  try {
    const {owner,id,ns,receiptSha256}=row;
    const cmd=payload(w,'projectSnapshot',{owner,id,receiptSha256});
    const result=await post(w,JSON.stringify(cmd),w.controller);
    if(w!==shared) return;
    if(result.error || !exact(result,[...common,'owner','id','ns','receiptSha256','files','filesSha256']) ||
       result.owner!==owner || result.id!==id || result.ns!==ns || result.receiptSha256!==receiptSha256 ||
       !digest(result.filesSha256)) throw Error(result.error || bad);
    // The downloaded row can belong to a colleague. Its receipt and contents,
    // not the current selection for a new run, determine the archive layout.
    const schema=[...layouts.values()].find(s=>s.hashes[ns]===result.filesSha256 && exact(result.files,s.names));
    if(!schema || !schema.names.every(name=>typeof result.files[name]==='string')) throw Error(bad);
    const ordered=Object.fromEntries(schema.names.map(name=>[name,result.files[name]]));
    const data=new TextEncoder().encode(JSON.stringify(ordered));
    const sha=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
    if(w!==shared) return;
    if(Array.from(sha,n=>n.toString(16).padStart(2,'0')).join('')!==result.filesSha256) throw Error(bad);
    verified=true;
    const link=document.createElement('a');
    link.download='Fig5-Ns'+ns+'-'+id+'.zip';
    const url=URL.createObjectURL(projectZip(ordered,schema.names));
    try {
      link.href=url;
      link.click();
    } finally {setTimeout(()=>URL.revokeObjectURL(url),60000);}
    message('sharedReport','ready','Подготовлен '+link.download+' · '+schema.summary+
      '. Распакуйте архив целиком в пустую папку и откройте project.ini в Проектировщике.');
  } catch(e) {
    if(w!==shared) return;
    if(verified) {
      message('sharedReport','error','Модель проверена, но не удалось подготовить загрузку архива в браузере. Повторите скачивание.');
      return;
    }
    message('sharedReport','error','Не удалось получить модель. '+(messages.get(e.message) || messages.get(bad)));
    if(e.message!=='result_unavailable') interrupted(w,e.message);
  } finally {
    if(w===shared) {
      w.busy=false;
      render(w);
      poll(w);
    }
  }
}
// Reading two pinned results
async function readTrace(w,r) {
  const {owner,id,receiptSha256}=r;
  const query=payload(w,'projectResult',{owner,id,receiptSha256});
  const v=await post(w,JSON.stringify(query),w.controller);
  if(w!==shared || v.error || !exact(v,[...common,'owner','id','ns','receiptSha256','traceSha256','trace']) ||
     v.owner!==owner || v.id!==id || v.ns!==r.ns || v.receiptSha256!==receiptSha256 || !digest(v.traceSha256) ||
     typeof v.trace!=='string' || v.trace.length!==307200 || !/^[a-zA-Z0-9+/]+$/.test(v.trace))
    throw Error(v.error || bad);
  const bytes=Uint8Array.from(atob(v.trace),x=>x.charCodeAt(0));
  const sha=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  if(Array.from(sha,n=>n.toString(16).padStart(2,'0')).join('')!==v.traceSha256) throw Error(bad);
  const data=new DataView(bytes.buffer);
  const marker=(flag,offset)=>flag===0 ? offset===-1 : flag===1 && offset>=0 && offset<=1/8000;
  const rows=Array.from({length:3200},(_,i)=>{
    const row=Array.from({length:9},(_,j)=>data.getFloat64(8*(9*i+j),true));
    const input=i>=800 && i<808 || i>=2400 && i<2408;
    if(!row.every(Number.isFinite) || Math.abs(row[0]-i/8000)>1e-12 || Math.abs(row[1]-(i+1)/8000)>1e-12 ||
       row[8]!==Number(input) || !marker(row[3],row[4]) || !marker(row[6],row[7])) throw Error(bad);
    return row;
  });
  return {rows,hash:v.traceSha256};
}
function showComparison(w,a,b) {
  let peak=0, maximum=0, identical=true, iaf=true;
  const series=a.rows.map((r,i)=>{
    const s=b.rows[i], d=Math.abs(r[2]-s[2]);
    if(d>maximum) {peak=i;maximum=d;}
    if(r.some((v,j)=>v!==s[j])) identical=false;
    if(r[5]!==s[5] || r[6]!==s[6] || r[7]!==s[7]) iaf=false;
    // The common renderer plots columns 2 and 5. Here both are CSNM.
    return [r[0],r[1],r[2],0,0,s[2]];
  });
  const str=maximum>0 && maximum<1e-8 ? maximum.toExponential(3).replace('.',',') : fmt(maximum,8);
  $('sharedFinding').textContent=(identical?'Совпали все девять рядов на 3 200 тактах.':
    'В записях есть различия. '+(iaf?'Все три выхода IaF совпали.':'Выходы IaF различаются.'))+
    (maximum>0?' Наибольшая разность потенциалов CSNM по модулю за 400 мс составила '+str+
     ' усл. ед. Впервые она достигнута при '+time(peak)+' (такт '+peak+').':' Потенциалы CSNM совпали на всех тактах.');
  $('sharedLegendA').textContent='А · '+label(w.picks[0]);
  $('sharedLegendB').textContent='Б · '+label(w.picks[1]);
  const comparison=$('sharedComparison');
  Object.assign(comparison.dataset,{a:a.hash,b:b.hash,identical,iaf,maximum,peak});
  comparison.hidden=false;
  const scales=comparison.querySelectorAll('[data-scale]'), range=$('sharedSample');
  const svg=$('sharedPlot'), signal=(w.plot=new AbortController()).signal;
  const draw=createPlot(svg,series,chooseTick,signal);
  let view='all', index=peak;
  function chooseTick(i) {
    index=limit(i,views[view].lo,views[view].hi);
    range.value=index;
    range.setAttribute('aria-valuetext',time(index)+' · А '+fmt(series[index][2],8)+' · Б '+fmt(series[index][5],8));
    $('sharedTime').textContent=time(index);
    $('sharedA').textContent=fmt(series[index][2],8);
    $('sharedB').textContent=fmt(series[index][5],8);
    draw(view,index,[null,null]);
  }
  function scale(name) {
    view=name;
    for(const button of scales) button.setAttribute('aria-pressed',String(button.dataset.scale===view));
    range.min=views[view].lo;
    range.max=views[view].hi;
    chooseTick(index);
  }
  for(const button of scales) button.addEventListener('click',()=>scale(button.dataset.scale),{signal});
  range.addEventListener('input',()=>chooseTick(range.valueAsNumber),{signal});
  const observer=new ResizeObserver(()=>chooseTick(index));
  signal.addEventListener('abort',()=>observer.disconnect(),{once:true});
  observer.observe(svg);
  scale('all');
  $('sharedPlotTitle').focus();
}
$('sharedCompare').onclick=async()=>{
  const w=shared;
  if(!w?.ready || w.busy || w.picks.length!==2) return;
  stopList(w);
  clearPlot(w);
  w.controller=new AbortController();
  w.busy=true;
  render(w);
  message('sharedReport','loading','Сверяем обе квитанции, контрольные суммы и отсчёты…');
  try {
    const a=await readTrace(w,w.picks[0]);
    if(w!==shared) return;
    const b=await readTrace(w,w.picks[1]);
    if(w!==shared) return;
    showComparison(w,a,b);
    message('sharedReport','ready','Проверены оба результата. В каждом 3 200 тактов по 0,125 мс.');
  } catch(e) {
    if(w!==shared) return;
    clearPlot(w);
    message('sharedReport','error','Сравнение недоступно. '+(messages.get(e.message) || messages.get(bad)));
    if(e.message!=='result_unavailable') interrupted(w,e.message);
  } finally {
    if(w===shared) {
      w.busy=false;
      render(w);
      poll(w);
    }
  }
};
