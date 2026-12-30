import {createPlot, views, time, potential, fmt, limit, maxima, labels, validFig5} from './plot.js';

const $ = id => document.getElementById(id);
const buttons = [...document.querySelectorAll('[data-mark]')];
const scales = [...document.querySelectorAll('[data-zoom]')];
const key = 'NeuroModeler.lesson.fig5.v1';
const initial = () => ({view:'detail',index:895,marks:[null,null],measure:false,interpret:false});
const validMark = v => Number.isInteger(v) && v>=views.window.lo && v<=views.window.hi;
let data, draw, peaks;
let state = initial();

function warn(text) {
  $('warning').textContent=text;
  $('warning').hidden=false;
}
function restore() {
  try {
    const saved=JSON.parse(localStorage.getItem(key));
    if(!saved) return;
    if(!Object.hasOwn(views,saved.view) || !Array.isArray(saved.marks) || saved.marks.length!==2 ||
       !saved.marks.every(v=>v===null||validMark(v)) || !Number.isInteger(saved.index) ||
       saved.index<views[saved.view].lo || saved.index>views[saved.view].hi ||
       typeof saved.measure!=='boolean' || typeof saved.interpret!=='boolean') throw Error();
    state=saved;
  } catch {
    warn('Не удалось прочитать личные результаты. Упражнение доступно с начала.');
  }
}
function skills() {
  $('skillMeasure').textContent=state.measure?'Подтверждено':'Ещё не проверено';
  $('skillInterpret').textContent=state.interpret?'Подтверждено':'Ещё не проверено';
}
function save() {
  skills();
  try {localStorage.setItem(key,JSON.stringify(state));}
  catch {warn('Браузер запретил сохранение. Результаты доступны до закрытия страницы.');}
}
function select(index, persist=true) {
  if(!data) return;
  const {lo,hi}=views[state.view];
  state.index=limit(index,lo,hi);
  const i=state.index;
  $('cursor').min=lo;
  $('cursor').max=hi;
  $('cursor').value=i;
  $('earlier').disabled=i===lo;
  $('later').disabled=i===hi;
  $('moment').textContent=time(i);
  $('csnm').textContent=potential(data,i,0);
  $('iaf').textContent=potential(data,i,1);
  $('cursor').setAttribute('aria-valuetext',time(i)+', CSNM '+potential(data,i,0)+', IaF '+potential(data,i,1));
  draw(state.view,i,state.marks);
  if(persist)save();
}
function zoom(name,persist=true) {
  state.view=name;
  for(const item of scales) item.setAttribute('aria-pressed',String(item.dataset.zoom===name));
  const {lo,hi}=views[name];
  const outside=state.index<lo || state.index>hi;
  select(outside?895:state.index,persist);
}
function marks() {
  const count=state.marks.filter(m=>m!==null).length;
  $('count').textContent=count+' из 2';
  buttons.forEach((b,k)=>{
    const m=state.marks[k];
    b.dataset.saved=String(m!==null);
    b.querySelector('strong').textContent=m===null?'Отметить':time(m);
    b.setAttribute('aria-label',m===null?'Отметить '+labels[k]:'Заменить отметку '+labels[k]+', '+time(m));
  });
  $('check').disabled=!data||count!==2;
  $('clear').disabled=!count;
  $('delay').textContent=count===2?fmt((state.marks[1]-state.marks[0])/8)+' мс':'—';
  if(draw)draw(state.view,state.index,state.marks);
}
function feedback(text,ok=false) {
  $('feedback').textContent=text;
  $('feedback').dataset.ok=String(ok);
}
function mark(k) {
  if(!data) return;
  if(!validMark(state.index)){
    feedback('Указатель вне интервала упражнения. Выберите участок 105–200 мс.');
    return;
  }
  state.marks[k]=state.index;
  marks();save();feedback('');
}
function check() {
  if(!data || !state.marks.every(validMark))return;
  const hints=[];
  for(const [k,m] of state.marks.entries()) {
    if(m===peaks[k]) continue;
    const distance=Math.abs(peaks[k]-m);
    hints.push(labels[k]+(distance===1?' — сдвиньте отметку на один такт ':' — ищите максимум ')+
      (m<peaks[k]?'правее.':'левее.'));
  }
  if(hints.length){feedback(hints.join(' '));return;}
  state.measure=true;
  feedback('Измерение верно. У CSNM максимум наступает на '+fmt((peaks[1]-peaks[0])/8)+
    ' мс раньше. Это разность времён максимумов восстановления после разряда.',true);
  save();
}
function page(moveFocus=false) {
  const hash=location.hash.slice(1);
  const name=['course','fig5','help','control'].includes(hash)?hash:'fig5';
  document.querySelectorAll('.page').forEach(section=>{section.hidden=section.id!==name;});
  document.querySelectorAll('nav a').forEach(link=>{
    if(link.hash==='#'+name)link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  });
  document.title=$(name).querySelector('h1').textContent+' · NeuroModeler';
  if(moveFocus){$('main').focus({preventScroll:true});window.scrollTo(0,0);}
  if(name==='fig5'&&draw)draw(state.view,state.index,state.marks);
}

