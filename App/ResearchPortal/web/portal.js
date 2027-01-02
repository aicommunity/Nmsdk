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
// A publication may be installed without the control page. Create its
// links only once the workspace UI has loaded, never submit a command here.
function articleRoutes() {
  const workspace=$('control') && document.documentElement.dataset.dispatch==='on';
  const reader=$('control')
    ? 'Портал открыт для чтения. Для работы с запусками выберите в мастере после проверки установки «Открыть портал с локальным практикумом», если этот режим доступен.'
    : 'Доступен архив. Для собственных запусков добавьте в мастере установки компонент «Управление расчётами» и откройте портал с локальным практикумом.';
  $('irisAccess').textContent=workspace?'':reader;
  $('irisAccess').hidden=Boolean(workspace);
  for(const block of document.querySelectorAll('[data-fig-runs]')) {
    if(!workspace || $('dispatch').hidden) {
      block.hidden=Boolean(workspace);
      block.querySelector('p').textContent=workspace?'':reader;
      continue;
    }
    block.hidden=false;
    block.querySelector('p').textContent='В очереди выберите «Открыть результат» у завершённого расчёта. Для сверки с архивом используйте исходный Fig5 без вмешательств. Переход к очереди не запускает расчёт.';
    const link=block.querySelector('a') ?? document.createElement('a');
    link.className='quiet';
    link.href='#control';
    link.textContent='Результаты и запуск Fig5 →';
    block.append(link);
  }
}
articleRoutes();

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
const irisKey='NeuroModeler.lesson.iris2022.v1';
let irisModule, serverModule, archivePractice;
const pageStyles=new Map();
function loadStyle(path) {
  if(!pageStyles.has(path)) {
    pageStyles.set(path,new Promise((resolve,reject)=>{
      const link=document.createElement('link');
      link.rel='stylesheet';
      link.href=path;
      link.onload=resolve;
      link.onerror=()=>{link.remove();pageStyles.delete(path);reject(Error());};
      document.head.append(link);
    }));
  }
  return pageStyles.get(path);
}
function loadIris() {
  return import('./iris.js').then(module=>{
    irisModule=module;
    module.observeArchive(archivePractice);
    return module;
  });
}
function openIris() {
  Promise.all([loadIris(),loadStyle('/iris.css')]).then(([module])=>module.start()).catch(()=>{
    warn('Не удалось открыть разбор Iris2022. Проверьте локальный сервис и обновите страницу.');
  });
}
function openServers() {
  Promise.all([import('./network.js'),loadStyle('/network.css')]).then(([module])=>{
    serverModule=module;
    if(!$('servers').hidden) module.open(dispatchEnabled);
  }).catch(()=>{
    $('serverStatus').textContent='Не удалось открыть список серверов. Обновите страницу.';
  });
}
function restoreIrisSkills() {
  try {
    if(localStorage.getItem(irisKey)!==null)
      loadIris().then(module=>module.summary()).catch(()=>warn('Не удалось прочитать результаты Iris2022.'));
  } catch { warn('Личные результаты Iris2022 недоступны для этого адреса.'); }
}

