// Only an explicit inspection may contact a compute server. The list is local.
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
  ['server_timeout','Сервер не ответил вовремя. Проверьте связь и повторите проверку.'],
  ['access_denied','Нет доступа к этому серверу. Обратитесь к администратору.']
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
                       'compatible','missing','platform','qt','binding']) &&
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
  result.hidden=false;
  status(value.compatible?'compatible':'incompatible',
    'Сервер «'+title+'» '+(value.compatible?'прошёл проверку для Fig5.':'не поддерживает все компоненты Fig5.'));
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
