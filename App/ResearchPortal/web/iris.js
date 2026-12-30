// The table in the paper and the authors' supplementary records have different roles.
const table1=[28,20,13,12,12,8,10,18,26,37,43,49,50,43];
const digest='79d93a191938afe9701306d75a9bb81fcd8c520249f149037dd83c675d310b31';
const key='NeuroModeler.lesson.iris2022.v1';
const $=id=>document.getElementById(id);
const target=id=>id>=51 && id<=100 ? 1 : 0;
const value=(record,id)=>Number(record.bits[id-1]);
const same=(a,b)=>Array.isArray(a) && a.length===b.length && b.every((v,i)=>a[i]===v);
const object=(o,n)=>!!o && typeof o==='object' && !Array.isArray(o) && Object.keys(o).length===n;
const five=v=>Array.isArray(v) && v.length===5 && v.every(n=>Number.isSafeInteger(n) && n>0);

function verdict(id,answer) {
  return answer===target(id) ? 'верно' : answer===1 ? 'ложный отклик' : 'пропуск';
}

function differences(a,b) {
  const changed=[];
  for(let id=1;id<=150;id++) if(value(a,id)!==value(b,id)) changed.push(id);
  return changed;
}

async function readArchive() {
  const response=await fetch('/archive/Iris2022.json');
  if(!response.ok) throw Error();
  const data=await response.json();
  if(!object(data,6) || data.kind!=='archive' || data.version!==1 || data.initial!==51 || data.additional!==61 ||
     !same(data.publishedErrors,table1) || !Array.isArray(data.authorRecords) || data.authorRecords.length!==14)
    throw Error();
  let canonical='';
  const stages=data.authorRecords.map((record,i)=>{
    if(!object(record,3) || !five(record.D) || !five(record.S) ||
       typeof record.bits!=='string' || !/^[01]{150}$/.test(record.bits)) throw Error();
    let fp=0,fn=0;
    for(let id=1;id<=150;id++) {
      if(value(record,id)===target(id)) continue;
      if(target(id)) fn++;
      else fp++;
    }
    if(fp+fn!==data.publishedErrors[i]) throw Error();
    canonical+=record.D.join(',')+'|'+record.S.join(',')+'|'+record.bits+'\n';
    return {...record,fp,fn,total:fp+fn,published:data.publishedErrors[i]};
  });
  // Same-class swaps leave both error counts intact. Use the independent
  // canonical digest from SourceCheck.json to bind answers to object numbers.
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical));
  if([...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('')!==digest) throw Error();
  return stages;
}

function choiceGroup(node,select) {
  node.onclick=e=>{
    const button=e.target.closest('button');
    if(button) select(Number(button.value));
  };
  node.onkeydown=e=>{
    const buttons=[...node.children], index=buttons.indexOf(e.target);
    if(index<0 || e.altKey || e.ctrlKey || e.metaKey) return;
    const columns=getComputedStyle(node).gridTemplateColumns.split(' ').length;
    const positions={Home:0,End:buttons.length-1,ArrowLeft:index-1,ArrowRight:index+1,
      ArrowUp:index-columns,ArrowDown:index+columns};
    if(!Object.hasOwn(positions,e.key)) return;
    e.preventDefault();
    const next=buttons[positions[e.key]];
    if(next) {
      select(Number(next.value));
      next.focus();
    }
  };
}

function highlight(node,selected) {
  node.tabIndex=selected?0:-1;
  node.setAttribute('aria-pressed',String(selected));
}