let guide;
function page(moveFocus=false) {
  const requested=location.hash.slice(1);
  const hash=requested.startsWith('course/')?'course':requested;
  const name=hash==='components'||hash.startsWith('components/')||hash.startsWith('components?') ? 'components' :
    hash==='research'||hash.startsWith('research/') ? 'research' :
    hash.startsWith('help/') ? 'help' : ['course','fig5','fig5-signals','iris2022','help','control','servers'].includes(hash)?hash:'fig5';
  document.querySelectorAll('.page').forEach(section=>{section.hidden=section.id!==name;});
  const paper=['fig5','fig5-signals','iris2022','research'].includes(name);
  $('papers').hidden=!paper;
  document.querySelectorAll('#papers a').forEach(link=>{
    if(paper && link.hash===(name==='research'?'#research':name==='iris2022'?'#iris2022':'#fig5'))link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  });
  document.querySelectorAll('nav a').forEach(link=>{
    if(link.hash===(paper?'#fig5':name==='servers'?'#control':name==='components'?'#help':'#'+name))link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  });
  document.title=$(name).querySelector('h1').textContent+' · NeuroModeler';
  if(moveFocus){$('main').focus({preventScroll:true});window.scrollTo(0,0);}
  if(name==='fig5'&&draw)draw(state.view,state.index,state.marks);
  if(name==='fig5-signals') signals?.redraw();
  if(name==='iris2022') openIris();
  if(name==='research') {
    Promise.all([import('./research.js'),loadStyle('/research.css')])
      .then(([module])=>module.show(hash,moveFocus))
      .catch(()=>{
        if(location.hash.slice(1)===hash && !$('research').hidden)
          $('researchBody').textContent='Не удалось прочитать каталог публикаций. Обновите страницу.';
      });
  }
  if(name==='servers') openServers();
  else serverModule?.close();
  if(name==='course') {
    restoreIrisSkills();
    $('courseArchive').hidden=requested!=='course';
    Promise.all([import('./course.js'),loadStyle('/course.css')])
      .then(([module])=>{
        archivePractice=module.archivePractice;
        irisModule?.observeArchive(archivePractice);
        return module.show(requested,moveFocus,archiveReady);
      })
      .catch(()=>{
        if(location.hash.slice(1)===requested && !$('course').hidden)
          $('courseBody').textContent='Не удалось открыть курс. Проверьте комплект портала и обновите страницу.';
      });
  }
  if(name==='components') {
    Promise.all([import('./components.js'),loadStyle('/components.css')])
      .then(([module])=>module.show(hash,moveFocus))
      .catch(()=>{
        if(location.hash.slice(1)===hash && !$('components').hidden)
          $('componentsBody').textContent='Не удалось открыть справочник компонентов. Обновите страницу.';
      });
  }
  if(name==='help') {
    (guide ??= import('./guide.js')).then(m=>m.show(hash,moveFocus)).catch(()=>{
      $('guideStatus').textContent='Не удалось открыть справку. Обновите страницу.';
    });
  } else if($('guideFigure').open) $('guideFigure').close();
}

// A sample reports the potential at t1. The event offset is relative to t0,
// in seconds. The absence sentinel is not a negative duration.
const signalsKey='NeuroModeler.lesson.fig5.signals.v1';
let signals;

function measureSignals(rows) {
  const pulses=[], events=[[],[]], columns=[2,5];
  for(const [i,row] of rows.entries()) {
    const level=row[8];
    if(level!==0 && level!==1) throw Error();
    if(level===1) {
      if(!i || !rows[i-1][8]) pulses.push({start:i});
      pulses.at(-1).end=i;
    }
    for(const [k,col] of columns.entries()) {
      const marker=row[col+1], offset=row[col+2];
      if(marker===0 && offset===-1) continue;
      if(marker!==1 || offset<0 || offset>1/8000) throw Error();
      events[k].push({tick:i,ms:(row[0]+offset)*1000});
    }
  }
  if(pulses.length!==2 || pulses.some(({start,end},n)=>start!==800+1600*n || end-start!==7))
    throw Error();
  for(const [n,p] of pulses.entries()) {
    p.begin=rows[p.start][0]*1000;
    p.duration=rows[p.end][1]*1000-p.begin;
    const left=views.window.lo+n*1600, right=views.window.hi+n*1600;
    p.responses=columns.map((col,k)=>{
      const spike=events[k][n];
      if(events[k].length!==2 || spike.ms<(p.start/8)-1e-9 ||
         (n===0 && spike.ms>=pulses[1].start/8-1e-9)) throw Error();
      let peak=left;
      for(let i=left+1;i<=right;++i) if(rows[i][col]>rows[peak][col]) peak=i;
      return {spike,peak,ms:rows[peak][1]*1000};
    });
  }
  return pulses;
}

