import {createPlot, fmt, limit, maxima, potential, time, validFig5, views} from './plot.js';
import {createCourseProofs} from './course-proof.js';
import {recordPractice} from './course.js';

const practice=createCourseProofs({validRun,validResult,currentResult});
function practiceError() {
  $('courseNotice').hidden=false;
  $('courseNotice').textContent='Не удалось сохранить подтверждение практики на этом устройстве.';
}
// The course observes validated results only. Its errors must never change
// the status of an acknowledged command or provoke a second submission.
async function observeResult(queue,run,reply) {
  if(practice.result(queue,run,reply,reference))
    for(const entry of await practice.gather()) recordPractice(entry);
}

const $ = id => document.getElementById(id);
const experiment='neuron:variant:Fig5';
const snapshot='project:variant:Fig5';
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
  ['invalid_command','Диспетчер не распознал команду.'],
  ['busy','Диспетчер занят. Дождитесь освобождения очереди.'],
  ['snapshot_failed','Не удалось создать снимок. Проверьте файлы Fig5 и возможность записи в рабочую папку.'],
  ['queue_write_failed','Не удалось записать задание. Проверьте рабочую папку диспетчера.'],
  ['Fig5 model differs from the selected Designer revision','Расчёт остановлен до первого такта. Модель выбранной редакции отличается от Fig5. Можно изменить только амплитуду генератора.'],
  ['verification_failed','Диспетчер не подтвердил данные снимка. Обновите параметры перед запуском.'],
  ['revision_conflict','Проект изменился. Обновите параметры и проверьте редакцию перед запуском.'],
  ['unsupported_model','Для снимка нужен исходный Fig5 с одним каналом. Допускается изменение только амплитуды генератора.'],
  ['invalid_amplitude','Примените амплитуду от 0 до 1 в выбранном канале.'],
  ['unknown_run','Запуск не найден в рабочей области.'],
  ['queue_full','Достигнуто предельное число запусков в рабочей области.'],
  ['run_already_finished','Расчёт уже завершён.'],
  ['cancellation_pending','Диспетчер уже получил запрос на отмену.'],
  ['invalid_transition','Состояние расчёта изменилось. Проверьте очередь.'],
  ['schedule_pending','Дождитесь подтверждения команд вычислителем.'],
  ['schedule_full','Для этого запуска уже задано 128 команд.'],
  ['schedule_late','Указанный такт уже выполнен. Выберите более поздний такт.'],
  ['interactive_only','Изменять амплитуду можно только в интерактивном режиме.'],
  ['replay_unavailable','Для повтора нужна проверенная первичная запись и та же версия вычислителя.'],
  ['replay_changed','Данные первичного расчёта изменились. Проверьте его квитанцию.'],
  ['replay_read_only','При повторе используется исходное расписание. Добавить команду нельзя.'],
  ['workspace_changed','Рабочая область диспетчера изменилась. Команду нельзя передать в другую очередь.'],
  ['result_unavailable','Для этого запуска пока нет полного результата.'],
  ['Waiting for confirmed worker progress','Ожидаем от вычислителя подтверждения числа тактов.'],
  ['Unable to establish worker status','Не удалось установить состояние вычислителя.'],
  ['Unexpected input set','Изменился состав файлов исходного снимка. Проверьте каталог запуска.'],
  ['Snapshot mismatch','Снимок эксперимента не совпадает с исходными данными запуска.'],
  ['Console ended or could not start without a verified receipt','Нет подтверждения результата. Проверьте журнал консольной программы.'],
  ['Failed to start console','Не удалось запустить консольную программу.'],
  ['Console rejected the configuration; see validation.log','Консольная программа отклонила конфигурацию. Подробности в validation.log.']
]);
const isId=id=>typeof id==='string' && /^[1-9]\d{0,19}$/.test(id) &&
  (id.length<20 || id<='18446744073709551615');
const active=()=>!$('control').hidden && !document.hidden;
const dates=new Intl.DateTimeFormat('ru-RU',{dateStyle:'short',timeStyle:'medium'});
let timer, polling, pending, sending=false, loading=false;
let followId, awaitingQueue=false, queueId='', queueRefused=false;

function setText(node,value) {
  if(node.textContent!==value) node.textContent=value;
}

// Only the dispatcher's reply is definitive. The HTTP bridge can lose contact
// after forwarding a command, including when it returns a 5xx error.
class Rejection extends Error {
  constructor(message,code) {
    super(message);
    this.code=code;
  }
}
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
    if(path==='/api/lab' && reply.status===409 && value?.ok===false && value.version===1 &&
       value.id===command.id && value.pid===command.pid && Object.keys(value).length===5 &&
       labErrors.has(value.error)) throw new Rejection(labErrors.get(value.error),value.error);
    if(path==='/api/lab' && reply.status!==200) throw Error();
    // Keep the GUI identity on a refusal. A lost edit reply has a different outcome.
    if(path==='/api/designer' && value?.ok===false && (reply.status===409 ||
       (reply.status===503 && value.error==='instance_unavailable'))) return value;
    if(reply.status===409 && value?.ok===false && typeof value.error==='string') {
      if(path==='/api/instances' && command) {
        if(Object.keys(value).length!==2 || !openErrors.has(value.error)) throw Error();
        throw new Rejection(openErrors.get(value.error),value.error);
      }
      const reason=messages.get(value.error) || designerErrors.get(value.error);
      if((command?.experiment===snapshot || command?.mode==='interactive' ||
          command?.action==='stimulate' || command?.action==='replay') &&
         (!reason || Object.keys(value).length!==2)) throw Error();
      throw new Rejection(reason || value.error,value.error);
    }
    if(!reply.ok || value?.ok!==true || (command && path!=='/api/runs' && reply.status!==200)) throw Error();
    return value;
  } finally {clearTimeout(timeout);}
}

// Window registration is read-only. Its availability never gates the run queue.
const scenarios={
  designer:'Проектировщик', 'neuron-lab':'Нейронные эксперименты',
  'structural-training':'Структурное обучение'
};
let instanceTimer, instanceRequest, lastInstances=[];

const labPhases={
  starting:'Запуск', running:'Выполняется', pausing:'Переход к паузе', paused:'Пауза',
  stopping:'Остановка', completed:'Расчёт завершён', cancelled:'Расчёт остановлен', failed:'Ошибка расчёта'
};
const milliseconds=new Intl.NumberFormat('ru-RU',{useGrouping:false,maximumFractionDigits:9});
const count32=n=>Number.isInteger(n) && n>=0 && n<=2147483647;

function validLab(lab,parentPid) {
  if(!lab || Object.keys(lab).length!==4) return false;
  const {view,project,label,run}=lab;
  if(!['catalog','project','record'].includes(view) || (view==='catalog' ? project!=='' : !uuid(project)) ||
     typeof label!=='string' || !/^[A-Za-z0-9_-]{0,64}$/.test(label)) return false;
  if(view!=='project') return label==='' && run===null;
  if(run===null) return true;
  if(!run || Object.keys(run).length!==7) return false;
  const {id,pid,phase,ticks,hz,point,points}=run;
  const live=['running','pausing','paused'].includes(phase);
  return uuid(id) && id!==project && typeof phase==='string' && Object.hasOwn(labPhases,phase) &&
    (live ? isId(pid) && pid!==parentPid : pid==='') &&
    count32(ticks) && (phase!=='starting' || ticks===0) && (phase!=='completed' || ticks>0) &&
    count32(hz) && hz>0 &&
    count32(point) && count32(points) && (points===0 ? point===0 : point>0 && point<=points);
}

function windowVisibility({visible,minimized}) {
  if(minimized) return visible ? 'свёрнуто' : 'скрыто и свёрнуто';
  return visible ? 'видно' : 'скрыто';
}

function renderLab(row,item,current) {
  const {id,pid,lab,windows}=item;
  const win=windows.find(w=>w.scenario==='neuron-lab');
  if(Object.hasOwn(item,'lab') && (!win || !validLab(lab,pid))) throw Error();
  if(!win) return;
  const panel=row.querySelector('.instanceLab');
  const field=name=>panel.querySelector('.lab'+name);
  const run=lab?.run;
  panel.hidden=false;
  panel.setAttribute('aria-label','Нейронная лаборатория, экземпляр '+id+', PID '+pid);
  Object.assign(panel.dataset,{parentId:id,parentPid:pid,current,visible:win.visible,minimized:win.minimized,
    view:lab?.view||'unavailable',project:lab?.project||'',phase:run?.phase||'idle',
    runId:run?.id||'',childPid:run?.pid||''});
  field('Window').textContent='Окно '+windowVisibility(win);
  if(!current) {
    field('Warning').hidden=false;
    field('Warning').textContent='Последние данные. Текущее состояние лаборатории не подтверждено.';
  }
  const project=lab?.view==='project' ? 'Отдельный проект'+(lab.label ? ' · '+lab.label : '') :
    lab?.view==='catalog' ? 'Каталог проектов' : lab?.view==='record' ? 'Просмотр записи' :
    'Сведения о лаборатории недоступны';
  field('Project').textContent=project;
  field('Owner').textContent='Родительский процесс · PID '+pid+
    (run?.pid ? ' · Дочерняя консоль · PID '+run.pid : '');
  if(lab?.project) {
    field('Keys').hidden=false;
    field('Opening').textContent=lab.project;
  }
  if(lab?.view!=='project') return;
  field('Phase').hidden=false;
  field('Phase').textContent=run ? labPhases[run.phase] : 'Нет текущего расчёта';
  if(!run) return;
  field('Run').parentElement.hidden=false;
  field('Run').textContent=run.id;
  field('Metrics').hidden=false;
  if(run.points) {
    field('Series').hidden=false;
    field('Point').textContent=run.point+' из '+run.points;
    field('Clock').textContent='Модельное время точки';
  }
  field('Ticks').textContent=run.ticks;
  field('Time').textContent=milliseconds.format(run.ticks*1000/run.hz)+' мс';
  field('Hz').textContent=run.hz+' Гц';
  const toggle=row.querySelector('[data-action="lab"]');
  toggle.hidden=!!run.points;
  toggle.setAttribute('aria-label','Управление консолью лаборатории, PID программы '+pid);
  labButton(row);
}

// A selected laboratory always keeps the original address. The directory
// supplies availability, never a new destination for an outstanding command.
const labOperations={labStep:'Шаг',labPause:'Пауза',labResume:'Продолжить',labCancel:'Стоп'};
const labErrors=new Map([
  ['lab_unavailable','Проверьте, что окно лаборатории активно и видно.'],
  ['project_changed','В лаборатории уже другой проект.'],
  ['run_changed','В лаборатории уже другой запуск.'],
  ['revision_conflict','Управление изменилось. Сверьте состояние.'],
  ['invalid_transition','Это действие уже недоступно.'],
  ['editor_busy','Окно занято. Завершите действие в программе.'],
  ['unsupported_model','Управление этим экспериментом недоступно.'],
  ['unavailable','Лаборатория недоступна.'],
  ['command_conflict','Номер команды уже использован.'],
  ['receipt_missing','Квитанция не найдена.']
]);
const labKey='NeuroModeler.lab.pending.v1';
let laboratory;
const labTerminal=phase=>['completed','cancelled','failed'].includes(phase);
const labAddress=({id,pid,project,runId})=>({id,pid,project,runId});
const addressed=(s,reply)=>Object.entries(s.address).every(([k,v])=>reply[k]===v);
const permitsLab=(action,phase)=>action==='labCancel' ? !labTerminal(phase) && phase!=='stopping' :
  action==='labPause' ? phase==='running' : phase==='paused';

function labButton(row) {
  const button=row.querySelector('[data-action="lab"]');
  if(button.hidden) return;
  const {instanceId,pid,current,active}=row.dataset;
  const {project,runId,visible,minimized}=row.querySelector('.instanceLab').dataset;
  const s=laboratory;
  const selected=s && addressed(s,{id:instanceId,pid,project,runId});
  button.setAttribute('aria-expanded',String(!!selected));
  button.disabled=current!=='true' || active!=='neuron-lab' || visible!=='true' || minimized!=='false' ||
    !!(s && !selected && (s.pending || s.busy || s.confirm));
}

function labItem(s) {
  if(!active() || $('instancePanel').dataset.state!=='ready') return;
  const item=lastInstances.find(x=>x.id===s.address.id && x.pid===s.address.pid);
  if(!item || item.connection!=='online' || item.switching) return;
  const {lab}=item, run=lab?.run;
  if(!run || run.points || lab.project!==s.address.project || run.id!==s.address.runId ||
     lab.label!==s.label || run.hz!==s.hz || (s.child && run.pid && s.child!==run.pid)) return;
  return item;
}

function labIssue(s) {
  const item=labItem(s);
  if(!item) return 'Связь или адрес запуска не подтверждены. Проверьте список экземпляров.';
  const win=item.windows.find(w=>w.scenario==='neuron-lab');
  if(item.active!=='neuron-lab' || !win.visible || win.minimized)
    return 'Вернитесь в окно лаборатории и разверните его для управления.';
  if(!s.fresh) return s.failure || 'Дождитесь сверки с лабораторией.';
  if(labTerminal(item.lab.run.phase) || labTerminal(s.status.phase)) return 'Этот запуск завершён.';
  if(item.lab.run.phase==='stopping' || s.status.phase==='stopping') return 'Ожидаем завершения консоли.';
  return '';
}

function validLabReply(s,r,pending=null,receipt=false) {
  if(!r || r.ok!==true || r.version!==1 || Object.keys(r).length!==15 || !addressed(s,r) ||
     !uuid(r.control) || r.hz!==s.hz || typeof r.replayed!=='boolean' ||
     (r.actor==='desktop' ? r.command!=='' : r.actor!=='portal' || !uuid(r.command)) ||
     (s.child && r.childPid && s.child!==r.childPid)) return false;
  const run={id:r.runId,pid:r.childPid,phase:r.phase,ticks:r.ticks,hz:r.hz,point:0,points:0};
  if(!validLab({view:'project',project:r.project,label:s.label,run},r.pid)) return false;
  if(!pending) return r.operation==='labStatus' && !r.replayed;
  const {body:b,before}=pending;
  if(r.actor!=='portal' || r.operation!==b.action || r.command!==b.command ||
     r.control===b.control || (receipt && !r.replayed) || r.ticks<before.ticks) return false;
  if(b.action==='labCancel') return r.phase==='stopping';
  if(b.action==='labPause') return r.phase==='paused' || r.phase==='pausing';
  return r.phase==='running' && r.ticks===before.ticks;
}

function rememberLab(s,pending) {
  s.pending=pending;
  s.checked=false;
  try {
    if(pending) sessionStorage.setItem(labKey,JSON.stringify(pending));
    else sessionStorage.removeItem(labKey);
  } catch { /* The in-memory receipt address survives while this page stays open. */ }
}

function restoreLab() {
  try {
    const pending=JSON.parse(sessionStorage.getItem(labKey));
    const {body:b,before,label}=pending;
    if(!b || Object.keys(b).length!==7 || typeof b.action!=='string' || !Object.hasOwn(labOperations,b.action) ||
       !isId(b.id) || !isId(b.pid) || !uuid(b.command) || b.control!==before.control ||
       !permitsLab(b.action,before.phase)) return;
    const s={address:labAddress(b),child:before.childPid,hz:before.hz,label,pending};
    if(validLabReply(s,before)) return s;
  } catch { /* Invalid storage can never authorize a command. */ }
}

function stopLabPoll(s) {
  clearTimeout(s.timer);
  s.read?.abort();
  s.read=null;
}

function syncLab() {
  const s=laboratory;
  if(!s) return;
  if(!labItem(s)) {
    stopLabPoll(s);
    s.fresh=false;
  }
  renderLabControl(s);
  if(labItem(s) && !s.pending && !s.busy && !s.fresh) readLab(s);
}

function renderLabControl(s) {
  for(const row of $('instances').children) labButton(row);
  const panel=$('labControl');
  panel.hidden=!s;
  if(!s) return;
  const a=s.address, r=s.status, issue=labIssue(s), b=s.pending?.body;
  if(s.confirm && (issue || s.confirm!==r?.control)) {
    s.confirm=null;
    s.note='Подтверждение отменено. Проверьте окно и состояние расчёта.';
  }
  const state=s.busy || (b ? 'unknown' : s.confirm ? 'confirm' : !s.fresh ? 'unavailable' : issue ? 'blocked' : 'ready');
  Object.assign(panel.dataset,{state,instanceId:a.id,pid:a.pid,project:a.project,runId:a.runId,
    childPid:r?.childPid||'',phase:r?.phase||'',ticks:r?.ticks??'',control:r?.control||'',
    actor:r?.actor||'',command:r?.command||'',receipt:s.proof?.command||'',pending:b?.command||''});
  setText($('labTarget'),(s.label || 'Отдельный проект')+' · NeuroModeler · ID '+a.id+' · PID '+a.pid);
  setText($('labAddress'),'NeuroModelerConsole'+(r?.childPid ? ' · PID '+r.childPid :
    !r && s.child ? ' · последний PID '+s.child : '')+' · '+s.hz+' Гц');
  setText($('labProjectId'),a.project);
  setText($('labRunId'),a.runId);
  $('labNow').hidden=!r;
  if(r) {
    setText($('labCurrent'),(s.fresh ? '' : 'Последние данные · ')+labPhases[r.phase]+' · тактов '+r.ticks+
      ' · '+milliseconds.format(r.ticks*1000/r.hz)+' мс');
    setText($('labActor'),r.actor==='desktop' ? 'Последнее действие в программе' : 'Последнее действие в портале · '+r.command);
  }
  setText($('labIssue'),issue);
  $('labClose').disabled=!!(s.pending || s.busy);
  $('labActions').hidden=!!s.confirm || !!s.pending;
  for(const action of Object.keys(labOperations)) {
    $(action).hidden=!r || !permitsLab(action,r.phase);
    $(action).disabled=!!(issue || s.busy || s.pending || s.confirm);
  }
  $('labRefresh').disabled=!!s.busy || !labItem(s);
  $('labConfirmation').hidden=!s.confirm;
  $('labBack').disabled=$('labCommit').disabled=!!s.busy || !s.confirm;
  if(s.confirm) setText($('labScope'),$('labTarget').textContent+' · '+$('labAddress').textContent+' · запуск '+a.runId);
  $('labRecovery').hidden=!s.pending || s.busy==='writing';
  $('labReceipt').disabled=!!s.busy;
  $('labRelease').hidden=!s.checked || !!s.busy;
  const waiting={checking:'Сверяем адрес и состояние…',writing:'Передаём команду…',reading:'Читаем квитанцию…'};
  setText($('labNote'),waiting[s.busy] || (b ? 'Исход команды «'+labOperations[b.action]+'» неизвестен. Повторной отправки не будет.' : s.note||''));
  $('labProof').hidden=!(s.pending || s.proof);
  if(b) setText($('labProof'),'Команда '+b.command+(s.checked ? ' · Квитанция не подтверждена.' : ''));
  else if(s.proof) setText($('labProof'),'Приём команды «'+labOperations[s.proof.operation]+'» подтверждён'+
    (s.proof.replayed ? ' по квитанции' : '')+' · '+s.proof.command+' · тактов при приёме '+s.proof.ticks+'.');
}