$('question').addEventListener('submit',e=>{
  e.preventDefault();
  const choice=new FormData(e.target).get('claim');
  const explanations={
    record:'Верно. Коэффициенты воздействия различаются. Для проверки влияния только одного механизма нужны дополнительные эксперименты.',
    all:'Здесь сопоставлены две модели с выбранными параметрами. Для обобщения нужны другие конфигурации и данные.',
    spike:'Интервал начинается после первого разряда. Для времени разряда нужно исследовать предшествующий участок записи.'
  };
  $('answer').textContent=explanations[choice]||'Выберите один из выводов.';
  $('answer').dataset.ok=String(choice==='record');
  if(choice==='record'){state.interpret=true;save();}
});
$('about').onclick=()=>$('source').showModal();
$('dismiss').onclick=()=>$('source').close();
$('tips').onclick=()=>{
  $('tip').hidden=!$('tip').hidden;
  $('tips').setAttribute('aria-expanded',String(!$('tip').hidden));
};
$('check').onclick=check;
$('clear').onclick=()=>{state.marks=[null,null];marks();save();feedback('');};
$('reset').onclick=()=>$('confirm').showModal();
$('cancel').onclick=()=>$('confirm').close();
$('forget').onclick=()=>{
  state=initial();
  try {localStorage.removeItem(key);} catch {warn('Не удалось удалить данные из хранилища браузера.');}
  $('question').reset();$('answer').textContent='';feedback('');
  skills();marks();zoom(state.view,false);$('confirm').close();
};
$('cursor').oninput=e=>select(Number(e.target.value));
$('earlier').onclick=()=>select(state.index-1);
$('later').onclick=()=>select(state.index+1);
buttons.forEach((b,k)=>{b.onclick=()=>mark(k);});
scales.forEach(b=>{b.onclick=()=>zoom(b.dataset.zoom);});
window.addEventListener('hashchange',()=>page(true));

const dispatchEnabled=document.documentElement.dataset.dispatch==='on';
if(dispatchEnabled) {
  $('archiveOnly').hidden=true;
  $('sessionTitle').textContent='Управление расчётами';
  $('control').classList.remove('prose');
}
restore();skills();page();
$('address').textContent=location.host;
const controls=[...buttons,...scales,$('cursor'),$('later'),$('earlier')];
controls.forEach(b=>{b.disabled=true;});
async function openArchive() {
  try {
    const response=await fetch('/archive/Fig5.json');
    if(!response.ok)throw Error();
    const archive=await response.json();
    if(!validFig5(archive,'archive')) throw Error();
    data=archive.samples;
    peaks=maxima(data);
    draw=createPlot($('plot'),data,select);
    $('loading').hidden=true;
    $('archiveState').textContent='Fig5 · 3 200 тактов';
    controls.forEach(b=>{b.disabled=false;});
    zoom(state.view,false);marks();
    if(state.measure&&state.marks.every((m,k)=>m===peaks[k])) check();
    new ResizeObserver(()=>draw(state.view,state.index,state.marks)).observe($('plot'));
  } catch {
    $('archiveState').textContent='Запись не прочитана';
    $('loading').hidden=false;
    $('loading').textContent='График недоступен';
    controls.forEach(b=>{b.disabled=true;});
    $('check').disabled=true;
    warn('Не удалось открыть запись Fig5. Проверьте локальный сервис и обновите страницу.');
  }
}
const archiveReady=openArchive().then(()=>data);
if(dispatchEnabled) {
  import('./dispatch.js').then(module=>module.start(archiveReady)).catch(()=>{
    warn('Не удалось подключить управление расчётами. Обновите страницу.');
  });
}