function signalReader(archive,pulses) {
  const rows=archive.samples, view=$('signalView'), slider=$('signalSlider');
  const svg=$('signalPlot'), field=$('signalTick');
  const spans={all:[0,400],first:[99,105],early:[105,200],second:[299,305],late:[305,400]};
  let tick=799, x, fromX;
  function redraw() {
    const w=svg.clientWidth;
    if(!w) return;
    const [a,b]=spans[view.value], left=48, right=w-16;
    const lo=Number(slider.min), hi=Number(slider.max);
    x=ms=>left+(ms-a)*(right-left)/(b-a);
    fromX=pos=>Math.round(8*(a+(pos-left)*(b-a)/(right-left)))-1;
    svg.setAttribute('viewBox','0 0 '+w+' 221');
    let paths='<title>Генератор, потенциалы и маркеры разряда</title>';
    for(const ms of [a,(a+b)/2,b]) {
      const pos=x(ms);
      paths+='<path stroke="#dbe4e2" d="M'+pos+' 17 V190"/>'+
        '<text x="'+pos+'" y="208" text-anchor="middle">'+fmt(ms,Number.isInteger(ms)?0:1)+'</text>';
    }
    paths+='<text x="0" y="208">мс</text><text x="0" y="30">Вход</text>'+
      '<path stroke="#849f9a" d="M'+left+' 37 H'+right+'"/>';
    for(const p of pulses) {
      if(p.begin>b || p.begin+p.duration<a) continue;
      paths+='<rect x="'+x(p.begin)+'" y="17" width="'+(x(p.begin+p.duration)-x(p.begin))+
        '" height="20" fill="#42636b" stroke="#42636b"/>';
    }
    let min=Infinity, max=-Infinity;
    for(let i=lo;i<=hi;i++) {
      min=Math.min(min,rows[i][2],rows[i][5]);
      max=Math.max(max,rows[i][2],rows[i][5]);
    }
    for(const [k,col] of [2,5].entries()) {
      const base=114+74*k, color=k?'#c65427':'#087968';
      let curve='';
      for(let i=lo;i<=hi;i++) {
        const y=base-50*(rows[i][col]-min)/(max-min||1);
        curve+=(i===lo?'M':'L')+x(rows[i][1]*1000).toFixed(2)+' '+y.toFixed(2);
      }
      paths+='<text x="0" y="'+(base-20)+'">'+labels[k]+'</text>'+
        '<path fill="none" stroke="'+color+'" stroke-width="2" stroke-dasharray="'+(k?'6 3':'none')+'" d="'+curve+'"/>';
      for(const p of pulses) {
        const spike=p.responses[k].spike;
        if(spike.ms>=a && spike.ms<=b) {
          paths+='<path data-tick="'+spike.tick+'" fill="'+color+'" cursor="pointer" stroke="transparent" stroke-width="8" '+
            'd="M'+x(spike.ms)+' '+(base-68)+' l5 5 -5 5 -5 -5 Z"/>';
        }
      }
    }
    svg.innerHTML=paths+'<path id="signalPointer" pointer-events="none" stroke="#183b42" stroke-dasharray="3 2" d="M0 10 V190"/>';
    pointer();
  }
  function pointer() {
    if(x) $('signalPointer').setAttribute('transform','translate('+x(rows[tick][1]*1000)+',0)');
  }
  function selectTick(n) {
    tick=limit(n,Number(slider.min),Number(slider.max));
    const row=rows[tick];
    field.value=slider.value=tick;
    $('signalIssue').textContent='';
    field.removeAttribute('aria-invalid');
    $('signalBack').disabled=tick===Number(slider.min);
    $('signalNext').disabled=tick===Number(slider.max);
    const start=fmt(row[0]*1000)+' мс', end=fmt(row[1]*1000)+' мс';
    $('signalT0').textContent=start;
    $('signalT1').textContent=end;
    $('signalPulse').textContent=row[8];
    const spoken=['Такт '+tick,'начало '+start,'конец '+end,'вход '+row[8]];
    for(const [k,name] of ['csnm','iaf'].entries()) {
      const col=2+3*k, marker=row[col+1], text=potential(rows,tick,k);
      const offset=marker?fmt(row[col+2]*1000,9)+' мс':'нет';
      $(name+'Potential').textContent=text;
      $(name+'Marker').textContent=marker;
      $(name+'Marker').dataset.event=String(marker===1);
      $(name+'Offset').textContent=offset;
      spoken.push(labels[k]+' '+text+', маркер '+marker+', смещение '+offset);
    }
    slider.setAttribute('aria-valuetext',spoken.join(', '));
    $('signalRaw').textContent=archive.columns.map((label,j)=>label+' = '+row[j]).join('\n');
    pointer();
  }
  function setView(name,n) {
    view.value=name;
    const [a,b]=spans[name];
    slider.min=Math.max(0,a*8-1);
    slider.max=b*8-1;
    selectTick(n);
    redraw();
  }
  view.onchange=()=>{
    const [a,b]=spans[view.value];
    setView(view.value,tick<a*8-1 || tick>b*8-1 ? a*8-1 : tick);
  };
  const reading=e=>archivePractice?.sample(e,archive,pulses,tick,view.value);
  slider.oninput=()=>selectTick(Number(slider.value));
  $('signalBack').onclick=()=>selectTick(tick-1);
  $('signalNext').onclick=()=>selectTick(tick+1);
  svg.onclick=e=>{
    // A diamond belongs to the event's enclosing tick. Its nearest t1 can be the previous tick.
    const marker=e.target.closest('[data-tick]');
    if(marker) selectTick(Number(marker.dataset.tick));
    else if(fromX) selectTick(fromX(e.clientX-svg.getBoundingClientRect().left));
  };
  for(const [node,event] of [[slider,'input'],[$('signalBack'),'click'],[$('signalNext'),'click'],[svg,'click']])
    node.addEventListener(event,reading);
  $('signalSeek').onsubmit=e=>{
    e.preventDefault();
    const text=field.value.trim(), value=Number(text);
    if(!/^\d{1,4}$/.test(text) || value>=rows.length) {
      field.setAttribute('aria-invalid','true');
      $('signalIssue').textContent='Введите целый номер такта от 0 до 3199.';
      return;
    }
    if(value>=Number(slider.min) && value<=Number(slider.max)) selectTick(value);
    else setView(Object.keys(spans).find(key=>key!=='all' && value>=spans[key][0]*8-1 && value<spans[key][1]*8)||'all',value);
    reading(e);
  };
  new ResizeObserver(redraw).observe(svg);
  function reset() {
    $('signalRecord').open=false;
    setView('first',799);
  }
  reset();
  return {redraw,reset};
}