async function readLab(s,preflight=false) {
  if(s!==laboratory || s.read || s.pending || (s.busy && !preflight) || !labItem(s)) return false;
  clearTimeout(s.timer);
  const c=s.read=new AbortController();
  try {
    const reply=await request('/api/lab',{action:'labStatus',...s.address},c);
    if(s.read!==c || s!==laboratory) return false;
    const run=labItem(s)?.lab.run, prev=s.status, proof=s.proof;
    if(!run || !validLabReply(s,reply) || reply.ticks<run.ticks ||
       (run.pid && reply.childPid && run.pid!==reply.childPid) ||
       (labTerminal(run.phase) && run.phase!==reply.phase) ||
       // A phase change may advance control again, but the revision consumed
       // by an acknowledged action is never current, even at the same tick.
       reply.control===s.spent || (proof && (reply.ticks<proof.ticks ||
        (reply.control===proof.control && (reply.actor!==proof.actor || reply.command!==proof.command)))) ||
       (prev && (reply.ticks<prev.ticks || (labTerminal(prev.phase) && reply.phase!==prev.phase) ||
        (prev.control===reply.control && (prev.actor!==reply.actor || prev.command!==reply.command)))))
      throw Error();
    s.child ||= reply.childPid;
    s.status=reply;
    s.fresh=true;
    s.failure='';
    return true;
  } catch(error) {
    if(s.read===c) {
      s.fresh=false;
      s.failure=error instanceof Rejection ? error.message : 'Ответ лаборатории не подтверждён.';
    }
    return false;
  } finally {
    if(s.read===c && s===laboratory) {
      s.read=null;
      renderLabControl(s);
      if(!preflight && labItem(s) && !(s.fresh && labTerminal(s.status.phase)))
        s.timer=setTimeout(()=>readLab(s),s.fresh && s.status.phase!=='paused' ? 350 : 1500);
    }
  }
}

async function submitLab(s,receipt=false) {
  const p=s.pending;
  const body=receipt ? {...p.body,action:'labReceipt',operation:p.body.action} : p.body;
  s.busy=receipt ? 'reading' : 'writing';
  s.fresh=false;
  s.note='';
  renderLabControl(s);
  try {
    const reply=await request('/api/lab',body);
    if(!validLabReply(s,reply,p,receipt)) throw Error();
    s.spent=p.body.control;
    s.proof=reply;
    rememberLab(s,null);
  } catch(error) {
    if(receipt) s.checked=true;
    else if(error instanceof Rejection && error.code!=='receipt_missing') {
      s.note='Команда отклонена. '+error.message;
      rememberLab(s,null);
    }
  } finally {
    s.busy='';
    renderLabControl(s);
    // The acknowledgement describes acceptance, not the current clock.
    if(!s.pending) readLab(s);
    if(active() && document.activeElement===document.body) $('labNote').focus({preventScroll:true});
  }
}

async function actLab(action,confirmed=false) {
  const s=laboratory;
  if(!s || s.busy || s.pending || labIssue(s) || !permitsLab(action,s.status.phase)) return;
  if(action==='labCancel' && !confirmed) {
    s.confirm=s.status.control;
    renderLabControl(s);
    $('labConfirmTitle').focus();
    return;
  }
  if(confirmed ? s.confirm!==s.status.control : s.confirm) return;
  const control=s.status.control;
  stopLabPoll(s);
  s.busy='checking';
  renderLabControl(s);
  // A mode change or a new operation in Qt invalidates the user's choice.
  if(confirmed) await pollInstances();
  if(!await readLab(s,true) || labIssue(s) || s.status.control!==control ||
     !permitsLab(action,s.status.phase) || (confirmed && s.confirm!==control)) {
    s.busy='';
    s.confirm=null;
    s.note='Команда не отправлена. Сверьте адрес и состояние расчёта.';
    renderLabControl(s);
    if(labItem(s)) s.timer=setTimeout(()=>readLab(s),750);
    return;
  }
  const body={action,...s.address,control,command:crypto.randomUUID()};
  s.confirm=null;
  s.proof=null;
  rememberLab(s,{body,before:s.status,label:s.label});
  await submitLab(s);
}

function bindLab() {
  laboratory=restoreLab();
  renderLabControl(laboratory);
  $('instances').addEventListener('click',event=>{
    const button=event.target.closest('button[data-action="lab"]');
    if(!button || button.disabled || button.hidden) return;
    const row=button.closest('li'), {instanceId:id,pid}=row.dataset;
    const {project,runId}=row.querySelector('.instanceLab').dataset;
    const address={id,pid,project,runId};
    if(!laboratory || !addressed(laboratory,address)) {
      if(laboratory) stopLabPoll(laboratory);
      const item=lastInstances.find(x=>x.id===id && x.pid===pid);
      if(!item?.lab?.run) return;
      const s={address,label:item.lab.label,child:item.lab.run.pid,hz:item.lab.run.hz};
      if(!labItem(s)) return;
      laboratory=s;
      syncLab();
    }
    $('labControlTitle').focus({preventScroll:true});
    $('labControl').scrollIntoView({block:'nearest'});
  });
  for(const action of Object.keys(labOperations)) $(action).onclick=()=>actLab(action);
  $('labRefresh').onclick=()=>readLab(laboratory);
  $('labCommit').onclick=()=>actLab('labCancel',true);
  $('labBack').onclick=()=>{
    laboratory.confirm=null;
    renderLabControl(laboratory);
    $('labCancel').focus();
  };
  $('labConfirmation').onkeydown=event=>{if(event.key==='Escape') $('labBack').click();};
  $('labReceipt').onclick=()=>{
    const s=laboratory;
    if(s?.pending && !s.busy) submitLab(s,true);
  };
  $('labRelease').onclick=()=>{
    const s=laboratory;
    if(!s?.pending || s.busy || !s.checked) return;
    rememberLab(s,null);
    s.note='Сверка завершена без подтверждения. Исход команды неизвестен.';
    syncLab();
    $('labControlTitle').focus();
  };
  $('labClose').onclick=()=>{
    if(!laboratory || laboratory.busy || laboratory.pending) return;
    stopLabPoll(laboratory);
    const button=$('instances').querySelector('[data-action="lab"][aria-expanded="true"]');
    laboratory=null;
    renderLabControl(null);
    (button && !button.disabled ? button : $('instanceTitle')).focus();
  };
}

function designerButton(row) {
  const {instanceId,pid,active,current}=row.dataset;
  const button=row.querySelector('button[data-action="inspect"]');
  const selected=designer?.id===instanceId && designer.pid===pid;
  button.hidden=active!=='designer';
  button.disabled=button.hidden || current!=='true' || row.querySelector('.instanceProject').dataset.open!=='true' ||
    !!(designer && !selected && (designer.draft || designer.writing || storageLocked(designer) || runLocked(designer)));
  button.setAttribute('aria-expanded',String(selected));
}

// Never issue a personal request from discovery, status polling or retries.
let practiceSession;
function eligibleForPractice(item,source=item?.active) {
  return !!item && item.active===source && item.connection==='online' && !item.switching &&
    (source==='neuron-lab' ? !!item.lab : ['designer','structural-training'].includes(source) && item.project.open) &&
    item.windows.some(w=>w.scenario===source && w.visible && !w.minimized);
}
function practiceButton(row,item) {
  if(!$('nativePractice') || !['neuron-lab','designer','structural-training'].includes(item.active)) return;
  const button=document.createElement('button');
  button.type='button';
  button.className='quiet';
  button.dataset.action='practice';
  button.dataset.source=item.active;
  button.setAttribute('aria-controls','nativePractice');
  button.setAttribute('aria-label','Показать подтверждения практики, PID программы '+item.pid);
  button.textContent='Показать подтверждения';
  button.disabled=!eligibleForPractice(item);
  row.append(button);
}
function currentPractice(s) {
  if(!s || s!==practiceSession || !active() || $('instancePanel').dataset.state!=='ready') return false;
  return eligibleForPractice(lastInstances.find(item=>item.id===s.id && item.pid===s.pid),s.source);
}
function hidePractice(returnFocus=false) {
  const s=practiceSession;
  if(!s) return;
  practiceSession=null;
  s.request?.abort();
  s.panel.hidden=true;
  s.list.replaceChildren();
  s.note.textContent=s.owner.textContent='';
  s.save.hidden=true;
  if(returnFocus) [...$('instances').children].find(row=>
    row.dataset.instanceId===s.id && row.dataset.pid===s.pid)?.querySelector('[data-action="practice"]')?.focus();
}
function syncPractice() {
  if(practiceSession && !currentPractice(practiceSession)) hidePractice();
}
async function loadPractice(s,confirm) {
  if(!currentPractice(s) || s.request) return;
  const c=s.request=new AbortController();
  s.save.disabled=true;
  s.note.textContent=confirm?'Проверяем, что записи не изменились…':'Запрашиваем подтверждения у выбранного окна…';
  try {
    // Relates one reply to one request. It cannot prove who used the program.
    const nonce=crypto.randomUUID();
    const designer=s.source==='designer';
    const action=designer?'designerEvidence':s.source==='structural-training'?'trainingEvidence':'labEvidence';
    const [reply,course]=await Promise.all([
      request(designer?'/api/designer':'/api/lab',{action,id:s.id,pid:s.pid,nonce},c),
      import('./course.js')
    ]);
    if(!currentPractice(s)) return;
    if(Object.keys(reply).length!==7 || reply.ok!==true || reply.version!==1 || reply.operation!==action ||
       reply.id!==s.id || reply.pid!==s.pid || reply.nonce!==nonce || !Array.isArray(reply.evidence)) throw Error();
    if(confirm) {
      const count=s.practiceReview.save(reply.evidence);
      s.practiceReview=null;
      s.list.replaceChildren();
      s.save.hidden=true;
      s.note.textContent='В личный журнал добавлено записей — '+count+'.';
      s.note.focus({preventScroll:true});
      return;
    }
    const practiceReview=s.practiceReview=course.previewWindow(reply.evidence,s.source);
    for(const entry of practiceReview.lines) {
      const li=document.createElement('li');
      li.dataset.topic=entry.topic;
      li.dataset.fresh=entry.fresh;
      const title=document.createElement('strong');
      title.textContent='Тема '+entry.topic+' · '+entry.when+(entry.fresh?'':' · уже в журнале');
      li.append(title,document.createElement('br'),entry.description);
      s.list.append(li);
    }
    s.note.textContent=!practiceReview.lines.length ? 'В этом окне пока нет подтверждённых действий.' :
      practiceReview.added ? 'Можно добавить в личный журнал — '+practiceReview.added+'.' : 'Все записи уже есть в личном журнале.';
    s.save.hidden=!practiceReview.added;
    s.save.disabled=!practiceReview.added;
  } catch(error) {
    if(s!==practiceSession) return;
    s.practiceReview=null;
    s.list.replaceChildren();
    s.save.hidden=true;
    s.note.textContent=error instanceof Rejection ? error.message :
      confirm ? 'Журнал не изменён. Проверьте доступность хранилища и заново запросите записи из окна.' :
      'Не удалось получить подтверждения. Убедитесь, что окно открыто, программа поддерживает передачу и доступен личный журнал.';
    s.note.focus({preventScroll:true});
  } finally {s.request=null;}
}
function bindPractice() {
  if(!$('courseNotice') || !$('labControl')) return;
  const create=(tag,id,text='')=>{
    const node=document.createElement(tag);node.id=id;node.textContent=text;return node;
  };
  const panel=create('section','nativePractice');
  panel.className='panel';
  panel.setAttribute('aria-labelledby','nativePracticeTitle');
  panel.hidden=true;
  const title=create('h3','nativePracticeTitle','Подтверждения из окна программы');
  title.tabIndex=-1;
  const owner=create('p','nativePracticeOwner');
  const help=create('p','nativePracticeHint',
    'Окно передаёт проверенные действия текущего сеанса без имён и путей. Записи появятся только в личном журнале этого браузера для текущего адреса портала. Они не удостоверяют личность.');
  const note=create('p','nativePracticeNote');
  note.setAttribute('role','status');
  note.tabIndex=-1;
  const list=create('ol','nativeEvidenceRows');
  const save=create('button','nativeImport','Добавить в личный журнал');
  const close=create('button','nativeCancel','Закрыть');
  const course=create('a','nativeCourseLink','Открыть курс');
  course.href='#course';
  save.type=close.type='button';
  save.className='primary';close.className='quiet';
  const actions=create('div','nativePracticeActions');
  actions.className='storageButtons';
  actions.append(save,close,course);
  panel.append(title,owner,help,note,list,actions);
  $('labControl').before(panel);
  $('instances').addEventListener('click',event=>{
    const button=event.target.closest('button[data-action="practice"]');
    if(!event.isTrusted || !button || button.hidden || button.disabled) return;
    hidePractice();
    const {instanceId:id,pid}=button.closest('li').dataset;
    const source=button.dataset.source;
    const s=practiceSession={id,pid,source,panel,owner,note,list,save};
    if(!currentPractice(s)) return hidePractice();
    panel.hidden=false;
    save.hidden=true;
    owner.textContent='Экземпляр '+id+' · PID '+pid+' · '+scenarios[source];
    title.focus();
    loadPractice(s,false);
  });
  save.addEventListener('click',event=>{
    if(event.isTrusted && !save.disabled && !save.hidden && practiceSession?.practiceReview)
      loadPractice(practiceSession,true);
  });
  close.addEventListener('click',()=>hidePractice(true));
  panel.addEventListener('keydown',event=>{if(event.key==='Escape') hidePractice(true);});
  window.addEventListener('nm-course-clear',()=>hidePractice());
  window.addEventListener('storage',event=>{
    if((event.key===null || event.key==='NeuroModeler.course.v1') && !event.newValue) hidePractice();
  });
  window.addEventListener('pagehide',()=>hidePractice());
}

function instanceRow(item) {
  const {id,pid,connection,active,switching,windows,project}=item;
  if(Object.keys(item).length!==(Object.hasOwn(item,'lab') ? 8 : 7) ||
     !isId(id) || !isId(pid) || !['online','checking','disconnected'].includes(connection) ||
     typeof active!=='string' || !Object.hasOwn(scenarios,active) || typeof switching!=='boolean' ||
     !Array.isArray(windows) || !windows.some(w=>w.scenario===active) ||
     new Set(windows.map(w=>w.scenario)).size!==windows.length ||
     Object.keys(project).length!==3 || typeof project.open!=='boolean' || typeof project.label!=='string' ||
     project.label.length>100 || /[\\/:\p{Cc}\p{Cf}]/u.test(project.label) || ['.','..'].includes(project.label) ||
     !count32(project.channels) || (!project.open && (project.label || project.channels))) throw Error();
  const row=$('instanceRow').content.firstElementChild.cloneNode(true);
  const current=connection==='online' && !switching;
  Object.assign(row.dataset,{instanceId:id,pid,connection,active,switching,current});
  const status=connection==='disconnected' ? 'Нет связи' : connection==='checking' ? 'Проверяем связь' :
    switching ? 'Смена режима' : 'На связи';
  row.querySelector('.instanceStatus').textContent=current ? status : status+' · данные не подтверждены';
  row.querySelector('.instanceId').textContent='ID '+id;
  row.querySelector('.instancePid').textContent='PID '+pid;

  const list=row.querySelector('.instanceWindows');
  for(const win of windows) {
    const {scenario,visible,minimized}=win;
    if(Object.keys(win).length!==3 || typeof scenario!=='string' ||
       !Object.hasOwn(scenarios,scenario) || typeof visible!=='boolean' || typeof minimized!=='boolean')
      throw Error();
    const entry=document.createElement('li');
    const selected=scenario===active;
    Object.assign(entry.dataset,{scenario,active:selected,visible,minimized});
    const name=document.createElement('span');
    name.textContent=scenarios[scenario];
    const state=document.createElement('span');
    state.textContent=(selected ? 'режим выбран · ' : '')+'окно '+windowVisibility(win);
    entry.append(name,state);
    if(selected) list.prepend(entry);
    else list.append(entry);
  }
  row.querySelector('.instanceProject').dataset.open=project.open;
  row.querySelector('.projectLabel').textContent=project.open ? (project.label.trim() || 'Без названия') : 'Не открыт';
  if(project.open) row.querySelector('.projectChannels').textContent='Число каналов — '+project.channels;
  row.querySelector('button').setAttribute('aria-label','Параметры Проектировщика, PID '+pid);
  renderLab(row,item,current);
  practiceButton(row,item);
  designerButton(row);
  return row;
}

function showInstances(state,note,rows=[]) {
  $('instancePanel').dataset.state=state;
  setText($('instanceNote'),note);
  const list=$('instances');
  // Keep the text selection and accessibility tree stable between unchanged polls.
  list.hidden=!rows.length;
  if(rows.length!==list.children.length || rows.some((row,i)=>!row.isEqualNode(list.children[i]))) {
    const focused=document.activeElement.closest('#instances > li')?.dataset;
    const action=document.activeElement.dataset.action;
    list.replaceChildren(...rows);
    if(focused) rows.find(row=>row.dataset.instanceId===focused.instanceId && row.dataset.pid===focused.pid)
      ?.querySelector(action==='lab' ? '[data-action="lab"]' :
                      action==='practice' ? '[data-action="practice"]' : '[data-action="inspect"]')?.focus({preventScroll:true});
  }
  renderOpening();
  syncLab();
  syncPractice();
}