function explorer(stages) {
  const graph=$('irisStages'), objects=$('irisObjects');
  const before=$('irisBefore'), after=$('irisAfter'), range=$('irisRange');
  let selected=51;
  for(const [i,row] of stages.entries()) {
    const stage=i+1;
    for(const input of [before,after]) input.add(new Option(String(stage),String(stage)));
    const button=document.createElement('button');
    button.type='button';
    button.value=stage;
    button.dataset.fp=row.fp;
    button.dataset.fn=row.fn;
    button.setAttribute('aria-label','Этап '+stage+'. Ошибок '+row.total+', ложных откликов '+row.fp+
      ', пропусков '+row.fn+'. Ответы на № 51 и № 61 — '+value(row,51)+' и '+value(row,61)+'.');
    // At most fifty errors in the fourteen records. Keep one scale for both rows on mobile.
    button.innerHTML='<strong>'+row.total+'</strong><svg aria-hidden="true" viewBox="0 0 16 50" preserveAspectRatio="none">'+
      '<rect width="16" y="'+(50-row.total)+'" height="'+row.fn+'"/>'+
      '<rect width="16" y="'+(50-row.fp)+'" height="'+row.fp+'"/></svg><span>'+stage+'</span>';
    graph.append(button);
  }
  for(const id of ['irisD','irisS']) for(let i=0;i<5;i++) $(id).insertCell();
  for(let i=0;i<50;i++) {
    const button=document.createElement('button');
    button.type='button';
    button.append(document.createElement('span'),document.createElement('strong'));
    objects.append(button);
  }
  function showObject(id) {
    selected=id;
    const [a,b]=[before,after].map(input=>value(stages[input.value-1],id));
    for(const button of objects.children) highlight(button,Number(button.value)===id);
    $('irisObject').textContent='№ '+id+'. Ожидается '+target(id)+'. Этап '+before.value+' — '+a+
      ' ('+verdict(id,a)+'). Этап '+after.value+' — '+b+' ('+verdict(id,b)+').';
  }
  function showRange(id) {
    const start=Number(range.value);
    for(const [i,button] of [...objects.children].entries()) {
      const number=start+i;
      const [a,b]=[before,after].map(input=>value(stages[input.value-1],number));
      button.value=number;
      button.firstElementChild.textContent=number;
      button.lastElementChild.textContent=a+'→'+b;
      button.dataset.changed=String(a!==b);
      button.setAttribute('aria-label','Объект № '+number+'. Этап '+before.value+' — '+a+
        ', этап '+after.value+' — '+b+', '+verdict(number,b));
    }
    showObject(id);
  }
  function selectStage(stage) {
    after.value=stage;
    const a=stages[before.value-1], b=stages[stage-1];
    for(const button of graph.children) highlight(button,Number(button.value)===stage);
    $('irisStage').textContent='Этап '+stage+' из 14';
    $('irisPublished').textContent=b.published;
    $('irisTotal').textContent=b.total;
    $('irisFalse').textContent=b.fp;
    $('irisMiss').textContent=b.fn;
    for(const id of [51,61]) {
      const answer=value(b,id), box=$('iris'+id);
      box.dataset.response=answer;
      box.textContent='№ '+id+' · '+answer+(answer?' — есть ответ':' — пропуск');
    }
    for(const name of ['D','S']) b[name].forEach((n,j)=>{$('iris'+name).cells[j+1].textContent=n;});
    const changed=differences(a,b);
    $('irisCompareTotals').textContent='Этапы '+before.value+' → '+stage+'. Ошибки '+a.total+' → '+b.total+
      ', ложные отклики '+a.fp+' → '+b.fp+', пропуски '+a.fn+' → '+b.fn+'.';
    $('irisChanges').textContent=a===b?'Выбран один и тот же этап. Для сравнения выберите другой.' :
      'Изменилось ответов — '+changed.length+' из 150.'+
      (changed.length && changed.length<=10?' Объекты № '+changed.join(', ')+'.':'');
    showRange(selected);
  }
  function compare(first,last,id) {
    before.value=first;
    range.value=51;
    selected=id;
    selectStage(last);
  }
  choiceGroup(graph,selectStage);
  choiceGroup(objects,showObject);
  before.onchange=after.onchange=()=>selectStage(Number(after.value));
  range.onchange=()=>showRange(Number(range.value));
  $('irisCompare45').onclick=()=>compare(4,5,54);
  return ()=>compare(1,2,51);
}

// The course may request a count before opening the data. Accept only full
// answers for this edition. The lesson recomputes them from the archive.
const edition={minimum:[6,8,6,9],errors:[3,5,28,15],changes:[12,6,1,0],sample:['sequence']};
const tasks=Object.keys(edition);
let credit, startup, resetLesson;

function warning(text) {
  $('irisWarning').textContent=text;
  $('irisWarning').hidden=!text;
}

export function summary() {
  if(!credit) {
    credit={};
    try {
      const saved=JSON.parse(localStorage.getItem(key));
      if(saved?.archive===digest) {
        for(const name of tasks) if(same(saved[name],edition[name])) credit[name]=saved[name];
      }
    } catch {warning('Не удалось прочитать сохранённые результаты. Можно пройти задания заново.');}
  }
  const count=Object.keys(credit).length;
  for(const id of ['irisCount','skillIris']) if($(id)) $(id).textContent=count+' из 4';
  return count;
}