function signalExercise(archive) {
  const pulses=measureSignals(archive.samples), reader=signalReader(archive,pulses);
  const form=$('signalAnswers'), task=$('signalTask'), output=$('signalFeedback');
  const groups={pulse:[],event:[],peak:[],claim:[]};
  const names=Object.keys(groups);
  let credit={};
  function add(name,id,label,caption,correct,kind='clock') {
    const node=document.createElement('label'), title=document.createElement('span');
    const field=document.createElement('input');
    title.textContent=label+' · '+caption;
    field.id=id;
    field.inputMode=kind==='tick'?'numeric':'decimal';
    field.setAttribute('aria-describedby','signalFormat');
    node.append(title,field);
    $(name+'Study').querySelector('.signalFields').append(node);
    groups[name].push({field,correct,kind,label});
  }
  for(const [n,pulse] of pulses.entries()) {
    const suffix='0'+(n+1), title='Импульс '+(n+1);
    add('pulse','pulseStart'+suffix,title,'начало, мс',pulse.begin);
    add('pulse','pulseLength'+suffix,title,'длительность, мс',pulse.duration);
    for(const [k,r] of pulse.responses.entries()) {
      const id=labels[k]+suffix, event=title+' · '+labels[k];
      add('event','eventTick'+id,event,'такт',r.spike.tick,'tick');
      add('event','eventTime'+id,event,'время, мс',r.spike.ms,'spike');
      add('peak','peakTime'+id,labels[k],(n?'305–400':'105–200')+' мс',r.ms);
    }
  }
  function valid(item,text) {
    if(typeof text!=='string') return false;
    if(item.kind==='tick') return /^\d{1,4}$/.test(text) && Number(text)===item.correct;
    if(!/^\d{1,3}(?:[.,]\d{1,16})?$/.test(text)) return false;
    return Math.abs(Number(text.replace(',','.'))-item.correct)<=(item.kind==='spike'?5e-7:1e-9);
  }
  function skills() {
    for(const name of names) {
      const node=$('skill'+name[0].toUpperCase()+name.slice(1));
      node.textContent=credit[name]?'Подтверждено':'Ещё не проверено';
    }
    $('signalCount').textContent=Object.keys(credit).length+' из '+names.length;
  }
  function restoreCredits() {
    try {
      const saved=JSON.parse(localStorage.getItem(signalsKey));
      if(!saved) return;
      for(const name of names) {
        const values=saved[name], items=groups[name];
        if(name==='claim') {
          if(values==='marker') {
            form.elements.evidence.value=values;
            credit[name]=values;
          }
        } else if(Array.isArray(values) && items.length===values.length && items.every((f,i)=>valid(f,values[i]))) {
          items.forEach((f,i)=>{f.field.value=values[i];});
          credit[name]=values;
        }
      }
    } catch {warn('Не удалось прочитать результаты анализа сигналов. Можно выполнить задания заново.');}
  }
  function feedback(text='',ok=false) {
    output.textContent=text;
    output.dataset.ok=String(ok);
    $('signalContinue').hidden=!ok || task.value==='claim';
  }
  function choose(name) {
    task.value=name;
    for(const other of names) $(other+'Study').hidden=other!==name;
    $('signalFormat').hidden=name==='claim';
    feedback();
  }
  function differences(event) {
    return pulses.map(p=>{
      const [a,b]=p.responses.map(r=>event?r.spike.ms:r.ms);
      return fmt(b-a,event?6:3)+' мс';
    });
  }
  const [firstEvent,secondEvent]=differences(true);
  const [firstPeak,secondPeak]=differences(false);
  const success={
    pulse:'Оба импульса занимают по восемь тактов. Последний ненулевой такт входит в длительность.',
    event:'Вы нашли четыре разряда. После первого импульса IaF разрядился на '+firstEvent+' позже CSNM, после второго — на '+secondEvent+' позже.',
    peak:firstPeak===secondPeak?'В обоих интервалах максимум IaF наступил на '+firstPeak+' позже максимума CSNM.':
      'Максимум IaF наступил позже максимума CSNM в первом интервале на '+firstPeak+', во втором — на '+secondPeak+'.',
    claim:'Верно. Максимум характеризует потенциал в выбранном интервале. О разряде сообщает отдельный маркер. Его время определяется по смещению от начала такта.'
  };
  task.onchange=()=>choose(task.value);
  form.oninput=e=>{
    e.target.removeAttribute('aria-invalid');
    feedback();
  };
  $('signalContinue').onclick=()=>{
    choose(names[names.indexOf(task.value)+1]);
    task.focus();
  };
  form.onsubmit=e=>{
    e.preventDefault();
    const name=task.value, items=groups[name];
    let values;
    if(name==='claim') {
      values=form.elements.evidence.value;
      if(values!=='marker') {
        feedback(values==='highest'?'Проверьте маркер в такте максимума и в такте разряда. Совпадают ли эти такты?' :
          values==='input'?'Входной импульс сам по себе не доказывает, что в модели произошёл разряд. Исследуйте выходы модели.':'Выберите один ответ.');
        return;
      }
    } else {
      values=items.map(f=>f.field.value.trim());
      let first;
      for(const [i,item] of items.entries()) {
        const ok=valid(item,values[i]);
        item.field.setAttribute('aria-invalid',String(!ok));
        if(!ok && !first) first=item;
      }
      if(first) {
        const hint=name==='pulse'?'Сравните начало первого и конец последнего такта с единичным входом.':
          first.kind==='tick'?'Нужен целый номер первого такта с маркером 1 после начала этого импульса.':
          first.kind==='spike'?'Прибавьте смещение к t₀ в миллисекундах и округлите только сумму до шестого знака.':
          'Выберите максимум в указанном интервале и прочитайте t₁, время конца такта.';
        feedback(first.label+'. '+hint);
        first.field.focus();
        return;
      }
    }
    if(name==='peak') archivePractice?.peak(e,items.map(f=>f.field),archive,pulses);
    credit[name]=values;
    skills();
    feedback(success[name],true);
    try {localStorage.setItem(signalsKey,JSON.stringify(credit));}
    catch {warn('Браузер запретил сохранение. Результаты доступны до закрытия страницы.');}
  };
  function reset() {
    credit={};
    form.reset();
    for(const field of form.querySelectorAll('input')) field.removeAttribute('aria-invalid');
    choose('pulse');
    reader.reset();
    skills();
  }
  choose('pulse');
  restoreCredits();
  skills();
  $('signalLoading').hidden=true;
  $('signalLab').hidden=false;
  reader.redraw();
  return {reset,redraw:reader.redraw};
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
$('signalAbout').onclick=$('about').onclick=e=>{
  $('source').showModal();
  archivePractice?.source(e);
};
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
  for(const item of [key,signalsKey,irisKey]) {
    try {localStorage.removeItem(item);} catch {warn('Не удалось удалить данные из хранилища браузера.');}
  }
  archivePractice?.reset();
  signals?.reset();
  irisModule?.reset();
  $('skillIris').textContent='0 из 4';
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
    try {signals=signalExercise(archive);}
    catch {
      $('signalLab').hidden=true;
      $('signalLoading').hidden=false;
      $('signalLoading').textContent='Не удалось проверить импульсы и маркеры разряда в архиве Fig5.';
    }
  } catch {
    $('signalLoading').textContent='Запись Fig5 недоступна.';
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
  import('./dispatch.js').then(module=>{
    module.start(archiveReady);
    if($('papers')) articleRoutes();
  }).catch(()=>{
    warn('Не удалось подключить управление расчётами. Обновите страницу.');
  });
}