async function pollInstances() {
  clearTimeout(instanceTimer);
  instanceRequest?.abort();
  instanceRequest=null;
  if(!active()) return;
  const controller=instanceRequest=new AbortController();
  try {
    const reply=await request('/api/instances',null,controller);
    if(controller!==instanceRequest) return;
    const {instances}=reply;
    if(Object.keys(reply).length!==2 || !Array.isArray(instances) || instances.length>128 ||
       new Set(instances.map(item=>item.id)).size!==instances.length) throw Error();
    const rows=instances.map(instanceRow);
    lastInstances=instances;
    if(instances.length) {
      showInstances('ready','Проектировщик и «Структурное обучение» используют общий проект. В режиме «Нейронные эксперименты» лаборатория открывает отдельный проект.',rows);
    } else {
      showInstances('empty','Зарегистрированных экземпляров с графическим интерфейсом пока нет.');
    }
  } catch {
    if(controller===instanceRequest) {
      // Retain only validated rows and disable all controls until a fresh list arrives.
      const stale=lastInstances.map(item=>instanceRow({...item,connection:'disconnected'}));
      showInstances('offline','Сведения об окнах недоступны. Повторяем запрос автоматически.',stale);
    }
  } finally {
    if(controller===instanceRequest) {
      instanceRequest=null;
      if(active()) {
        instanceTimer=setTimeout(pollInstances,2000);
        if(designer) inspectDesigner(designer);
      }
    }
  }
}

// Opening a GUI is separate from submitting a calculation. The browser only
// sends a command UUID. Neither project paths nor executables cross this API.
const openKey='NeuroModeler.openFig5.v1';
const openErrors=new Map([
  ['gui_disabled','Диспетчер не настроен для открытия новых окон NeuroModeler.'],
  ['invalid_source','Не удалось проверить исходные файлы Fig5.'],
  ['open_failed','Не удалось запустить Проектировщик. Проверьте установку NeuroModeler.'],
  ['open_missing','Диспетчер не нашёл эту команду в текущей рабочей области.'],
  ['storage_failed','Не удалось подготовить копию или прочитать запись об открытии. Проверьте рабочую папку.'],
  ['open_limit','Достигнуто ограничение на открытие копий. Проверьте уже открытые окна.'],
  ['open_unavailable','Сведения об открытии временно недоступны.']
]);
const openings=new Map();
let opening, openConfirm, openTimer, openBusy=false;

function saveOpenings() {
  // A restored address is only a pin for comparison. Never trust a cached
  // "ready" or a cached permission to repeat a command.
  const history=Array.from(openings.values(),({command,id,pid,known})=>({command,id,pid,known}));
  try {
    sessionStorage.setItem(openKey,JSON.stringify({selected:opening.command,history}));
  } catch { /* The current tab still has the command until reload. */ }
}

function restoreOpenings() {
  try {
    const data=JSON.parse(sessionStorage.getItem(openKey));
    if(!uuid(data?.selected) || !Array.isArray(data.history) || data.history.length>20) return;
    for(const entry of data.history) {
      if(!uuid(entry?.command) || typeof entry.known!=='boolean') continue;
      const {command,id,pid,known}=entry;
      if((id!==undefined || pid!==undefined) && !(known && isId(id) && isId(pid))) continue;
      openings.set(command,{command,id,pid,known,phase:'checking'});
    }
    opening=openings.get(data.selected);
  } catch { /* Invalid history cannot authorize opening a window. */ }
}

function openedButton(s) {
  const row=designerRow(s);
  if(row?.dataset.current!=='true' || row.dataset.active!=='designer' ||
     row.querySelector('.instanceProject').dataset.open!=='true') return;
  return row.querySelector('[data-action="inspect"]');
}

function openingNote(s) {
  if(s.phase==='ready') {
    const button=openedButton(s);
    const address='ID '+s.id+' · PID '+s.pid+'.';
    if(!button) return 'Последнее подтверждение · '+address+' Ждём доступного окна в списке экземпляров.';
    return 'Копия открыта · '+address+(button.disabled ?
      ' Завершите правку или подтверждение в выбранном проекте перед переходом.' : '');
  }
  if(s.phase==='starting') return 'Проектировщик запускается. Ожидаем подтверждения открытия копии…';
  if(s.phase==='checking') return 'Сверяем команду с диспетчером…';
  if(s.phase==='sending') return 'Передаём команду открытия…';
  if(s.phase==='missing') return openErrors.get('open_missing')+(s.known ?
    ' Ранее был получен ответ. Проверьте рабочую область и список окон.' :
    ' Проверьте рабочую область перед повтором.');
  if(s.phase==='unconfirmed') return 'Открытие копии сейчас не подтверждено. Проверьте список окон и сверьте состояние ещё раз.';
  if(s.phase==='rejected') return openErrors.get(s.error);
  if(s.error==='storage_failed') return 'Не удалось прочитать запись об открытии. Исход команды неизвестен. Сверьте состояние ещё раз.';
  return 'Исход команды неизвестен. Сверьте состояние. Браузер не откроет ещё одно окно автоматически.';
}

function renderOpening() {
  const s=opening, phase=s?.phase||'idle';
  const panel=$('openPanel');
  Object.assign(panel.dataset,{phase,command:s?.command||'',instanceId:phase==='ready' ? s.id : '',
    pid:phase==='ready' ? s.pid : '',busy:openBusy});
  $('openConfirmation').hidden=!openConfirm;
  $('openNew').hidden=!!openConfirm;
  $('openNew').disabled=openBusy || phase==='starting' || phase==='checking' || phase==='unknown' ||
    (phase==='missing' && !s.known);
  $('openCommit').disabled=openBusy || !openConfirm;
  $('openDetails').hidden=!s || !!openConfirm;
  if(!s || openConfirm) return;
  const history=$('openHistory');
  $('openHistoryLabel').hidden=openings.size<2;
  history.disabled=openBusy;
  let i=0;
  for(const entry of openings.values()) {
    const label='№'+(++i)+' · '+(entry.pid ? 'PID '+entry.pid : entry.command.slice(0,8));
    const option=history.options[i-1];
    if(!option) history.add(new Option(label,entry.command));
    else if(option.value!==entry.command || option.text!==label) {
      option.text=label;
      option.value=entry.command;
    }
  }
  if(history.value!==s.command) history.value=s.command;
  setText($('openCommand'),s.command);
  setText($('openNote'),openingNote(s));
  $('openCheck').disabled=openBusy;
  $('openChoose').hidden=phase!=='ready';
  $('openChoose').disabled=openBusy || phase!=='ready' || openedButton(s)?.disabled!==false;
  $('openRetry').hidden=phase!=='missing' || s.known;
  $('openRetry').disabled=openBusy;
}

async function checkOpening(send=false,choose=false) {
  const s=opening, previous=designer;
  if(!s || openBusy || openConfirm || !active()) return;
  clearTimeout(openTimer);
  openBusy=true;
  const action=send ? 'openFig5' : 'openStatus';
  s.error='';
  if(send) s.phase='sending';
  else if(!choose && s.phase!=='starting') s.phase='checking';
  renderOpening();
  try {
    const reply=await request('/api/instances',{action,command:s.command});
    const ready=reply.phase==='ready';
    if(reply.command!==s.command || !['starting','unconfirmed','ready'].includes(reply.phase) ||
       Object.keys(reply).length!==(ready ? 5 : 3) ||
       (ready && (!isId(reply.id) || !isId(reply.pid) || (s.id && (reply.id!==s.id || reply.pid!==s.pid)) ||
         [...openings.values()].some(other=>other!==s && other.id===reply.id))))
      throw Error();
    s.known=true;
    s.phase=reply.phase;
    if(ready) {
      s.id=reply.id;
      s.pid=reply.pid;
      // Selection requires a fresh status and the matching live row. A
      // delayed reply must never steal a selection made during the request.
      if(choose && active() && designer===previous) {
        const button=openedButton(s);
        if(button && !button.disabled) button.click();
      }
      if(!openedButton(s)) pollInstances();
    }
  } catch(error) {
    if(error instanceof Rejection) {
      s.error=error.code;
      // The window may already be open even if its status file cannot be read.
      if(!send && (s.error==='storage_failed' || s.error==='open_unavailable')) s.phase='unknown';
      else if(!send && s.error==='open_missing') s.phase='missing';
      else s.phase='rejected';
      if(send) s.known=true;
    } else s.phase='unknown';
  } finally {
    openBusy=false;
    saveOpenings();
    renderOpening();
    // Only read-only status checks may run automatically, including after
    // a timeout, a lost reply or a page reload.
    if(active() && (s.phase==='starting' || (send && s.phase==='unknown')))
      openTimer=setTimeout(()=>checkOpening(),s.phase==='starting' ? 850 : 2000);
  }
}

function bindOpening() {
  restoreOpenings();
  renderOpening();
  const confirm=retry=>{
    if(openBusy || openConfirm || (retry && (opening?.phase!=='missing' || opening.known))) return;
    openConfirm=retry ? opening.command : crypto.randomUUID();
    setText($('openConfirmTitle'),retry ? 'Повторить команду '+openConfirm+'?' : 'Открыть новый Проектировщик с копией Fig5?');
    setText($('openScope'),(retry ? 'Используется прежний номер команды. ' :
      opening ? 'Это новая команда. Ранее открытые окна останутся открытыми. ' : '')+
      'Диспетчер создаст отдельную папку с копией исходного Fig5. Амплитуда — 1. Правки из других окон в неё не переносятся.');
    setText($('openCommit'),retry ? 'Повторить команду' : 'Открыть в новом окне');
    renderOpening();
    $('openConfirmTitle').focus({preventScroll:true});
    $('openConfirmation').scrollIntoView({block:'nearest'});
  };
  $('openNew').onclick=()=>confirm(false);
  $('openRetry').onclick=()=>confirm(true);
  $('openBack').onclick=()=>{
    const retry=opening?.command===openConfirm;
    openConfirm=null;
    renderOpening();
    $(retry ? 'openRetry' : 'openNew').focus();
  };
  $('openConfirmation').onkeydown=event=>{
    if(event.key==='Escape') $('openBack').click();
  };
  $('openCommit').onclick=()=>{
    if(!openConfirm || openBusy) return;
    opening={command:openConfirm,phase:'sending',known:false};
    openings.set(openConfirm,opening);
    if(openings.size>20) openings.delete(openings.keys().next().value);
    openConfirm=null;
    saveOpenings();
    checkOpening(true);
    $('openNote').focus({preventScroll:true});
  };
  $('openHistory').onchange=event=>{
    if(openBusy || openConfirm || !openings.has(event.target.value)) return;
    opening=openings.get(event.target.value);
    saveOpenings();
    checkOpening();
  };
  $('openCheck').onclick=()=>checkOpening();
  $('openChoose').onclick=()=>checkOpening(false,true);
}

// The list is replaced during discovery. Keep the edit target and the unsent
// input outside it, bound to process, project and channel identities.
let designer;
const uuid=value=>typeof value==='string' && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(value) &&
  value!=='00000000-0000-0000-0000-000000000000';
const decimal=value=>String(value).replace('.',',');
const designerErrors=new Map([
  ['project_changed','В Проектировщике сменился проект.'],
  ['channel_changed','Выбранный канал больше недоступен.'],
  ['editor_busy','Завершите ввод в Проектировщике.'],
  ['calculation_active','Идёт расчёт. Для управления экспериментом Fig5 выберите «В окне Проектировщика».'],
  ['no_project','Откройте проект в Проектировщике.'],
  ['designer_unavailable','Перейдите в режим «Проектировщик».'],
  ['property_unavailable','В этом канале амплитуда генератора недоступна.'],
  ['command_conflict','Проектировщик отклонил повторный идентификатор команды.'],
  ['instance_unavailable','Нет связи с выбранным экземпляром.'],
  ['too_many_channels','Редактор поддерживает проекты до 128 каналов.'],
  ['unavailable','Не удалось получить параметры Проектировщика.']
]);

function decimalInput(field) {
  const text=field.value.trim().replace(',','.');
  if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(text)) return null;
  const number=Number(text);
  if(!Number.isFinite(number) || (number===0 && /[1-9]/.test(text.split(/[eE]/)[0]))) return null;
  return number;
}
const designerValue=()=>decimalInput($('designerValue'));

function designerRow(s) {
  return [...$('instances').children].find(row=>row.dataset.instanceId===s.id && row.dataset.pid===s.pid);
}

function designerMessage(s,current,value) {
  if(applicationActive(s)) return 'В Проектировщике идёт эксперимент. Параметры можно менять после завершения или остановки.';
  if(s.writing) return 'Ждём подтверждения от Проектировщика…';
  if(s.checking) return 'Получаем параметры выбранного проекта…';
  if(s.lost) return designerErrors.get(s.error)+(s.draft ?
    ' Скопируйте нужное значение и сбросьте ввод перед выбором проекта.' :
    ' Закройте параметры и выберите проект заново.');
  if(s.gate==='unknown') return s.replayed ?
    'Получено прежнее подтверждение. Обновите данные и проверьте текущее значение.' :
    'Результат изменения неизвестен. Обновите данные и сравните значения. Автоматического повтора не будет.';
  if(s.error) return designerErrors.get(s.error)+' Обновите данные для проверки.';
  if(s.gate==='conflict') return 'Проект изменился. Нажмите «Обновить» и сверьте значения.'+
    (s.draft ? ' Введённый текст останется в поле.' : '');
  if(!s.view) return 'Получаем параметры выбранного проекта…';
  if(!current) return 'В проекте нет каналов.';
  if(current.amplitude===null) return designerErrors.get('property_unavailable');
  if(s.draft && value===null) return 'Введите конечное число. Дробную часть можно отделить запятой или точкой.';
  if(s.draft && value===current.amplitude) return 'В этом канале уже установлено такое значение.';
  if(s.notice) return s.notice;
  if(s.draft) return 'Для смены канала или проекта примените правку или сбросьте ввод.';
  return '';
}

function renderDesigner() {
  const s=designer, panel=$('designerPanel');
  renderApplication(s);
  renderDesignerRun(s);
  renderStorage(s);
  const current=s.view?.channels.find(c=>c.channel===s.channel);
  const amplitude=current?.amplitude, value=designerValue();
  const unavailable=!!s.error || amplitude==null;
  const state=s.writing ? 'editing' : s.lost ? 'unavailable' : s.gate ||
    (s.error ? 'unavailable' : !s.view ? 'loading' : unavailable ? 'unavailable' :
      s.draft ? 'editing' : s.applied ? 'applied' : 'ready');
  Object.assign(panel.dataset,{state,instanceId:s.id,pid:s.pid,project:s.view?.project||'',
    revision:s.view?.revision||'',channel:s.channel||'',dirty:s.view?.dirty??''});
  setText($('designerProject'),s.view ? (s.view.label.trim() || 'Без названия') : 'Проект');
  setText($('designerInstance'),'ID '+s.id+' · PID '+s.pid);
  setText($('designerDirty'),s.error || s.stale || !s.view ? '' : s.view.dirty ?
    'В проекте есть несохранённые изменения' : 'Несохранённых изменений нет');
  setText($('designerReadingLabel'),s.error || s.stale ? 'Последнее значение' : 'Текущее значение');
  setText($('designerCurrent'),amplitude==null ? '—' : decimal(amplitude));
  $('designerCurrent').dataset.value=amplitude??'';

  const select=$('designerChannel'), input=$('designerValue'), channels=s.view?.channels||[];
  if(select.length!==channels.length || channels.some((c,i)=>select.options[i].value!==c.channel))
    select.replaceChildren(...channels.map(c=>new Option('Канал '+c.index,c.channel)));
  if(select.value!==s.channel) select.value=s.channel||'';
  const busy=s.writing || s.checking || storageLocked(s) || runLocked(s) || applicationBusy(s);
  select.disabled=busy || s.draft || !!s.error || !current;
  input.disabled=!s.view || (unavailable && !s.draft);
  input.readOnly=busy || unavailable;
  input.setAttribute('aria-invalid',String(s.draft && value===null));
  $('designerApply').disabled=busy || unavailable || s.stale || !!s.gate || value===null || value===amplitude;
  $('designerClose').disabled=s.writing || s.draft || storageLocked(s) || runLocked(s);
  $('designerReset').disabled=busy || !s.draft;
  $('designerRefresh').disabled=busy || s.lost;
  setText($('designerNote'),designerMessage(s,current,value));
  for(const row of $('instances').children) designerButton(row);
  renderOpening();
}

function validChannels(channels) {
  return Array.isArray(channels) && channels.length<=128 &&
    channels.every((c,i)=>uuid(c?.channel) && c.index===i &&
      (c.amplitude===null || Number.isFinite(c.amplitude)) && Object.keys(c).length===3) &&
    new Set(channels.map(c=>c.channel)).size===channels.length;
}

function checkDesignerReply(s,reply,edit) {
  if(reply.ok===false && reply.error==='instance_unavailable') return 'instance_unavailable';
  if(reply.id!==s.id || reply.pid!==s.pid || reply.version!==1) throw Error();
  if(!reply.ok) {
    if(reply.error==='revision_conflict' || designerErrors.has(reply.error)) return reply.error;
    throw Error();
  }
  const {channels,project,revision,label,dirty}=reply;
  if(!uuid(project) || !uuid(revision) || typeof label!=='string' || label.length>100 ||
     /[\\/:]/.test(label) || typeof dirty!=='boolean' || !validChannels(channels)) throw Error();
  const selected=channels.find(c=>c.channel===s.channel);
  if(edit && (reply.command!==edit.command || typeof reply.replayed!=='boolean' ||
      reply.project!==edit.project || reply.applied!==edit.value || reply.applied!==selected?.amplitude)) throw Error();
  if(s.view && project!==s.view.project) return 'project_changed';
  if(s.channel && !selected) return 'channel_changed';
}

function designerFailure(s,error) {
  if(error==='revision_conflict') {
    s.gate='conflict';
  } else {
    s.error=error;
    s.lost=error==='project_changed' || error==='channel_changed';
  }
  s.notice='';
  s.applied=false;
}

async function inspectDesigner(s,manual=false) {
  if(s.writing || s.lost || storageSending(s) || (!manual && s.read) ||
     s.app?.writing || applicationActive(s)) return;
  s.read?.abort();
  const controller=s.read=new AbortController();
  s.checking=manual;
  if(manual) renderDesigner();
  try {
    const row=designerRow(s);
    if(row?.dataset.current!=='true') return designerFailure(s,'instance_unavailable');
    if(row.dataset.active!=='designer') return designerFailure(s,'designer_unavailable');
    if(row.querySelector('.instanceProject').dataset.open!=='true') return designerFailure(s,'no_project');
    const reply=await request('/api/designer',{action:'inspect',id:s.id},controller);
    if(s!==designer || s.read!==controller) return;
    const failure=checkDesignerReply(s,reply);
    if(failure) return designerFailure(s,failure);
    const changed=s.view && reply.revision!==s.view.revision;
    if(manual) {
      s.gate='';
      s.replayed=false;
      s.notice=s.draft ? 'Ввод сохранён. Сверьте его с текущим значением перед применением.' : '';
    } else if(changed) {
      if(s.draft && !s.gate) s.gate='conflict';
      s.notice='';
    }
    if(changed) s.applied=false;
    if(!s.channel) s.channel=reply.channels[0]?.channel;
    s.view=reply;
    s.stale=false;
    s.error='';
  } catch {
    if(s===designer && s.read===controller) designerFailure(s,'unavailable');
  } finally {
    if(s===designer && s.read===controller) {
      s.read=null;
      s.checking=false;
      renderDesigner();
    }
  }
}