function exercise(stages) {
  const form=$('irisForm'), task=$('irisTask'), feedback=$('irisFeedback');
  const groups=[...form.querySelectorAll('fieldset')], options=[...task.options];
  const titles=options.map(option=>option.textContent);
  const best=Math.min(...stages.map(row=>row.total));
  const at=(id,response)=>1+stages.findIndex(row=>value(row,id)===response);
  const [four,five,six,last]=[3,4,5,13].map(i=>stages[i]);
  const expected={
    minimum:[1+stages.findIndex(row=>row.total===best),best,at(61,1),at(51,0)],
    errors:[six.fp,six.fn,last.fp,last.fn],
    changes:[four.total,differences(four,five).length,value(five,54),value(five,57)],
    sample:['sequence']
  };
  if(four.total!==five.total || tasks.some(name=>!same(expected[name],edition[name]))) throw Error();
  const hints={
    minimum:'Сравните суммы по всем столбцам. Для каждого примера найдите первый этап, где изменился его ответ.',
    errors:'Разберите ошибки отдельно. Ложный отклик — единица вне № 51–100, пропуск — ноль внутри этой группы.',
    changes:'Сравните этапы 4 и 5 в этом порядке. Учитывайте изменения во всех трёх группах по 50 объектов.',
    sample:'Одни и те же объекты проверяли после каждого этапа. Какие из них участвовали в обучении?'
  };
  const explanations={
    minimum:'На этапе 6 число ошибок минимально, и впервые появился ответ на № 61. Оба образа распознаются на этапах 6–8. На этапе 9 ответ на № 51 исчезает.',
    errors:'Рост с 8 до 43 ошибок складывается из 25 дополнительных ложных откликов и 10 дополнительных пропусков.',
    changes:'При 12 ошибках на каждом этапе изменились шесть ответов. У № 54 пропуск исправлен, у № 57 появился. Ложных откликов стало на один меньше, пропусков — на один больше.',
    sample:'Это 14 проверок одной выборки, в том числе двух обучающих примеров. Чтобы оценить перенос на новые объекты, нужна отдельная выборка.'
  };
  function update() {
    summary();
    options.forEach((option,i)=>{option.textContent=titles[i]+(credit[option.value]?' ✓':'');});
  }
  function message(text='',ok=false) {
    feedback.dataset.ok=String(ok);
    feedback.textContent=text;
    $('irisNextTask').hidden=!ok || task.selectedIndex===tasks.length-1;
  }
  function choose(i) {
    task.selectedIndex=i;
    groups.forEach((group,n)=>{group.hidden=n!==i;});
    message();
  }
  task.onchange=()=>choose(task.selectedIndex);
  form.oninput=e=>{
    e.target.removeAttribute('aria-invalid');
    message();
  };
  $('irisNextTask').onclick=()=>{
    choose(task.selectedIndex+1);
    task.focus();
  };
  form.onsubmit=e=>{
    e.preventDefault();
    const name=task.value, fields=[...groups[task.selectedIndex].querySelectorAll('input')];
    const answers=name==='sample'?[form.elements.scope.value]:fields.map(field=>{
      const text=field.value.trim();
      return /^\d{1,3}$/.test(text)?Number(text):null;
    });
    if(!same(answers,expected[name])) {
      if(name!=='sample') {
        fields.forEach((field,i)=>field.setAttribute('aria-invalid',String(answers[i]!==expected[name][i])));
        fields.find((field,i)=>answers[i]!==expected[name][i]).focus();
      }
      message(answers.includes(null)?'Введите целые неотрицательные числа во все поля.':hints[name]);
      return;
    }
    credit[name]=answers;
    update();
    message(explanations[name],true);
    try {localStorage.setItem(key,JSON.stringify({archive:digest,...credit}));}
    catch {warning('Результаты доступны до закрытия страницы. Браузер запретил сохранение.');}
  };
  return ()=>{
    form.reset();
    update();
    for(const [i,name] of tasks.entries()) {
      const fields=groups[i].querySelectorAll('input');
      fields.forEach((field,j)=>{
        field.removeAttribute('aria-invalid');
        if(field.type==='radio') field.checked=field.value===credit[name]?.[0];
        else field.value=credit[name]?.[j]??'';
      });
    }
    choose(0);
  };
}

export function reset() {
  credit={};
  warning('');
  try {localStorage.removeItem(key);}
  catch {warning('Браузер не разрешил удалить результаты Iris2022 из локального хранилища.');}
  $('irisSources').open=false;
  summary();
  resetLesson?.();
}

async function initialize() {
  try {
    const stages=await readArchive();
    const resetData=explorer(stages), resetTasks=exercise(stages);
    resetLesson=()=>{resetData();resetTasks();};
    resetLesson();
    $('irisLoading').hidden=true;
    $('irisLesson').hidden=false;
  } catch {
    $('irisLoading').textContent='Не удалось проверить архив Iris2022. Обновите страницу после проверки локальных данных.';
  }
}

export function start() {
  return startup??=initialize();
}