async function applyDesigner() {
  const s=designer, value=designerValue();
  if(!s || !s.draft || value===null || $('designerApply').disabled) return;
  const command={action:'edit',id:s.id,command:crypto.randomUUID(),project:s.view.project,
    revision:s.view.revision,channel:s.channel,component:'PGenerator',property:'Amplitude',value};
  s.read?.abort();
  s.read=null;
  s.writing=true;
  renderDesigner();
  try {
    const reply=await request('/api/designer',command);
    const failure=checkDesignerReply(s,reply,command);
    if(failure) return designerFailure(s,failure);
    if(reply.replayed) {
      // A receipt for an earlier application does not establish the current value.
      s.gate='unknown';
      s.replayed=true;
      return;
    }
    s.view=reply;
    s.applied=true;
    s.draft=false;
    $('designerValue').value='';
    s.notice='Проектировщик подтвердил значение '+decimal(reply.applied)+'.';
  } catch {
    s.gate='unknown';
  } finally {
    s.writing=false;
    s.stale=!!s.gate;
    renderDesigner();
    if(active() && document.activeElement===document.body) $('designerNote').focus({preventScroll:true});
    if(s.gate && active()) inspectDesigner(s);
  }
}

// A receipt describes the requested revision. Only a separate inspect may
// replace the live values, even if an earlier acknowledgement is replayed.
const storageSending=s=>['saving','checking'].includes(s.storage?.state);
const storageLocked=s=>storageSending(s) || s.storage?.state==='confirm';
const diskErrors=new Map([
  ...designerErrors,
  ['revision_conflict','Проект изменился. Сверьте его с текущими данными и выберите действие заново.'],
  ['disk_conflict','Файлы на диске изменились. Сверьте версии проекта в Проектировщике.'],
  ['busy','Каталог проекта занят. Дождитесь окончания записи.'],
  ['save_failed','Сохранить проект не удалось. Проверьте файлы и журнал Проектировщика.'],
  ['copy_unavailable','Каталог копий недоступен. Проверьте параметры размещения и права на запись.']
]);
const copyLocation=command=>'По умолчанию — «Документы»/NeuroModeler/Copies/NM-'+command+
  '/project.ini. Администратор может задать другую папку в NMSDK_PORTAL_COPIES.';
const sameChannels=(a,b)=>a.length===b.length && a.every((row,i)=>
  row.channel===b[i].channel && row.index===b[i].index && row.amplitude===b[i].amplitude);

function canStore(s) {
  const row=designerRow(s);
  return !!s.view?.channels.length && !applicationBusy(s) && !s.draft && !s.writing && !s.error && !s.lost && !s.stale && !s.gate &&
    row?.dataset.current==='true' && row.dataset.active==='designer' &&
    row.querySelector('.instanceProject').dataset.open==='true';
}

// Keep an unresolved operation available after closing the panel or reloading
// the tab. A restored request can only be used for a read-only receipt query.
const outstanding=new Map();
const storageKey=(id,pid)=>'NeuroModeler.designer.pending.v1.'+id+'.'+pid;
function rememberStorage(s,pending) {
  const key=storageKey(s.id,s.pid);
  if(pending) outstanding.set(key,{target:pending.target,channels:pending.channels});
  else outstanding.delete(key);
  try {
    if(pending) sessionStorage.setItem(key,JSON.stringify(outstanding.get(key)));
    else sessionStorage.removeItem(key);
  } catch { /* The in-memory record remains available until reload. */ }
}

function restoreStorage(id,pid) {
  const key=storageKey(id,pid);
  try {
    const saved=outstanding.get(key) || JSON.parse(sessionStorage.getItem(key));
    if(!saved) return;
    const {target,channels}=saved;
    if(target.id===id && target.pid===pid && Object.keys(target).length===6 &&
       ['save','copy'].includes(target.operation) && uuid(target.project) && uuid(target.revision) &&
       uuid(target.command) && validChannels(channels) && channels.length)
      return {state:'unknown',target,channels};
  } catch { /* Never send a malformed address. */ }
}

function renderProof(p) {
  const proof=$('designerProof'), r=p?.receipt;
  proof.hidden=!r;
  if(!r || proof.dataset.command===r.command) return;
  Object.assign(proof.dataset,{command:r.command,destination:r.destination,sha256:r.sha256,
    files:r.files,replayed:r.replayed});
  setText($('designerDestination'),r.operation==='copy' ? copyLocation(r.command) : 'Исходный каталог проекта');
  setText($('designerFiles'),String(r.files));
  setText($('designerHash'),r.sha256);
  setText($('designerProofCommand'),r.command);
  setText($('designerProofRevision'),r.revision);
  const list=$('designerProofChannels');
  list.replaceChildren(...r.channels.map(c=>{
    const item=document.createElement('li');
    item.textContent='Канал '+c.index+' · '+(c.amplitude===null ? 'недоступна' : decimal(c.amplitude));
    return item;
  }));
  list.tabIndex=r.channels.length>4 ? 0 : -1;
  proof.open=true;
}

function renderStorage(s) {
  const p=s.storage, target=p?.target, copy=target?.operation==='copy';
  if(p?.state==='confirm' && (!canStore(s) || target.project!==s.view.project ||
     target.revision!==s.view.revision || p.label!==s.view.label || p.dirty!==s.view.dirty ||
     !sameChannels(p.channels,s.view.channels))) {
    p.state='rejected';
    p.note='Подтверждение отменено. Данные изменились или связь прервалась. Сверьте проект перед записью.';
  }
  const state=p?.state||'idle', confirm=state==='confirm', unknown=state==='unknown';
  const recovery=unknown || state==='checking';
  Object.assign($('designerStorage').dataset,{state,operation:target?.operation||'',
    command:target?.command||'',revision:target?.revision||''});
  $('designerChoices').hidden=confirm || recovery || state==='saving';
  $('designerSave').disabled=$('designerCopy').disabled=storageLocked(s) || recovery || s.checking || runLocked(s) || !canStore(s);
  setText($('designerStorageHint'),s.draft ? 'Перед записью примените правку или сбросьте ввод.' :
    'Сохраняются все каналы открытого проекта и настройки графиков.');
  $('designerConfirmation').hidden=!confirm;
  if(confirm) {
    setText($('designerConfirmTitle'),(copy ? 'Создать независимую копию' : 'Записать изменения в файлы')+
      ' проекта «'+(s.view.label.trim() || 'Без названия')+'»?');
    setText($('designerScope'),'Проектировщик · PID '+s.pid+' · каналов — '+p.channels.length+'. '+
      (copy ? 'Копия включит текущие изменения. Исходный проект останется открытым без записи в его файлы.' :
        'Проектировщик обновит весь проект в исходном каталоге, включая изменения из окна программы.'));
    $('designerLocation').hidden=!copy;
    if(copy) setText($('designerLocation'),copyLocation(target.command));
    setText($('designerCommit'),copy ? 'Подтвердить копирование' : 'Подтвердить запись');
  }
  $('designerCommit').disabled=!confirm || s.checking;
  $('designerRecovery').hidden=!recovery;
  if(recovery) {
    setText($('designerPendingId'),target.command);
    $('designerPendingLocation').hidden=!copy;
    if(copy) setText($('designerPendingLocation'),copyLocation(target.command));
  }
  $('designerReceipt').disabled=!unknown || s.checking || s.writing;
  $('designerRelease').hidden=!unknown || !p.checked;
  $('designerRelease').disabled=s.checking || s.writing;
  let note=p?.note||'';
  if(unknown) note=(note || 'Исход записи неизвестен.')+' Запрос квитанции не повторяет запись.'+
    (p.checked ? ' Перед завершением сверки проверьте файлы вручную.' : '');
  if(state==='saving') note=copy ? 'Создаём независимую копию…' : 'Сохраняем проект…';
  if(state==='checking') note='Запрашиваем только квитанцию…';
  if(state==='confirmed') note=(copy ? 'Создание независимой копии подтверждено.' : 'Запись проекта подтверждена.')+
    (p.receipt.replayed ? ' Получена прежняя квитанция.' : '')+' Текущие параметры показаны отдельно.';
  if((unknown || state==='confirmed') && (s.error==='project_changed' || (s.view && target.project!==s.view.project)))
    note='Команда относится к ранее открытому проекту. '+note;
  setText($('designerStorageNote'),note);
  renderProof(p);
}

function checkReceipt(p,reply) {
  const {target:t,channels}=p;
  if(reply.ok===false) {
    const {error}=reply;
    if(error==='instance_unavailable' && Object.keys(reply).length===2)
      return p.checked ? null : diskErrors.get(error);
    if(reply.version!==1 || reply.id!==t.id || reply.pid!==t.pid || Object.keys(reply).length!==5)
      throw Error();
    if(error==='verification_failed') {
      p.note='Запись не подтверждена. Обязательно проверьте файлы вручную.';
      return null;
    }
    if(error==='receipt_missing') {
      p.note='Квитанция не найдена. Исход записи неизвестен.';
      return null;
    }
    // A refusal of a read says nothing about the original write.
    if(p.checked) {
      p.note='Не удалось прочитать квитанцию. Исход записи неизвестен.';
      return null;
    }
    return diskErrors.get(error);
  }
  if(reply.ok!==true || reply.version!==1 || Object.keys(reply).length!==13 ||
     Object.entries(t).some(([key,value])=>reply[key]!==value) ||
     reply.destination!==(t.operation==='save' ? 'original' : 'NM-'+t.command) ||
     typeof reply.sha256!=='string' || !/^[0-9a-f]{64}$/.test(reply.sha256) ||
     !Number.isSafeInteger(reply.files) || reply.files<=0 || typeof reply.replayed!=='boolean' ||
     (p.checked && !reply.replayed) ||
     !validChannels(reply.channels) || !sameChannels(channels,reply.channels)) throw Error();
  p.receipt=reply;
}

async function submitStorage(check) {
  const s=designer, p=s?.storage;
  if(!p || s.writing || s.checking || p.state!==(check ? 'unknown' : 'confirm')) return;
  if(!check) {
    renderStorage(s);
    if(p.state!=='confirm') return renderDesigner();
    rememberStorage(s,p);
  }
  s.read?.abort();
  s.read=null;
  p.checked=check;
  p.state=check ? 'checking' : 'saving';
  p.note='';
  const {operation,...address}=p.target;
  const command=check ? {action:'receipt',operation,...address} : {action:operation,...address};
  renderDesigner();
  try {
    const reply=await request('/api/designer',command);
    const refusal=checkReceipt(p,reply);
    if(refusal) p.note=reply.error==='save_failed' ? refusal : 'Команда отклонена. '+refusal;
    p.state=p.receipt ? 'confirmed' : refusal ? 'rejected' : 'unknown';
  } catch {
    p.state='unknown';
    p.note='Не удалось получить и сверить квитанцию. Исход записи неизвестен.';
  }
  if(p.state!=='unknown') rememberStorage(s,null);
  if(!check) {
    s.stale=true;
    s.applied=false;
    s.notice='';
  }
  renderDesigner();
  if(active()) {
    if(document.activeElement===document.body) $('designerStorageNote').focus({preventScroll:true});
    inspectDesigner(s);
  }
}

function bindStorage() {
  const begin=operation=>{
    const s=designer;
    if(!s || !canStore(s) || s.checking || runLocked(s) || storageLocked(s) || s.storage?.state==='unknown') return;
    const {project,revision,channels,dirty,label}=s.view;
    const target={operation,id:s.id,pid:s.pid,command:crypto.randomUUID(),project,revision};
    s.storage={state:'confirm',target,channels,dirty,label};
    renderDesigner();
    $('designerConfirmTitle').focus({preventScroll:true});
    $('designerConfirmation').scrollIntoView({block:'nearest'});
  };
  $('designerSave').onclick=()=>begin('save');
  $('designerCopy').onclick=()=>begin('copy');
  $('designerCommit').onclick=()=>submitStorage(false);
  $('designerReceipt').onclick=()=>submitStorage(true);
  $('designerCancel').onclick=()=>{
    if(designer?.storage?.state!=='confirm') return;
    const action=designer.storage.target.operation;
    designer.storage=null;
    renderDesigner();
    $(action==='save' ? 'designerSave' : 'designerCopy').focus();
  };
  $('designerConfirmation').onkeydown=event=>{
    if(event.key==='Escape') $('designerCancel').click();
  };
  $('designerRelease').onclick=()=>{
    const s=designer;
    if(s?.storage?.state!=='unknown' || !s.storage.checked) return;
    rememberStorage(s,null);
    s.storage=null;
    renderDesigner();
    inspectDesigner(s,true);
    $('designerStorageTitle').focus();
  };
}

// A run is bound to the applied value and the revision on the confirmation
// screen. The usual inspect poll can invalidate, but never retarget, a launch.
const runLocked=s=>['confirm','sending'].includes(s.run?.state) || !!(s.app?.confirm || s.app?.writing);
const validAmplitude=a=>Number.isFinite(a) && a>=0 && a<=1;
const validTarget=t=>isId(t?.id) && isId(t.pid) && uuid(t.command) && uuid(t.project) &&
  uuid(t.revision) && uuid(t.channel) && validAmplitude(t.amplitude);

// Keep fixed requests byte-for-byte compatible. Each form owns its pause choice.
function bindInteractive(choice,pause,hint) {
  choice.onchange=()=>{
    if(choice.checked) pause.fixedChoice=pause.checked;
    pause.checked=choice.checked || !!pause.fixedChoice;
    if(hint) hint.hidden=!choice.checked;
    enableControls();
  };
}
function launchOptions(choice,pause) {
  return choice.checked ? {mode:'interactive',paused:true} : {paused:pause.checked};
}

function runIssue(s) {
  if(pending && !sending) return 'В очереди есть неподтверждённая команда. Сверьте её перед новым запуском.';
  if(sending) return 'Дождитесь ответа диспетчера.';
  if($('connection').dataset.state!=='online' || !queueId) return 'Дождитесь подключения к диспетчеру.';
  return projectIssue(s);
}

function projectIssue(s) {
  if(storageLocked(s) || s.storage?.state==='unknown') return 'Сначала завершите работу с файлами проекта.';
  if(s.gate || s.stale) return 'Обновите параметры и сверьте их с Проектировщиком.';
  if(s.draft) return 'Примените правку или сбросьте ввод перед запуском.';
  if(s.writing || s.checking || !s.view) return 'Ждём параметры проекта.';
  if(!canStore(s)) return 'Для запуска нужен открытый проект в выбранном Проектировщике.';
  if(s.view.channels.length!==1 || s.channel!==s.view.channels[0].channel)
    return 'Для этого эксперимента нужен проект с одним каналом.';
  if(!validAmplitude(s.view.channels[0].amplitude)) return messages.get('invalid_amplitude');
  return '';
}

function renderDesignerRun(s) {
  const p=s.run, t=p?.target, issue=runIssue(s);
  if(p?.state==='confirm' && (issue || t.queue!==queueId || t.project!==s.view.project || t.revision!==s.view.revision ||
     t.channel!==s.channel || t.amplitude!==s.view.channels[0].amplitude ||
     p.label!==s.view.label || p.dirty!==s.view.dirty)) {
    p.state='rejected';
    p.note='Подтверждение отменено. Проверьте проект и связь перед новым запуском.';
  }
  const state=p?.state||'idle', confirm=state==='confirm', unknown=state==='unknown';
  Object.assign($('designerRun').dataset,{state,command:t?.command||'',runId:p?.runId||'',
    revision:t?.revision||s.view?.revision||'',amplitude:t?.amplitude??s.view?.channels[0]?.amplitude??'',
    mode:t?.mode||'fixed'});
  $('designerRunChoices').hidden=confirm;
  const locked=runLocked(s) || !!issue;
  $('designerRunStart').disabled=$('designerRunInteractive').disabled=locked;
  $('designerRunPaused').disabled=locked || $('designerRunInteractive').checked;
  $('designerRunConfirmation').hidden=!confirm;
  $('designerRunCommit').disabled=!confirm;
  if(confirm) {
    setText($('designerRunConfirmTitle'),'Запустить Fig5 по снимку проекта «'+(p.label.trim() || 'Без названия')+
      '»'+(t.mode==='interactive' ? ' в интерактивном режиме с паузы' : t.paused ? ' с паузы' : ' сразу')+'?');
    setText($('designerRunScope'),'Проектировщик · PID '+t.pid+' · канал 0 · амплитуда '+decimal(t.amplitude)+
      '. Редакция '+t.revision+(p.dirty ? ' с несохранёнными изменениями.' : '.'));
  }
  const own=pending && pending===t;
  setText($('designerRunIssue'),own ? '' : issue);
  setText($('designerRunNote'),unknown ? staleCommand() ? 'Запуск по снимку не подтверждён. Повтор заблокирован. Перейдите к очереди.' :
    'Запуск по снимку не подтверждён. В очереди можно повторить эту же команду.' :
    state==='sending' ? 'Передаём запрос диспетчеру…' : p?.note||'');
  $('designerShowQueue').hidden=state!=='accepted' && (!pending || sending);
}

function bindDesignerRun() {
  bindInteractive($('designerRunInteractive'),$('designerRunPaused'));
  $('designerRunStart').onclick=()=>{
    const s=designer;
    if(!s || runLocked(s) || runIssue(s)) return;
    const {project,revision,label,dirty,channels}=s.view;
    const target={action:'submit',experiment:snapshot,command:crypto.randomUUID(),queue:queueId,
      ...launchOptions($('designerRunInteractive'),$('designerRunPaused')),
      id:s.id,pid:s.pid,project,revision,channel:s.channel,amplitude:channels[0].amplitude};
    s.run={state:'confirm',target,label,dirty};
    renderDesigner();
    $('designerRunConfirmTitle').focus({preventScroll:true});
    $('designerRunConfirmation').scrollIntoView({block:'nearest'});
  };
  $('designerRunCommit').onclick=()=>{
    renderDesigner();
    if(designer.run?.state==='confirm') send(designer.run.target);
  };
  $('designerRunCancel').onclick=()=>{
    if(designer?.run?.state!=='confirm') return;
    designer.run=null;
    renderDesigner();
    $('designerRunStart').focus();
  };
  $('designerRunConfirmation').onkeydown=event=>{
    if(event.key==='Escape') $('designerRunCancel').click();
  };
  $('designerShowQueue').onclick=()=>{
    const id=designer.run?.runId;
    const row=id && [...$('runs').children].find(item=>item.dataset.runId===id);
    if(row) $('runs').scrollTop=row.offsetTop-$('runs').offsetTop;
    $(pending ? 'commandNote' : 'queueTitle').focus();
  };
}

// In-window runs are owned by the selected process, independently of the
// dispatcher's queue. Create this observer only on an explicit mode choice.
const inProgress=r=>r?.phase==='running' || r?.phase==='paused';
const applicationActive=s=>inProgress(s.app?.run);
const applicationBusy=s=>applicationActive(s) || !!(s.app?.writing || s.app?.pending);
const applicationErrors=new Map([
  ...designerErrors,
  ['interactive_only','Для изменения амплитуды нужен интерактивный запуск.'],
  ['schedule_late',messages.get('schedule_late')],
  ['schedule_full',messages.get('schedule_full')],
  ['unsupported_model','Нужен исходный Fig5. Можно изменить только амплитуду генератора.'],
  ['revision_conflict',messages.get('revision_conflict')],
  ['invalid_amplitude',messages.get('invalid_amplitude')],
  ['run_changed','В окне уже другой запуск. Сверьте номер эксперимента.'],
  ['replay_unavailable','Повтор недоступен. Проверьте архив исходного расчёта и версию программы.'],
  ['replay_changed','Квитанция, модель или режим отличаются от исходного расчёта. Обновите данные.'],
  ['replay_read_only','При повторе нельзя добавлять команды изменения амплитуды.'],
  ['invalid_transition','Состояние изменилось. Сверьте его перед следующей командой.'],
  ['busy','Проектировщик занят. Сверьте состояние через несколько секунд.'],
  ['storage_failed','Не удалось записать результат. Проверьте журнал Проектировщика.'],
  ['calculation_failed','Расчёт прерван из-за ошибки. Проверьте журнал Проектировщика.']
]);
const appActions={
  applicationStart:'Подготовка', applicationResume:'Продолжение',
  applicationPause:'Пауза', applicationCancel:'Остановка',
  applicationStimulate:'Команда изменения амплитуды'
};
const isDigest=h=>typeof h==='string' && /^[a-f0-9]{64}$/.test(h);
const validSource=(s,t)=>validTarget(t) && t.id===s.id && t.pid===s.pid && Object.keys(t).length===9 &&
  typeof t.dirty==='boolean' && isDigest(t.modelSha256);
const sameSource=(a,b)=>Object.entries(a).every(([key,value])=>value===b[key]);

function validStimuli(items,start) {
  if(!Array.isArray(items) || items.length>128) return false;
  const seen=new Set([start]);
  for(const item of items) {
    if(!uuid(item?.command) || seen.has(item.command) || Object.keys(item).length!==4 ||
       !['window','browser'].includes(item.actor) || !validTick(item.tick) || !validAmplitude(item.amplitude)) return false;
    seen.add(item.command);
  }
  return true;
}

function validApplicationSchedule(r) {
  if(!Object.hasOwn(r,'mode')) return true;
  const {stimuli,applied,unconfirmed,ticks}=r;
  if(r.mode!=='interactive' || !validStimuli(stimuli,r.source.command) ||
     !Number.isInteger(applied) || !Number.isInteger(unconfirmed) || unconfirmed<0 || unconfirmed>stimuli.length)
    return false;
  const past=stimuli.filter(item=>item.tick<ticks).length;
  const last=stimuli.find(item=>item.command===r.command);
  if(last && (r.replayOf || last!==stimuli[stimuli.length-1] || last.actor!==r.actor)) return false;
  if(r.phase!=='failed') return applied===past && !unconfirmed;
  // Reads and writes at the boundary can precede a failed model step.
  const boundary=stimuli.filter(item=>item.tick===ticks);
  return applied>=past && applied<=past+boundary.length &&
    (!unconfirmed || boundary[applied-past]===stimuli[unconfirmed-1]);
}

const sameStimuli=(before,after)=>before.length<=after.length &&
  before.every((item,i)=>sameSource(item,after[i]));

const validReplayLink=r=>isId(r.replayOf) && isDigest(r.originalReceiptSha256);
const hasReplayLink=r=>Object.hasOwn(r,'replayOf') || Object.hasOwn(r,'originalReceiptSha256');
const sameReplayLink=(a,b)=>a.replayOf===b.replayOf && a.originalReceiptSha256===b.originalReceiptSha256;
const samePlan=(a,b)=>a.stimuli?.length===b.stimuli?.length && (!a.stimuli || sameStimuli(a.stimuli,b.stimuli));
const primaryResult=r=>r?.phase==='completed' && !r.replayOf;
function validComparison(r,id,state) {
  const completed=state==='completed';
  if(completed ? !isDigest(r.receiptSha256) : Object.hasOwn(r,'receiptSha256')) return false;
  if(!hasReplayLink(r)) return !Object.hasOwn(r,'comparison') && !Object.hasOwn(r,'firstDifference');
  if(!validReplayLink(r) || r.replayOf===id || r.receiptSha256===r.originalReceiptSha256 ||
     typeof r.firstDifference!=='string' ||
     r.firstDifference.length>512) return false;
  if(r.comparison==='different')
    return completed && !!r.firstDifference.trim() && !/[\p{Cc}\p{Cf}]/u.test(r.firstDifference);
  return r.firstDifference==='' && r.comparison===(completed ? 'match' :
    ['failed','cancelled'].includes(state) ? 'unavailable' : 'pending');
}
function validReplayFields(r) {
  const count=10+(Object.hasOwn(r,'mode') ? 4 : 0)+(r.phase==='completed' ? 1 : 0)+(hasReplayLink(r) ? 4 : 0);
  return Object.keys(r).length===count && validComparison(r,r.runId,r.phase);
}

function validApplication(s,r) {
  if(!isId(r?.runId) || !validSource(s,r.source) || !validReplayFields(r) || !validApplicationSchedule(r) ||
     !uuid(r.command) || !uuid(r.control) || !['browser','window'].includes(r.actor) ||
     !['browser','window'].includes(r.initiatedBy) || !Number.isInteger(r.ticks) ||
     r.ticks<0 || r.ticks>3200) return false;
  if(r.phase==='failed') return r.error==='storage_failed' ? r.artifactSha256==='' :
    r.error==='calculation_failed' && isDigest(r.artifactSha256);
  if(r.error!=='' || (r.phase==='completed')!==(r.ticks===3200)) return false;
  return inProgress(r) ? r.artifactSha256==='' :
    ['completed','cancelled'].includes(r.phase) && isDigest(r.artifactSha256);
}

function applicationReply(s,reply,write=false) {
  if(!reply.ok && reply.error==='instance_unavailable') throw Error();
  if(reply.id!==s.id || reply.pid!==s.pid || reply.version!==1) throw Error();
  if(!reply.ok) {
    if(Object.keys(reply).length!==5 || !applicationErrors.has(reply.error)) throw Error();
    throw new Rejection(applicationErrors.get(reply.error),reply.error);
  }
  if(Object.keys(reply).length!==(write ? 6 : 5) || (write && typeof reply.replayed!=='boolean') ||
     (reply.run===null ? write : !validApplication(s,reply.run))) throw Error();
  return reply.run;
}

function stopApplication(a) {
  if(!a) return;
  clearTimeout(a.timer);
  a.read?.abort();
  a.read=null;
  a.current=false;
}

// Save only the exact command and the evidence reviewed at issue time.
// A subsequent poll can settle it, but can never execute it.
const unresolved=new Map();
const applicationKey=s=>'NeuroModeler.application.pending.v1.'+s.id+'.'+s.pid;
function pendingApplication(s,p) {
  const key=applicationKey(s);
  s.app.pending=p;
  s.app.checked=false;
  if(p) unresolved.set(key,p);
  else unresolved.delete(key);
  try {
    if(p) sessionStorage.setItem(key,JSON.stringify(p));
    else sessionStorage.removeItem(key);
  } catch { /* Still retained in this tab while the portal is open. */ }
}

function restoreApplication(s) {
  const key=applicationKey(s);
  try {
    const p=unresolved.get(key) || JSON.parse(sessionStorage.getItem(key));
    const b=p?.body;
    if(!b || b.id!==s.id || b.pid!==s.pid || !uuid(b.command) || !Object.hasOwn(appActions,b.action)) return null;
    const count=Object.keys(b).length;
    if(b.action==='applicationStart') {
      const replay=hasReplayLink(b), interactive=Object.hasOwn(b,'mode');
      if(!validTarget(b) || b.reset!==true || typeof p.dirty!=='boolean' ||
         count!==9+(replay ? 2 : 0)+(interactive ? 1 : 0) || (interactive && b.mode!=='interactive') ||
         (replay && !validReplayLink(b))) return null;
      if(replay && interactive ? !validStimuli(p.stimuli,b.command) : Object.hasOwn(p,'stimuli')) return null;
      return p;
    } else if(validSource(s,p.source) && controlMatches(b,p.source) && isId(b.runId) && uuid(b.control) &&
              validTick(p.ticks) && (!Object.hasOwn(p,'stimuli') || validStimuli(p.stimuli,p.source.command))) {
      if(hasReplayLink(p) && (!validReplayLink(p) || p.replayOf===b.runId || b.action==='applicationStimulate')) return null;
      if(b.action!=='applicationStimulate') return count===9 ? p : null;
      if(count===11 && validTick(b.tick) && b.tick>=p.ticks && validAmplitude(b.amplitude) &&
         p.stimuli?.length<128 && !p.stimuli.some(item=>item.command===b.command)) return p;
    }
  } catch { /* Never recover a malformed address. */ }
  return null;
}

const controlMatches=(b,t)=>['id','pid','project','revision','channel'].every(k=>b[k]===t[k]);
function matchesApplication(p,r,ack=false) {
  const b=p.body;
  if(!r || !controlMatches(b,r.source)) return false;
  if(b.action==='applicationStart') {
    return r.mode===b.mode && sameReplayLink(b,r) && r.source.command===b.command &&
      r.source.amplitude===b.amplitude && r.source.dirty===p.dirty &&
      (b.replayOf ? samePlan(p,r) : !ack || !r.stimuli?.length) &&
      r.initiatedBy==='browser' && (!ack || (r.phase==='paused' && !r.ticks && r.command===b.command && r.actor==='browser'));
  }
  if(!sameReplayLink(p,r) || r.runId!==b.runId || !sameSource(p.source,r.source) || r.control===b.control || r.ticks<p.ticks ||
     !!p.stimuli!==!!r.stimuli || (p.stimuli && !sameStimuli(p.stimuli,r.stimuli))) return false;
  if(b.action==='applicationStimulate') {
    const entry=r.stimuli[p.stimuli.length];
    return !r.replayOf && entry?.command===b.command && entry.actor==='browser' && entry.tick===b.tick && entry.amplitude===b.amplitude &&
      (!ack || (r.phase==='paused' && r.ticks===p.ticks && r.command===b.command && r.actor==='browser' &&
                r.stimuli.length===p.stimuli.length+1));
  }
  if(r.command!==b.command || r.actor!=='browser' || (p.stimuli && p.stimuli.length!==r.stimuli.length)) return false;
  if(b.action==='applicationResume') return r.phase==='running' || (!ack && ['completed','failed'].includes(r.phase));
  return r.phase===(b.action==='applicationPause' ? 'paused' : 'cancelled');
}

function acceptApplication(s,r) {
  const a=s.app, old=a.run;
  // An acknowledgement may be lost. Never promote a poll with the same
  // launch UUID but a different archive or list of approved stimuli.
  if(a.pending?.body.action==='applicationStart' && a.pending.body.command===r?.source.command &&
     !matchesApplication(a.pending,r)) throw Error();
  if(old && r?.runId===old.runId) {
    if(!sameSource(old.source,r.source) || !sameReplayLink(old,r) || (r.replayOf && !samePlan(old,r)) ||
       r.initiatedBy!==old.initiatedBy || r.ticks<old.ticks || old.mode!==r.mode ||
       (old.stimuli && (!sameStimuli(old.stimuli,r.stimuli) || old.applied>r.applied ||
        r.stimuli.slice(old.stimuli.length).some(item=>item.tick<old.ticks))))
      throw Error();
    // At one control revision only a running clock can move. A published
    // receipt is final, even while we poll for the next window launch.
    if(r.control===old.control) {
      if(r.actor!==old.actor || r.command!==old.command || r.phase!==old.phase ||
         r.stimuli?.length!==old.stimuli?.length || r.unconfirmed!==old.unconfirmed ||
         r.error!==old.error || r.artifactSha256!==old.artifactSha256 || r.receiptSha256!==old.receiptSha256 ||
         r.comparison!==old.comparison || r.firstDifference!==old.firstDifference ||
         (r.phase!=='running' && r.ticks!==old.ticks)) throw Error();
    } else if(!inProgress(old)) throw Error();
  } else {
    if(old && (!r || r.control===old.control || r.source.command===old.source.command)) throw Error();
    if(old && r.replayOf===old.runId) {
      // While this tab was away the window may have accepted more events,
      // finished the original and already started its replay.
      const linked=inProgress(old)
        ? !old.replayOf && (!old.stimuli || (r.stimuli && sameStimuli(old.stimuli,r.stimuli)))
        : primaryResult(old) && r.originalReceiptSha256===old.receiptSha256 && samePlan(old,r);
      if(!linked || old.mode!==r.mode || r.source.project!==old.source.project ||
         r.source.channel!==old.source.channel || r.source.amplitude!==old.source.amplitude ||
         r.source.modelSha256!==old.source.modelSha256) throw Error();
    }
    clearApplicationDraft(a);
  }
  if(old && r.command!==old.command && !a.pending) {
    a.rejected=false;
    a.note='';
  }
  a.run=r;
  a.current=true;
  a.failure='';
  if(inProgress(r)) {
    s.read?.abort();
    s.read=null;
    s.checking=false;
    s.error='calculation_active';
    s.stale=true;
  } else if(inProgress(old) || (r && old?.runId!==r.runId) || s.error==='calculation_active') {
    s.stale=true;
    inspectDesigner(s);
  }
}

async function readApplication(s) {
  const a=s.app;
  if(!active() || s!==designer || !a || a.writing || a.read) return;
  clearTimeout(a.timer);
  const controller=a.read=new AbortController();
  try {
    const reply=await request('/api/designer',{action:'application',id:s.id,pid:s.pid},controller);
    if(a.read!==controller || s!==designer || s.app!==a) return;
    const r=applicationReply(s,reply);
    acceptApplication(s,r);
    if(a.pending) {
      a.checked=true;
      if(matchesApplication(a.pending,r)) {
        if(a.pending.body.action==='applicationStimulate') clearApplicationDraft(a);
        a.note=appActions[a.pending.body.action]+' — команда подтверждена при сверке состояния.';
        pendingApplication(s,null);
      }
    }
  } catch(error) {
    if(a.read!==controller) return;
    a.current=false;
    a.failure=error instanceof Rejection ? error.message : 'Не удалось сверить состояние с выбранным окном.';
  } finally {
    if(a.read===controller && s===designer && s.app===a) {
      a.read=null;
      renderDesigner();
      const delay=!a.current ? 1800 : a.run?.phase==='running' ? (a.run.ticks ? 100 : 30) :
        applicationActive(s) ? 750 : 1800;
      if(active()) a.timer=setTimeout(()=>readApplication(s),delay);
    }
  }
}

// The archive identifies the original. Only inspect supplies the revision
// of the open project that will be reset for a new calculation.
function replayReady(s,r) {
  const t=r?.source, v=s.view;
  return primaryResult(r) && v?.channels.length===1 && v.project===t.project && s.channel===t.channel &&
    v.channels[0].channel===t.channel && v.channels[0].amplitude===t.amplitude;
}

function matchesStart(s,p) {
  const {body:b}=p;
  const r=s.app.run;
  if(b.replayOf && (!replayReady(s,r) || b.replayOf!==r.runId || b.originalReceiptSha256!==r.receiptSha256 ||
     b.mode!==r.mode || !samePlan(p,r))) return false;
  return !applicationActive(s) && !s.draft && !s.error && !s.stale && !s.gate && !s.lost &&
    !s.writing && !s.checking && !storageLocked(s) && s.storage?.state!=='unknown' &&
    s.view?.channels.length===1 && controlMatches(b,{...s.view,channel:s.channel}) &&
    b.amplitude===s.view.channels[0].amplitude && p.dirty===s.view.dirty;
}

function stillAddressed(s,p) {
  const a=s.app, r=a.run, b=p.body, row=designerRow(s);
  if(!a.current || row?.dataset.current!=='true' || row.dataset.active!=='designer' ||
     row.querySelector('.instanceProject').dataset.open!=='true') return false;
  if(b.action==='applicationStart') return matchesStart(s,p);
  if(!inProgress(r) || !sameReplayLink(p,r) || !samePlan(p,r)) return false;
  if(b.action==='applicationStimulate' && (r.replayOf || !r.stimuli || r.phase!=='paused' || r.ticks!==p.ticks || r.stimuli.length>=128 ||
     !validTick(b.tick) || b.tick<r.ticks || !validAmplitude(b.amplitude))) return false;
  return (!s.view || s.view.project===r.source.project) &&
    r.runId===b.runId && r.control===b.control &&
    sameSource(p.source,r.source) && (b.action==='applicationCancel' ||
      (b.action==='applicationPause' ? r.phase==='running' : r.phase==='paused'));
}

async function sendApplication(s,p) {
  const a=s.app;
  if(s!==designer || !a || a.writing || !stillAddressed(s,p) || (a.pending && a.pending!==p)) return;
  const retry=!!a.pending;
  stopApplication(a);
  a.writing=true;
  a.confirm=null;
  a.note='';
  a.rejected=false;
  pendingApplication(s,p);
  renderDesigner();
  try {
    const reply=await request('/api/designer',p.body);
    const r=applicationReply(s,reply,true);
    if(!matchesApplication(p,r,true)) throw Error();
    // A replay contains the original receipt, not necessarily today's state.
    if(!reply.replayed) acceptApplication(s,r);
    if(p.body.action==='applicationStimulate') clearApplicationDraft(a);
    pendingApplication(s,null);
    a.note=reply.replayed ? 'Получена прежняя квитанция. Сверяем текущее состояние.' : '';
  } catch(error) {
    if(error instanceof Rejection && !retry) {
      pendingApplication(s,null);
      a.rejected=true;
      a.note=error.message;
      if(p.body.action==='applicationStart') s.stale=true;
    }
  } finally {
    a.writing=false;
    renderDesigner();
    if(active()) {
      if(s.stale && !applicationActive(s)) inspectDesigner(s);
      readApplication(s);
    }
  }
}

function clearApplicationDraft(a) {
  if(a) a.stimulusControl='';
  $('applicationTick').value=$('applicationAmplitude').value='';
}

function applicationInput(a,blocked) {
  const r=a.run, tickField=$('applicationTick'), valueField=$('applicationAmplitude');
  const text=tickField.value.trim();
  const tick=/^\d{1,4}$/.test(text) ? Number(text) : null;
  const amplitude=decimalInput(valueField);
  const badTick=!validTick(tick) || tick<r.ticks, badValue=!validAmplitude(amplitude);
  const stale=!!a.stimulusControl && a.stimulusControl!==r.control;
  const locked=blocked || !!r.replayOf || r.phase!=='paused' || r.stimuli.length>=128;
  tickField.placeholder=r.ticks+'–3199';
  tickField.disabled=valueField.disabled=locked;
  tickField.setAttribute('aria-invalid',String(!!text && badTick));
  valueField.setAttribute('aria-invalid',String(!!valueField.value && badValue));
  $('applicationDraft').hidden=!a.stimulusControl;
  $('applicationReview').hidden=!stale;
  $('applicationClear').disabled=$('applicationReview').disabled=locked;
  const issue=stale ? 'Состояние изменилось. Сверьте номер такта и журнал перед отправкой.' :
    text && badTick ? 'Укажите целый номер такта от '+r.ticks+' до 3199.' :
    valueField.value && badValue ? 'Укажите амплитуду от 0 до 1.' : '';
  setText($('applicationInputIssue'),issue);
  $('applicationStimulate').disabled=locked || stale || badTick || badValue || !a.stimulusControl;
  return $('applicationStimulate').disabled ? null : {tick,amplitude};
}

function renderApplicationSchedule(a,blocked) {
  const r=a.run, box=$('applicationSchedule'), list=$('applicationChanges');
  box.hidden=!r?.stimuli;
  if(box.hidden) {
    $('applicationStimulusForm').hidden=true;
    $('applicationTick').disabled=$('applicationAmplitude').disabled=$('applicationStimulate').disabled=true;
    if(a.shown) list.replaceChildren();
    a.shown=null;
    return;
  }
  const items=r.stimuli, full=items.length===128;
  const form=$('applicationStimulusForm');
  form.hidden=!!r.replayOf || r.phase!=='paused' || full || !!a.confirm;
  applicationInput(a,blocked);
  const old=a.shown;
  if(old && old.runId===r.runId && old.phase===r.phase && old.stimuli.length===items.length &&
     old.applied===r.applied && old.unconfirmed===r.unconfirmed) return;
  a.shown=r;
  const status=(r.replayOf ? 'Команд исходного расчёта — ' : 'Интерактивный режим · принято команд — ')+
    items.length+' · применено — '+r.applied;
  setText($('applicationCounts'),status+(full && !r.replayOf && inProgress(r) ? '. '+messages.get('schedule_full') : ''));
  $('applicationUnconfirmed').hidden=!r.unconfirmed;
  if(r.unconfirmed) setText($('applicationUnconfirmed'),'Команда №'+r.unconfirmed+
    '. Запись не подтверждена. Амплитуда могла измениться.');
  const journal=$('applicationJournal');
  journal.hidden=!items.length;
  if(!old?.stimuli.length || old.runId!==r.runId) journal.open=true;
  // Receipt order can differ from tick order. At a failed step, some
  // writes at the current boundary may already have been read back.
  let boundary=r.applied-items.filter(item=>item.tick<r.ticks).length;
  const labels={applied:'Применена',pending:'Ожидает такта',skipped:'Не выполнена',unconfirmed:'Запись не подтверждена'};
  if(!old || old.runId!==r.runId) list.replaceChildren();
  items.forEach((item,i)=>{
    const {command,actor,tick,amplitude}=item;
    const written=tick===r.ticks && boundary>0;
    if(written) --boundary;
    const state=i+1===r.unconfirmed ? 'unconfirmed' :
      tick<r.ticks || written ? 'applied' : inProgress(r) ? 'pending' : 'skipped';
    let node=list.children[i];
    if(!node) {
      node=document.createElement('li');
      Object.assign(node.dataset,{command,actor,tick,amplitude,number:i+1});
      const description=document.createElement('span');
      description.textContent='№'+(i+1)+' · '+(actor==='browser' ? 'браузер' : 'окно')+
        ' · такт '+tick+' · '+fmt(tick/8)+' мс · амплитуда '+decimal(amplitude);
      node.append(description,document.createElement('strong'));
      list.append(node);
    }
    if(node.dataset.state!==state) {
      node.dataset.state=state;
      setText(node.lastElementChild,labels[state]);
    }
  });
}

function renderReplay(s,r,online) {
  const replay=!!r?.replayOf, button=$('applicationReplay');
  $('applicationReplayPanel').hidden=!primaryResult(r) || !!s.app.confirm;
  button.disabled=$('applicationStart').disabled || !replayReady(s,r);
  if(primaryResult(r)) {
    const hint=!online || s.stale || s.error ? 'Дождитесь сверки с Проектировщиком.' :
      !replayReady(s,r) ? 'Для повтора нужны тот же проект, канал и начальная амплитуда '+decimal(r.source.amplitude)+'.' :
      'Повторить №'+r.runId+' '+(r.stimuli ? 'с исходным журналом команд' : 'с постоянной амплитудой')+
        ' и сравнить все девять сигналов по тактам.';
    setText($('applicationReplayHint'),hint);
  }
  $('applicationReceiptLabel').hidden=$('applicationReceipt').hidden=!r?.receiptSha256;
  $('applicationOriginalReceiptLabel').hidden=$('applicationOriginalReceipt').hidden=!replay;
  setText($('applicationReceipt'),r?.receiptSha256||'');
  setText($('applicationOriginalReceipt'),r?.originalReceiptSha256||'');
  $('applicationComparison').hidden=!replay;
  if(!replay) return;
  setText($('applicationComparisonTitle'),'Повтор №'+r.runId+' · исходный расчёт №'+r.replayOf);
  const note={
    pending:(r.phase==='paused' ? 'Нажмите «Продолжить». ' : '')+
      (r.stimuli ? 'Команды исходного расчёта применяются автоматически. ' : '')+
      'Сравнение выполнится после 3 200 тактов.',
    match:'Журнал и все девять сигналов совпали на 3 200 тактах.',
    different:'Обнаружено расхождение. Первое отличие приведено ниже.',
    unavailable:'Повтор не завершён. Сравнение недоступно.'
  };
  setText($('applicationComparisonNote'),note[r.comparison]);
  $('applicationDifference').hidden=r.comparison!=='different';
  setText($('applicationDifference'),r.firstDifference);
}

function renderApplication(s) {
  const a=s.app, node=$('applicationRun');
  $('designerBackground').checked=!a;
  $('designerApplication').checked=!!a;
  $('designerMode').disabled=s.writing || storageLocked(s) || runLocked(s) || !!a?.pending;
  $('designerRun').hidden=!!a;
  node.hidden=!a;
  if(!a) {
    // Drop the former process address as well as hiding its controls.
    if(node.dataset.instanceId) {
      clearApplicationDraft();
      $('applicationInteractive').checked=false;
      $('applicationChanges').replaceChildren();
      for(const field of Object.keys(node.dataset)) delete node.dataset[field];
      node.dataset.state='loading';
      $('applicationProof').open=false;
      $('applicationView').hidden=true;
    }
    return;
  }
  const r=a.run, t=r?.source, ongoing=inProgress(r), row=designerRow(s);
  const online=a.current && row?.dataset.current==='true' && row.dataset.active==='designer' &&
    row.querySelector('.instanceProject').dataset.open==='true';
  const other=!!(s.view && t && (t.project!==s.view.project || s.lost));
  if(!ongoing || (s.view && t.project!==s.view.project)) clearApplicationDraft(a);
  if(a.confirm && !stillAddressed(s,a.confirm)) {
    a.confirm=null;
    a.rejected=true;
    a.note='Состояние изменилось. Сверьте проект и выберите действие заново.';
  }
  const state=a.writing ? 'writing' : a.pending ? 'unknown' : a.failure ? 'offline' :
    !a.current ? 'loading' : a.confirm ? 'confirm' : a.rejected ? 'rejected' : 'ready';
  Object.assign(node.dataset,{state,phase:r?.phase||'idle',instanceId:s.id,pid:s.pid,runId:r?.runId||'',
    project:t?.project||'',channel:t?.channel||'',revision:t?.revision||'',amplitude:t?.amplitude??'',
    initiatedBy:r?.initiatedBy||'',actor:r?.actor||'',ticks:r?.ticks??'',command:r?.command||'',
    control:r?.control||'',artifact:r?.artifactSha256||'',mode:r?.mode||'fixed',receipt:r?.receiptSha256||'',
    replayOf:r?.replayOf||'',originalReceipt:r?.originalReceiptSha256||'',comparison:r?.comparison||'',
    scheduled:r?.stimuli?.length??'',applied:r?.applied??'',unconfirmed:r?.unconfirmed??''});
  setText($('applicationAddress'),'ID '+s.id+' · PID '+s.pid+(r ? ' · запуск №'+r.runId : ''));
  $('applicationView').hidden=!r;
  $('applicationActions').hidden=!ongoing || !!a.confirm;
  $('applicationChoices').hidden=ongoing || !!a.confirm;
  $('applicationRefresh').disabled=a.writing;
  $('applicationStart').disabled=!online || !!projectIssue(s) || !!a.pending || a.writing || !!a.confirm;
  $('applicationInteractive').disabled=ongoing || $('applicationStart').disabled;
  renderReplay(s,r,online);
  const blocked=!online || other || a.writing || !!a.pending || !!a.confirm;
  renderApplicationSchedule(a,blocked);
  for(const name of ['Resume','Pause','Cancel']) $('application'+name).disabled=blocked;
  $('applicationPause').hidden=r?.phase!=='running';
  $('applicationResume').hidden=r?.phase!=='paused';
  if(r) {
    const phase=r.phase==='cancelled' ? 'Остановлен' : states[r.phase];
    setText($('applicationPhase'),(online ? '' : 'Последние данные · ')+phase);
    setText($('applicationTicks'),r.ticks+' из 3 200 тактов · '+decimal(r.ticks/8)+' мс');
    $('applicationProgress').value=r.ticks;
    const origin=r.initiatedBy==='window' ? 'Запуск из окна Проектировщика' : 'Запуск из браузера';
    const actor=r.actor==='window' ? 'из окна' : 'из браузера';
    setText($('applicationOrigin'),origin+' · канал 0 · '+(r.stimuli ? 'начальная ' : '')+'амплитуда '+decimal(t.amplitude)+
      (t.dirty ? ' · с несохранёнными изменениями' : '')+'. Последняя команда '+actor+'.');
    const proof=$('applicationProof');
    if(proof.dataset.runId!==r.runId) proof.open=false;
    proof.dataset.runId=r.runId;
    setText($('applicationSummary'),(r.artifactSha256 ? 'Квитанция' : 'Адрес и команды')+
      (other ? ' другого проекта' : '')+' · №'+r.runId);
    setText($('applicationProject'),t.project);
    setText($('applicationChannel'),t.channel);
    setText($('applicationRevision'),t.revision);
    setText($('applicationModel'),t.modelSha256);
    setText($('applicationSource'),t.command);
    setText($('applicationCommand'),r.command);
    $('applicationHashLabel').hidden=$('applicationHash').hidden=!r.artifactSha256;
    setText($('applicationHash'),r.artifactSha256);
  }
  $('applicationConfirmation').hidden=!a.confirm;
  if(a.confirm) {
    const {body:b,label,dirty}=a.confirm;
    const start=b.action==='applicationStart';
    setText($('applicationConfirmTitle'),b.replayOf ? 'Повторить расчёт №'+b.replayOf+' в проекте «'+
      (label.trim() || 'Без названия')+'»?' : start ?
      'Подготовить Fig5 '+(b.mode==='interactive' ? 'в интерактивном режиме ' : '')+'в проекте «'+(label.trim() || 'Без названия')+'»?' :
      'Остановить расчёт №'+b.runId+'?');
    setText($('applicationScope'),'PID '+s.pid+' · канал 0 · амплитуда '+decimal(start ? b.amplitude : t.amplitude)+
      (dirty ? ' · есть несохранённые изменения' : '')+'. Редакция '+b.revision+
      (b.replayOf ? '. '+(b.mode ? 'Команд исходного расчёта — '+a.confirm.stimuli.length : 'Постоянная амплитуда')+
        '. SHA-256 исходной квитанции — '+b.originalReceiptSha256 : ''));
    setText($('applicationWarning'),start ?
      'Сбросятся текущее состояние модели и графики в окне. Файлы проекта и прежние записи останутся без изменений, несохранённые настройки — в памяти. Расчёт начнётся с паузы на нулевом такте.'+
      (b.replayOf ? ' При повторе нельзя добавлять команды изменения амплитуды.' : '') :
      'Проектировщик сохранит рассчитанную часть записи. Продолжить этот запуск после остановки нельзя.');
    setText($('applicationCommit'),b.replayOf ? 'Сбросить состояние и подготовить повтор' :
      start ? 'Сбросить состояние и подготовить' : 'Остановить расчёт');
  }
  const unknown=!!a.pending && !a.writing;
  $('applicationRecovery').hidden=!unknown;
  if(unknown) {
    const b=a.pending.body;
    setText($('applicationPending'),b.command+' · '+appActions[b.action]+
      (b.replayOf ? ' повтора №'+b.replayOf : '')+
      (b.runId ? ' №'+b.runId : ' · редакция '+b.revision)+
      (b.action==='applicationStimulate' ? ' · такт '+b.tick+' · амплитуда '+decimal(b.amplitude) : ''));
    $('applicationRetry').hidden=!a.checked || !stillAddressed(s,a.pending);
    $('applicationRelease').hidden=!a.checked;
  }
  setText($('applicationIssue'),a.failure || (!online && a.current ? 'Сведения об окне не подтверждены.' :
    other && ongoing ? 'Сменился проект. Закройте параметры и выберите Проектировщик заново.' :
    !a.confirm && !ongoing && !a.pending ? projectIssue(s) : ''));
  setText($('applicationNote'),a.writing ? 'Ожидаем подтверждения команды…' :
    unknown ? 'Исход команды неизвестен. Сверяем состояние. Автоматического повтора не будет.' :
    !a.current && !a.failure ? 'Запрашиваем состояние в выбранном окне…' :
    r?.error && !a.rejected ? applicationErrors.get(r.error) : a.note||'');
}

function bindApplication() {
  $('designerMode').onchange=()=>{
    const s=designer;
    stopApplication(s.app);
    s.app=$('designerApplication').checked ? {pending:restoreApplication(s)} : null;
    renderDesigner();
    if(s.app) readApplication(s);
    else inspectDesigner(s);
  };
  $('applicationRefresh').onclick=()=>readApplication(designer);
  const prepare=(action,replay=false)=>{
    const s=designer, a=s?.app;
    if(!a || !a.current || a.confirm || a.writing || a.pending) return;
    const command=crypto.randomUUID();
    let p;
    if(action==='applicationStart') {
      if(applicationActive(s) || projectIssue(s)) return;
      const {id,pid,project,revision,channels,label,dirty}=s.view;
      const body={action,id,pid,project,revision,channel:s.channel,amplitude:channels[0].amplitude,command,reset:true};
      p={body,label,dirty};
      if(replay) {
        const r=a.run;
        if(!replayReady(s,r)) return;
        body.replayOf=r.runId;
        body.originalReceiptSha256=r.receiptSha256;
        if(r.stimuli) {
          body.mode='interactive';
          p.stimuli=r.stimuli;
        }
      } else if($('applicationInteractive').checked) body.mode='interactive';
    } else {
      if(!applicationActive(s)) return;
      const {runId,source,control,ticks}=a.run;
      const {id,pid,project,revision,channel}=source;
      p={body:{action,id,pid,project,revision,channel,runId,control,command},source,ticks,dirty:source.dirty};
      if(a.run.replayOf) {
        p.replayOf=a.run.replayOf;
        p.originalReceiptSha256=a.run.originalReceiptSha256;
      }
      if(a.run.stimuli) p.stimuli=a.run.stimuli;
      if(action==='applicationStimulate') {
        if(a.run.replayOf || !a.run.stimuli || a.stimulusControl!==control) return;
        const values=applicationInput(a,false);
        if(!values) return;
        Object.assign(p.body,values);
      }
    }
    if(!stillAddressed(s,p)) return;
    if(action!=='applicationStart' && action!=='applicationCancel') return sendApplication(s,p);
    a.confirm=p;
    a.rejected=false;
    a.note='';
    renderDesigner();
    $('applicationConfirmTitle').focus({preventScroll:true});
    $('applicationConfirmation').scrollIntoView({block:'nearest'});
  };
  for(const action of Object.keys(appActions)) {
    if(action!=='applicationStimulate') $(action).onclick=()=>prepare(action);
  }
  $('applicationReplay').onclick=()=>prepare('applicationStart',true);
  $('applicationStimulusForm').onsubmit=event=>{
    event.preventDefault();
    prepare('applicationStimulate');
  };
  $('applicationStimulusForm').oninput=()=>{
    const a=designer.app;
    if(!a?.run?.stimuli || a.run.replayOf) return;
    if(!$('applicationTick').value && !$('applicationAmplitude').value) a.stimulusControl='';
    else if(!a.stimulusControl) a.stimulusControl=a.run.control;
    renderDesigner();
  };
  $('applicationReview').onclick=()=>{
    const a=designer.app;
    if(!a?.current || a.run.phase!=='paused' || a.run.replayOf) return;
    a.stimulusControl=a.run.control;
    renderDesigner();
    $('applicationTick').focus();
  };
  $('applicationClear').onclick=()=>{
    clearApplicationDraft(designer.app);
    renderDesigner();
    $('applicationTick').focus();
  };
  $('applicationCommit').onclick=()=>{
    renderDesigner();
    if(designer.app?.confirm) sendApplication(designer,designer.app.confirm);
  };
  $('applicationBack').onclick=()=>{
    const a=designer.app;
    if(!a?.confirm) return;
    const action=a.confirm.body.replayOf ? 'applicationReplay' : a.confirm.body.action;
    a.confirm=null;
    renderDesigner();
    $(action).focus();
  };
  $('applicationConfirmation').onkeydown=event=>{
    if(event.key==='Escape') $('applicationBack').click();
  };
  $('applicationRetry').onclick=()=>{
    const a=designer.app;
    if(a?.checked && a.pending) sendApplication(designer,a.pending);
  };
  $('applicationRelease').onclick=()=>{
    const a=designer.app;
    if(!a?.checked || !a.pending) return;
    pendingApplication(designer,null);
    a.note='Сверка завершена без подтверждения. Исход команды неизвестен.';
    renderDesigner();
    $('applicationTitle').focus();
  };
}

function bindDesigner() {
  bindStorage();
  bindDesignerRun();
  bindApplication();
  $('instances').onclick=event=>{
    const button=event.target.closest('button[data-action="inspect"]');
    if(!button || button.disabled || button.hidden) return;
    const {instanceId:id,pid}=button.closest('li').dataset;
    if(designer?.id!==id || designer.pid!==pid) {
      designer?.read?.abort();
      stopApplication(designer?.app);
      designer={id,pid,draft:false,lost:false,writing:false,storage:restoreStorage(id,pid)};
      const restored=pending?.experiment===snapshot && pending.id===id && pending.pid===pid;
      if(restored) designer.run={state:sending ? 'sending' : 'unknown',target:pending};
      $('designerRunPaused').checked=restored && pending.paused;
      $('designerRunInteractive').checked=restored && pending.mode==='interactive';
      $('designerRunPaused').fixedChoice=false;
      $('designerValue').value='';
      $('designerPanel').hidden=false;
      inspectDesigner(designer,true);
    }
    $('designerTitle').focus({preventScroll:true});
    $('designerPanel').scrollIntoView({block:'nearest'});
  };
  $('designerClose').onclick=()=>{
    const row=designerRow(designer);
    designer.read?.abort();
    stopApplication(designer.app);
    designer.app=null;
    renderApplication(designer);
    designer=null;
    $('designerPanel').hidden=true;
    if(row) designerButton(row);
    renderOpening();
    const button=row?.querySelector('button');
    (button && !button.hidden && !button.disabled ? button : $('instanceTitle')).focus();
  };
  $('designerChannel').onchange=event=>{
    designer.channel=event.target.value;
    designer.notice='';
    designer.applied=false;
    renderDesigner();
  };
  $('designerValue').oninput=event=>{
    designer.draft=event.target.value!=='';
    designer.notice='';
    designer.applied=false;
    renderDesigner();
  };
  $('designerApply').onclick=applyDesigner;
  $('designerRefresh').onclick=()=>inspectDesigner(designer,true);
  $('designerReset').onclick=()=>{
    $('designerValue').value='';
    designer.draft=false;
    designer.notice='';
    renderDesigner();
    $('designerTitle').focus();
  };
}

function enableControls() {
  const offline=$('connection').dataset.state!=='online' || !queueId;
  const locked=offline || !!pending || sending;
  if(locked && replayChoice) dismissReplay();
  $('submitRun').disabled=$('startInteractive').disabled=locked;
  $('startPaused').disabled=locked || $('startInteractive').checked;
  $('retryCommand').hidden=!pending || sending;
  $('retryCommand').disabled=offline || staleCommand();
  $('discardCommand').hidden=sending || !staleCommand();
  if(pending && !sending) uncertain();
  $('refreshRuns').disabled=sending;
  if(designer) renderDesigner();
  const locks=[offline,locked,loading,awaitingQueue].join(',');
  for(const row of $('runs').children) {
    if(row.controlLocks===locks) continue;
    row.controlLocks=locks;
    const run=row.lastRun, interactive=run.mode==='interactive';
    const waiting=interactive && (awaitingQueue || run.scheduled!==run.confirmed);
    for(const button of row.querySelectorAll('.runActions button:not([hidden])')) {
      const {action}=button.dataset;
      const disabled=action==='result' ? offline || loading : locked || (waiting && action!=='pause');
      if(button.disabled!==disabled) button.disabled=disabled;
    }
    if(row.stimulusForm) validateStimulus(row,locked || waiting);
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

function validExperiment(r) {
  if(Object.hasOwn(r,'mode') && r.mode!=='interactive') return false;
  // The replay operator can differ from the author of the snapshot.
  if(Object.hasOwn(r,'initiatedBy') && (r.initiatedBy!=='window' ||
     (r.experiment!==snapshot && !r.replayOf))) return false;
  if(r.experiment===experiment) return !Object.hasOwn(r,'source');
  const s=r.source;
  return r.experiment===snapshot && validTarget(s) && typeof s.dirty==='boolean' && Object.keys(s).length===8;
}

function sameInputs(a,b) {
  return a.mode===b.mode && a.experiment===b.experiment &&
    (a.experiment===experiment || sameSource(a.source,b.source));
}

function sameExperiment(a,b) {
  return sameInputs(a,b) && a.initiatedBy===b.initiatedBy && sameReplayLink(a,b) &&
    a.receiptSha256===b.receiptSha256 && a.comparison===b.comparison && a.firstDifference===b.firstDifference;
}

function showSource(node,run,description) {
  const s=run.source;
  const origin=run.initiatedBy==='window' ? 'Запуск из окна Проектировщика' : 'Запуск из браузера';
  Object.assign(node.dataset,{runId:run.id,experiment:run.experiment,command:s?.command||'',
    revision:s?.revision||'',amplitude:s?.amplitude??1,initiatedBy:run.initiatedBy??'browser',mode:run.mode||'fixed',
    receipt:run.receiptSha256||'',originalReceipt:run.originalReceiptSha256||'',replayOf:run.replayOf||''});
  const prefix=run.mode==='interactive' ? 'Интерактивный режим · ' : '';
  setText(description,prefix+(s ? origin+' · снимок Fig5 · PID '+s.pid+' · амплитуда '+decimal(s.amplitude)+
    (s.dirty ? ' · с несохранёнными изменениями' : ' · без несохранённых изменений')+' · редакция '+s.revision :
    (run.replayOf ? origin+' · ' : '')+'Исходный Fig5 · амплитуда 1'));
}

function validSchedule(r) {
  const keys=['scheduled','confirmed','applied'];
  if(Object.hasOwn(r,'unconfirmed') && (r.mode!=='interactive' || r.state!=='failed' ||
     !isId(r.unconfirmed) || Number(r.unconfirmed)>r.scheduled)) return false;
  if(r.mode!=='interactive') return keys.every(key=>!Object.hasOwn(r,key));
  return keys.every(key=>Number.isInteger(r[key]) && r[key]>=0 && r[key]<=128) &&
    r.applied<=r.confirmed && r.confirmed<=r.scheduled && (!r.replayOf || r.confirmed===r.scheduled) &&
    (r.state!=='completed' || r.applied===r.scheduled);
}

function validRun(r) {
  return isId(r?.id) && validExperiment(r) && validSchedule(r) && Object.hasOwn(states,r.state) &&
    validComparison(r,r.id,r.state) && (r.state!=='completed' || r.ticks===3200) &&
    Number.isInteger(r.ticks) && r.ticks>=0 && r.targetTicks===3200 && r.ticks<=r.targetTicks &&
    typeof r.created==='string' && Number.isFinite(Date.parse(r.created)) &&
    typeof r.diagnostic==='string';
}

const validTick=tick=>Number.isInteger(tick) && tick>=0 && tick<3200;
const canStimulate=r=>!r.replayOf && r.mode==='interactive' && r.state==='paused' && r.scheduled===r.confirmed &&
  r.scheduled<128 && validTick(r.ticks);

function renderSchedule(row,run) {
  const status=row.querySelector('.scheduleStatus');
  status.hidden=run.mode!=='interactive';
  const terminal=['completed','failed','cancelled'].includes(run.state);
  if(row.stimulusForm && (status.hidden || terminal || run.replayOf)) {
    row.stimulusForm.remove();
    row.stimulusForm=null;
  }
  if(status.hidden) return;
  const {scheduled,confirmed,applied}=run;
  Object.assign(row.dataset,{scheduled,confirmed,applied});
  if(run.unconfirmed) row.dataset.unconfirmed=run.unconfirmed;
  else delete row.dataset.unconfirmed;
  const waiting=scheduled!==confirmed && !terminal;
  const note=run.unconfirmed ? 'Для команды №'+run.unconfirmed+' нет подтверждения записи. Амплитуда могла измениться.' :
    run.replayOf && !terminal ? 'Расписание первичного расчёта нельзя изменить.' :
    waiting ? messages.get('schedule_pending') :
    scheduled===128 && run.state==='paused' ? messages.get('schedule_full') : '';
  setText(status,'Команд в расписании — '+scheduled+' · подтверждено — '+confirmed+
    ' · применено — '+applied+(note ? '. '+note : ''));
  // Only paused rows need an editor. Keep any existing draft through
  // progress updates, pending confirmation and temporary disconnection.
  if(!canStimulate(run)) {
    if(row.stimulusForm) row.stimulusForm.hidden=true;
    return;
  }
  if(!row.stimulusForm) {
    const form=row.stimulusForm=$('stimulusTemplate').content.firstElementChild.cloneNode(true);
    form.setAttribute('aria-label','Изменение амплитуды для запуска №'+run.id);
    const issue=form.querySelector('.stimulusIssue');
    issue.id='stimulusIssue-'+run.id;
    for(const field of form.querySelectorAll('input')) field.setAttribute('aria-describedby',issue.id);
    status.after(form);
  }
  row.stimulusForm.hidden=false;
  row.stimulusForm.querySelector('.stimulusTick').placeholder=run.ticks+'–3199';
}

function validateStimulus(row,locked=awaitingQueue || !!pending || sending || $('connection').dataset.state!=='online') {
  const run=row.lastRun, form=row.stimulusForm;
  if(!form) return null;
  const tickField=form.querySelector('.stimulusTick'), valueField=form.querySelector('.stimulusAmplitude');
  const text=tickField.value.trim();
  const tick=/^\d{1,4}$/.test(text) ? Number(text) : null;
  const amplitude=decimalInput(valueField);
  const badTick=!validTick(tick) || tick<run.ticks, badValue=!validAmplitude(amplitude);
  tickField.disabled=valueField.disabled=locked || !canStimulate(run);
  tickField.setAttribute('aria-invalid',String(!!text && badTick));
  valueField.setAttribute('aria-invalid',String(!!valueField.value && badValue));
  setText(form.querySelector('.stimulusIssue'),text && badTick ?
    'Укажите целый номер такта от '+run.ticks+' до 3199.' :
    valueField.value && badValue ? 'Укажите амплитуду от 0 до 1.' : '');
  const button=form.querySelector('button');
  button.disabled=tickField.disabled || badTick || badValue;
  return button.disabled ? null : {tick,amplitude};
}

let replayChoice, displayedRun;
const primaryRun=r=>r?.state==='completed' && !r.replayOf && isDigest(r.receiptSha256);

function originalVerified(run,items) {
  if(!run.replayOf) return true;
  const original=items.get(run.replayOf);
  return primaryRun(original) && original.receiptSha256===run.originalReceiptSha256 &&
    original.scheduled===run.scheduled && sameInputs(original,run);
}

function displayComparison(node,description,run,verified=true) {
  const status=verified ? run.comparison : 'unavailable';
  node.dataset.comparison=status || '';
  description.hidden=!run.replayOf;
  if(!run.replayOf) {setText(description,'');return;}
  const verdict=!verified ? 'Первичная квитанция не подтверждена. Сравнение недоступно.' :
    status==='match' ? 'Журнал и все девять полей совпали с первичным расчётом.' :
    status==='different' ? 'Первое отличие от первичного расчёта — '+run.firstDifference :
    status==='pending' ? 'Сравнение с первичным расчётом после завершения.' :
    'Сравнение с первичным расчётом недоступно.';
  setText(description,'Запуск №'+run.id+' · повтор №'+run.replayOf+'. '+verdict);
}

function dismissReplay(focus=false) {
  if(!replayChoice) return;
  const {panel,button}=replayChoice;
  panel.remove();
  button.setAttribute('aria-expanded','false');
  button.removeAttribute('aria-controls');
  replayChoice=null;
  if(focus && !button.hidden) button.focus();
}

function revealReplay() {
  const panel=replayChoice?.panel, focused=document.activeElement;
  if(!panel?.contains(focused)) return;
  // Both the queue and the page can scroll. On a short screen keep the
  // active control in view without taking focus away from it on resize.
  const space=Math.min($('runs').clientHeight,document.documentElement.clientHeight);
  const target=panel.offsetHeight<=space ? panel : focused;
  target.scrollIntoView({block:'nearest',inline:'nearest'});
}

function chooseReplay(row,button) {
  const run=row.lastRun, queue=queueId;
  if(!primaryRun(run) || sending || pending || !queue || $('connection').dataset.state!=='online') return;
  if(replayChoice?.button===button) {dismissReplay(true);return;}
  dismissReplay();
  const panel=$('queueReplayTemplate').content.firstElementChild.cloneNode(true);
  const choice=replayChoice={panel,button,run,queue};
  row.append(panel);
  button.setAttribute('aria-controls',panel.id);
  button.setAttribute('aria-expanded','true');
  setText($('queueReplayTitle'),'Повторить запуск №'+run.id+' в этой очереди?');
  setText($('queueReplayPlan'),'Новый расчёт использует тот же снимок и параметры. '+
    (run.mode==='interactive' ? 'Команд в расписании — '+run.scheduled+'. Изменять их нельзя.' :
      'Амплитуда остаётся постоянной.'));
  setText($('queueReplayReceipt'),run.receiptSha256);
  const pause=$('queueReplayPaused');
  $('queueReplayCancel').onclick=()=>dismissReplay(true);
  panel.onkeydown=event=>{if(event.key==='Escape') dismissReplay(true);};
  $('queueReplayCommit').onclick=()=>{
    if(replayChoice!==choice || queueId!==queue || !primaryRun(row.lastRun) || !sameExperiment(row.lastRun,run)) return;
    dismissReplay();
    send({action:'replay',queue,command:crypto.randomUUID(),replayOf:run.id,
      originalReceiptSha256:run.receiptSha256,paused:pause.checked});
    $('commandNote').focus();
  };
  pause.focus({preventScroll:true});
  revealReplay();
}

function currentResult(run,items) {
  const fresh=items.get(run.id);
  return fresh?.state==='completed' && sameExperiment(fresh,run) && fresh.applied===run.applied &&
    originalVerified(fresh,items);
}

function renderRuns(runs,queue) {
  if(!isDigest(queue) || !Array.isArray(runs) || !runs.every(validRun) ||
     new Set(runs.map(r=>r.id)).size!==runs.length)
    throw Error();
  // Update existing controls in place so polling does not steal keyboard focus.
  const list=$('runs');
  const items=new Map(runs.map(r=>[r.id,r]));
  if(replayChoice && (queue!==replayChoice.queue || !currentResult(replayChoice.run,items))) {
    dismissReplay();
    setText($('commandNote'),'Квитанция изменилась. Выберите первичный расчёт заново.');
  }
  if(displayedRun && (queue!==queueId || !currentResult(displayedRun,items))) {
    displayedRun=null;
    pointers?.abort();
    result=draw=null;
    $('runResult').hidden=true;
    setText($('resultNote'),'Файлы результата больше не подтверждены. Проверьте очередь.');
  }
  if(queueId && queueId!==queue) {
    // IDs can occur in several workspaces. Never transfer an editor,
    // selection or result to a same-numbered run after a reconnect.
    list.replaceChildren();
    followId=null;
    setText($('resultNote'),'');
    setText($('commandNote'),'Открыта другая очередь. Проверьте задание перед отправкой команды.');
    if(designer?.run?.state==='accepted')
      designer.run={state:'rejected',note:'Запуск принят в другой рабочей области.'};
  }
  list.dataset.queue=queueId=queue;
  queueRefused=false;
  const firstView=!list.children.length;
  const current=new Map([...list.children].map(node=>[node.dataset.runId,node]));
  let follow;
  for(const [i,run] of runs.entries()) {
    const row=current.get(run.id) || $('runRow').content.firstElementChild.cloneNode(true);
    current.delete(run.id);
    if(run.id===followId) follow=row;
    if(list.children[i]!==row) list.insertBefore(row,list.children[i]||null);
    // History can be long. Do not rewrite unchanged rows at every poll.
    const previous=row.lastRun, verified=originalVerified(run,items);
    if(previous && row.originalVerified===verified && sameExperiment(previous,run) &&
        previous.state===run.state && previous.ticks===run.ticks &&
        previous.created===run.created && previous.diagnostic===run.diagnostic &&
        previous.scheduled===run.scheduled && previous.confirmed===run.confirmed && previous.applied===run.applied &&
        previous.unconfirmed===run.unconfirmed) continue;
    row.lastRun=run;
    row.originalVerified=verified;
    row.controlLocks=null;
    showSource(row,run,row.querySelector('.runSource'));
    displayComparison(row,row.querySelector('.runReplayStatus'),run,verified);
    renderSchedule(row,run);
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
      cancel:cancellable.includes(run.state), result:run.state==='completed' && verified, replay:primaryRun(run)
    };
    row.querySelector('.runActions').setAttribute('aria-label',name);
    for(const button of row.querySelectorAll('.runActions button')) button.hidden=!allowed[button.dataset.action];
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
    renderRuns(response.runs,response.queue);
    practice.observe(response.queue,response.runs);
    awaitingQueue=false;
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

function staleCommand() {
  return !!pending && (!isDigest(pending.queue) || queueRefused || (!!queueId && pending.queue!==queueId));
}

function bindDiscard() {
  const discard=document.createElement('button');
  discard.type='button';
  discard.id='discardCommand';
  discard.className='quiet';
  discard.hidden=true;
  discard.textContent='Сбросить повтор';
  discard.setAttribute('aria-describedby','commandNote');
  discard.onclick=()=>{
    if(sending || !staleCommand()) return;
    if(designer?.run?.target===pending) designer.run=null;
    remember(null);
    setText($('commandNote'),'Повтор удалён. Новых команд не отправлено. Проверьте прежнюю очередь отдельно.');
    enableControls();
    $('commandNote').focus();
  };
  $('retryCommand').after(discard);
}

function describe({action,id,paused,experiment:kind,pid,revision,amplitude,tick,mode,replayOf}) {
  if(action==='replay') return 'повтор запуска №'+replayOf+(paused ? ' с паузы' : '');
  if(action==='submit') {
    const label=kind===snapshot ? 'запуск по снимку Fig5 · PID '+pid+' · амплитуда '+decimal(amplitude)+
      ' · редакция '+revision : 'запуск исходного Fig5';
    return label+(mode==='interactive' ? ' в интерактивном режиме с паузы' : paused ? ' с паузы' : '');
  }
  if(action==='stimulate') return 'запуск №'+id+' · перед тактом '+tick+' · амплитуда '+decimal(amplitude);
  return ({pause:'пауза',resume:'продолжение',cancel:'отмена'})[action]+' для №'+id;
}

function uncertain() {
  if(staleCommand()) {
    const reason=isDigest(pending.queue) ? messages.get('workspace_changed') :
      'Сохранённая команда не содержит проверяемого адреса очереди. Повтор заблокирован.';
    setText($('commandNote'),reason+' Сброс повтора не отменяет уже переданную команду.');
    return;
  }
  setText($('commandNote'),'Нет подтверждения команды «'+describe(pending)+'». '+
    (queueId ? 'Можно повторить отправку той же команды.' : 'Проверяем адрес очереди.'));
}

function restorePending() {
  let raw;
  try {raw=sessionStorage.getItem(pendingKey);} catch {return;}
  if(raw===null) return;
  // Keep old or malformed entries blocked until explicitly dismissed.
  // In particular, never attach today's queue to an unaddressed retry.
  pending={};
  try {
    const saved=JSON.parse(raw);
    if(!uuid(saved?.command) || !isDigest(saved.queue)) return;
    const {action,id,paused}=saved, count=Object.keys(saved).length-1;
    if(action==='submit' && typeof paused==='boolean') {
      if(Object.hasOwn(saved,'mode') && (saved.mode!=='interactive' || !paused)) return;
      const size=count-(saved.mode==='interactive' ? 1 : 0);
      if((saved.experiment===experiment && size===4) ||
         (saved.experiment===snapshot && size===10 && validTarget(saved))) pending=saved;
    } else if(action==='replay' && count===5 && validReplayLink(saved) && typeof paused==='boolean') {
      pending=saved;
    } else if(action==='stimulate' && count===5 && isId(id) && validTick(saved.tick) && validAmplitude(saved.amplitude)) {
      pending=saved;
    } else if(['pause','resume','cancel'].includes(action) && isId(id) && count===3) pending=saved;
  } catch { /* Never infer a replacement command. */ }
  finally {uncertain();}
}

async function send(command) {
  if(sending || (pending && pending!==command) || !queueId || command.queue!==queueId ||
     staleCommand() || $('connection').dataset.state!=='online') return;
  stopPolling();
  const fromDesigner=command.experiment===snapshot;
  const updateRun=(state,note='',runId='')=>{
    if(!fromDesigner || designer?.run?.target!==command) return;
    Object.assign(designer.run,{state,note,runId});
  };
  updateRun('sending');
  sending=true;
  const acknowledge=practice.issued(command,!!pending);
  remember(command);
  enableControls();
  $('commandNote').textContent='Отправляем команду «'+describe(command)+'»…';
  try {
    const reply=await request('/api/runs',command);
    const replay=command.action==='replay', launch=command.action==='submit' || replay;
    // Both submit and replay allocate a new identity. A retransmission
    // may identify an already visible replay of this same receipt.
    if(!isId(reply.id) || Object.keys(reply).length!==2 ||
       (!launch && reply.id!==command.id)) throw Error();
    if(replay) {
      const known=[...$('runs').children].find(row=>row.dataset.runId===reply.id)?.lastRun;
      if(reply.id===command.replayOf || (known && !sameReplayLink(known,command))) throw Error();
    }
    acknowledge?.(reply);
    remember(null);
    if(launch) followId=reply.id;
    if(command.action==='stimulate') {
      const row=[...$('runs').children].find(item=>item.dataset.runId===reply.id);
      if(row?.stimulusForm) row.stimulusForm.querySelector('.stimulusAmplitude').value='';
    }
    const accepted='Диспетчер принял запуск №'+reply.id+
      (fromDesigner ? ' по снимку Fig5 с амплитудой '+decimal(command.amplitude)+'. Окна можно закрыть.' : '.');
    updateRun('accepted',accepted,reply.id);
    $('commandNote').textContent=replay ? 'Диспетчер принял повтор запуска №'+command.replayOf+
      '. Новый запуск №'+reply.id+'.'+(command.paused ? ' Запрошена пауза перед первым тактом.' : '') :
      command.action==='submit'
      ? accepted+(command.mode==='interactive' ? ' Дождитесь паузы в очереди.' : '')
      : command.action==='stimulate' ? 'Команда «'+describe(command)+'» передана диспетчеру. Сверьте число подтверждённых команд в очереди.'
      : 'Принята команда «'+describe(command)+'».';
  } catch(error) {
    if(error instanceof Rejection && error.code==='workspace_changed') {
      queueRefused=true;
      updateRun('unknown');
      connection('offline','Проверяем рабочую область диспетчера…');
    } else if(error instanceof Rejection) {
      remember(null);
      $('commandNote').textContent='Команда отклонена. '+error.message;
      updateRun('rejected',$('commandNote').textContent);
      if(fromDesigner && error.code==='revision_conflict' && designer?.run?.target===command &&
         designer.view?.revision===command.revision) designerFailure(designer,error.code);
    } else {
      updateRun('unknown');
      uncertain();
      connection('offline','Проверяем связь с диспетчером…');
    }
  } finally {
    sending=false;
    // A reply confirms delivery to the dispatcher. Only a fresh queue
    // snapshot can authorize the next operation on the paused worker.
    awaitingQueue=command.action==='stimulate' || command.action==='resume' || command.action==='cancel';
    enableControls();
    if(fromDesigner && active() && designer?.run?.target===command && document.activeElement===document.body)
      $('designerRunNote').focus({preventScroll:true});
    refresh();
  }
}

// The result has its own cursor, marks and pointer listeners. It only reads
// samples from the archive and never writes to the lesson's personal record.
let reference, result, peaks, draw, pointers;
let view='detail', index=895;
const scales=[...document.querySelectorAll('[data-run-zoom]')];
const peakButtons=[$('peakCsnm'),$('peakIaf')];

// The recording spans more ticks than the slider has pixels on most screens.
function bindTickJump() {
  const form=document.createElement('form'), label=document.createElement('label');
  const input=document.createElement('input'), button=document.createElement('button');
  const issue=document.createElement('p');
  form.className='stimulusForm';
  form.autocomplete='off';
  input.id='runJump';
  input.type='text';
  input.inputMode='numeric';
  input.placeholder='0–3199';
  issue.id='runJumpIssue';
  issue.className='stimulusIssue';
  issue.setAttribute('role','alert');
  input.setAttribute('aria-describedby',issue.id);
  label.append('Номер такта',input);
  button.className='quiet';
  button.type='submit';
  button.textContent='Перейти';
  form.append(label,button,issue);
  $('runCursor').parentElement.after(form);
  input.oninput=()=>{
    issue.textContent='';
    input.removeAttribute('aria-invalid');
  };
  form.onsubmit=event=>{
    event.preventDefault();
    const text=input.value.trim(), tick=Number(text);
    if(!/^[0-9]+$/.test(text) || tick>views.all.hi) {
      input.setAttribute('aria-invalid','true');
      issue.textContent='Введите целый номер такта от 0 до 3199.';
      input.focus();
      return;
    }
    const {lo,hi}=views[view];
    zoom(tick<lo || tick>hi ? 'all' : view,tick);
    $('runCursor').focus();
  };
}

function select(i) {
  const {lo,hi}=views[view];
  index=limit(i,lo,hi);
  const moment=time(index), csnm=potential(result,index,0), iaf=potential(result,index,1);
  const signal=decimal(result[index][8]);
  $('runCursor').min=lo;
  $('runCursor').max=hi;
  $('runCursor').value=index;
  $('runJump').value=index;
  $('runJump').removeAttribute('aria-invalid');
  $('runJumpIssue').textContent='';
  const a=result[index][3], b=result[index][6];
  $('runTick').textContent=index;
  $('runCsnmMarker').textContent=a;
  $('runIafMarker').textContent=b;
  $('runCursor').setAttribute('aria-valuetext','Такт '+index+', '+moment+', CSNM '+csnm+', маркер '+a+
    ', IaF '+iaf+', маркер '+b+', вход '+signal);
  $('runEarlier').disabled=index===lo;
  $('runLater').disabled=index===hi;
  $('runMoment').textContent=moment;
  $('runCsnm').textContent=csnm;
  $('runIaf').textContent=iaf;
  $('runSignal').textContent=signal;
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

function showDischarges() {
  const entries=[];
  for(const [tick,row] of result.entries()) {
    for(const [model,col] of [['CSNM',3],['IaF',6]]) {
      if(row[col]===1) entries.push({model,tick,ms:(row[0]+row[col+1])*1000});
    }
  }
  const list=$('runEvents');
  list.replaceChildren();
  $('runEventPanel').open=false;
  $('runNoEvents').hidden=entries.length!==0;
  for(const {model,tick,ms} of entries.sort((a,b)=>a.ms-b.ms)) {
    const item=document.createElement('li'), jump=document.createElement('button');
    Object.assign(item.dataset,{model,tick});
    jump.type='button';
    jump.className='link';
    jump.textContent=model+' · '+fmt(ms,6)+' мс · такт '+tick;
    jump.onclick=()=>{
      zoom('all',tick);
      $('runCursor').focus();
    };
    item.append(jump);
    list.append(item);
  }
}

function showJournal(changes) {
  const journal=$('runJournal'), list=$('runChanges');
  list.replaceChildren();
  journal.hidden=!changes;
  if(!changes) return;
  journal.open=true;
  setText($('runChangeCount'),'· '+changes.length);
  setText($('runJournalHint'),changes.length ?
    'Изменения применены перед указанными тактами. Для перехода к отсчёту выберите такт. На графике время указано на конец такта.' :
    'За время расчёта амплитуда не менялась.');
  for(const entry of changes) {
    const {completedTicks:tick,order,actor,commandId,previous,accepted}=entry;
    const item=document.createElement('li'), jump=document.createElement('button');
    Object.assign(item.dataset,{tick,order,actor,commandId,previous,accepted});
    jump.type='button';
    jump.className='link';
    jump.textContent='Такт '+tick+' · '+fmt(entry.modelTimeSeconds*1000)+' мс';
    jump.onclick=()=>{
      zoom('all',Number(tick));
      $('runCursor').focus();
    };
    const change=document.createElement('strong');
    change.textContent=decimal(previous)+' → '+decimal(accepted);
    const origin=document.createElement('span');
    origin.textContent=(actor==='replay' ? 'Повтор' : actor==='window' ? 'Окно' : 'Браузер')+
      ' · команда №'+commandId+' · порядок '+order;
    item.append(jump,change,origin);
    list.append(item);
  }
}

function showResult(reply) {
  const {id,data,matchesArchive,source}=reply;
  pointers?.abort();
  pointers=new AbortController();
  result=data.samples;
  peaks=maxima(result);
  draw=createPlot($('runPlot'),result,select,pointers.signal);
  showSource($('runResult'),reply,$('runSource'));
  displayComparison($('runResult'),$('runComparison'),reply);
  setText($('runReceipt'),reply.receiptSha256);
  setText($('runOriginalReceipt'),reply.originalReceiptSha256 || '');
  $('runOriginalReceipt').parentElement.hidden=!reply.replayOf;
  $('runReceipts').open=false;
  showJournal(reply.changes);
  showDischarges();
  $('runTitle').textContent='Результат запуска №'+id+' · Fig5';
  $('runMatch').dataset.match=String(matchesArchive);
  $('runMatch').textContent=matchesArchive ? 'Значения совпадают с архивом в пределах допуска.' :
    !reply.mode && source && source.amplitude!==1 ? 'Значения отличаются от архива. В архиве амплитуда равна 1, в снимке — '+
      decimal(source.amplitude)+'.' : 'Значения отличаются от архива.';
  $('runScope').hidden=!source && !reply.mode && !reply.replayOf;
  if(reply.replayOf) setText($('runScope'),'Здесь числа сравниваются с архивом статьи. Сопоставление с запуском №'+
    reply.replayOf+' приведено над графиком. Повтор не меняет отметки в упражнении.');
  else if(reply.mode==='interactive') setText($('runScope'),'С исходным Fig5 сравниваются только числа. Интерактивный расчёт не подтверждает воспроизведение статьи и не меняет отметки в упражнении.');
  else if(source) setText($('runScope'),'Сравниваются только числа. Расчёт по снимку не подтверждает воспроизведение статьи и не меняет отметки в упражнении.');
  peakButtons.forEach((b,k)=>{b.querySelector('strong').textContent=time(peaks[k]);});
  $('runDelay').textContent=fmt((peaks[1]-peaks[0])/8)+' мс';
  $('runResult').hidden=false;
  zoom('window',peaks[0]);
  if(active()) $('runTitle').focus();
}

// The journal is in application order. IDs reflect submission order, which
// may differ across ticks. Even a write of the existing value needs a row.
function pulses(run,changes) {
  let value=run.source?.amplitude??1;
  const pair=[value,value];
  if(!Array.isArray(changes) || changes.length!==run.applied) return null;
  const seen=new Set(), channel=run.source ? changes[0]?.channelId : '1';
  let tick=-1, order=-1, previousId=0;
  for(const entry of changes) {
    if(!entry || Object.keys(entry).length!==10 || entry.runId!==run.id ||
       !isId(entry.commandId) || Number(entry.commandId)>changes.length || seen.has(entry.commandId) ||
       !isId(entry.channelId) || entry.channelId!==channel ||
       (run.replayOf ? entry.actor!=='replay' : !['browser','window'].includes(entry.actor)) ||
       entry.target?.object!=='PGenerator' ||
       entry.target.parameter!=='Amplitude' || entry.target.unit!=='1' || Object.keys(entry.target).length!==3 ||
       entry.previous!==value || !validAmplitude(entry.accepted)) return null;
    const n=Number(entry.completedTicks);
    if(!validTick(n) || String(n)!==entry.completedTicks || n<tick || (n===tick && Number(entry.commandId)<=previousId) ||
       !Number.isFinite(entry.modelTimeSeconds) || Math.abs(entry.modelTimeSeconds-n/8000)>1e-12) return null;
    order=n===tick ? order+1 : 0;
    if(entry.order!==String(order)) return null;
    seen.add(entry.commandId);
    previousId=Number(entry.commandId);
    tick=n;
    value=entry.accepted;
    if(tick<=800) pair[0]=value;
    if(tick<=2400) pair[1]=value;
  }
  return pair;
}

function validResult(reply,run) {
  if(reply.id!==run.id || !validExperiment(reply) || !validComparison(reply,reply.id,'completed') ||
     !sameExperiment(reply,run) ||
     typeof reply.matchesArchive!=='boolean' || !validFig5(reply.data,'run')) return false;
  if(!reply.data.samples.every(row=>[3,6].every(col=>
    (row[col]===0 && row[col+1]===-1) || (row[col]===1 && row[col+1]>=0 && row[col+1]<=1/8000)))) return false;
  const amplitude=run.source?.amplitude??1;
  if(!run.mode && Object.hasOwn(reply,'changes')) return false;
  const pair=run.mode==='interactive' ? pulses(run,reply.changes) : [amplitude,amplitude];
  if(!pair || (reply.matchesArchive && pair.some(value=>value!==1))) return false;
  return reply.data.samples.every((r,i)=>{
    const expected=i>=800 && i<808 ? pair[0] : i>=2400 && i<2408 ? pair[1] : 0;
    return r[8]===expected;
  });
}

async function openResult(run) {
  if(loading) return;
  const id=run.id, queue=queueId;
  loading=true;
  enableControls();
  $('resultNote').textContent='Читаем результат запуска №'+id+'…';
  $('runResult').hidden=true;
  displayedRun=null;
  try {
    const reply=await request('/api/runs/'+id+'/result');
    if(queue!==queueId) return;
    const items=new Map([...$('runs').children].map(row=>[row.dataset.runId,row.lastRun]));
    if(!currentResult(run,items) || !validResult(reply,run))
      throw new Rejection('Проверьте источник, квитанцию и запись сигнала. Данные не прошли сверку.');
    displayedRun=run;
    showResult(reply);
    observeResult(queue,run,reply).catch(practiceError);
    $('resultNote').textContent='';
  } catch(error) {
    if(queue!==queueId) return;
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
  bindDiscard();
  bindDesigner();
  bindLab();
  bindPractice();
  bindOpening();
  bindInteractive($('startInteractive'),$('startPaused'),$('interactiveHint'));
  restorePending();
  $('submitRun').onclick=()=>send({action:'submit',command:crypto.randomUUID(),experiment,queue:queueId,
    ...launchOptions($('startInteractive'),$('startPaused'))});
  $('retryCommand').onclick=()=>{if(pending) send(pending);};
  $('refreshRuns').onclick=refresh;
  window.addEventListener('resize',revealReplay);
  $('runs').onclick=e=>{
    const button=e.target.closest('.runActions button');
    if(!button || button.disabled || button.hidden) return;
    const {action}=button.dataset, row=button.closest('li'), run=row.lastRun;
    if(action==='replay') chooseReplay(row,button);
    else if(action==='result') openResult(run);
    else send({action,command:crypto.randomUUID(),id:run.id,queue:queueId});
  };
  $('runs').oninput=e=>{
    if(e.target.closest('.stimulusForm')) validateStimulus(e.target.closest('li'));
  };
  $('runs').onsubmit=e=>{
    e.preventDefault();
    const row=e.target.closest('li'), values=validateStimulus(row);
    if(values) send({action:'stimulate',id:row.lastRun.id,command:crypto.randomUUID(),queue:queueId,...values});
  };
  $('backToQueue').onclick=()=>$('queueTitle').focus();
  bindTickJump();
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
    hidePractice();
    if(active()) showInstances('loading','Запрашиваем сведения об окнах…');
    else syncLab();
    pollInstances();
    if(opening && active() && !openConfirm) checkOpening();
    if(designer?.app) {
      stopApplication(designer.app);
      if(active()) readApplication(designer);
    }
    if(!active()) {stopPolling();return;}
    connection('connecting');
    refresh();
  }
  window.addEventListener('hashchange',visibility);
  document.addEventListener('visibilitychange',visibility);
  visibility();
}
