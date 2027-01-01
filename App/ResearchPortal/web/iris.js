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

export async function readArchive() {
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
  // A sparse export of the separately measured order150 control. Its 140
  // structure entries and all remaining decisions are identical. Check the
  // digest of the *whole* expanded record before offering the comparison.
  const entries=[[2,60,0],[6,134,1],[11,62,0],[14,62,0],[14,96,1]];
  const order=stages.map(({D,S,bits},i)=>{
    const answers=bits.split('');
    for(const [stage,id,answer] of entries) if(stage===i+1) answers[id-1]=String(answer);
    const fp=answers.filter((v,j)=>v==='1' && target(j+1)===0).length;
    const fn=answers.filter((v,j)=>v==='0' && target(j+1)===1).length;
    return {D,S,bits:answers.join(''),fp,fn,total:fp+fn};
  });
  const control=order.map(row=>row.D.join(',')+'|'+row.S.join(',')+'|'+row.bits+'\n').join('');
  const sum=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(control));
  if([...new Uint8Array(sum)].map(b=>b.toString(16).padStart(2,'0')).join('')!==
     '1bcf8b3372cb89f172cb0d265f56b5afe7827699bfb4004ae24b4b0252198439') throw Error();
  return {stages,order};
}

let archivePractice;
export function observeArchive(observer) {archivePractice=observer;}

function choiceGroup(node,select) {
  node.onclick=e=>{
    const button=e.target.closest('button');
    if(button) select(Number(button.value),e);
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
      select(Number(next.value),e);
      next.focus();
    }
  };
}

function highlight(node,selected) {
  node.tabIndex=selected?0:-1;
  node.setAttribute('aria-pressed',String(selected));
}

function explorer(stages,order) {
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
  before.add(new Option('IrisOrder','order'));
  function pair() {
    const n=Number(after.value);
    return before.value==='order'
      ?[order[n-1],stages[n-1],'IrisOrder','Iris2022']
      :[stages[before.value-1],stages[n-1],'Этап '+before.value,'Этап '+n];
  }
  function showObject(id) {
    selected=id;
    const [left,right,from,to]=pair();
    const a=value(left,id), b=value(right,id);
    for(const button of objects.children) highlight(button,Number(button.value)===id);
    $('irisObject').textContent='№ '+id+'. Ожидается '+target(id)+'. '+from+' — '+a+
      ' ('+verdict(id,a)+'). '+to+' — '+b+' ('+verdict(id,b)+').';
  }
  function showRange(id) {
    const start=Number(range.value);
    const [left,right,from,to]=pair();
    for(const [i,button] of [...objects.children].entries()) {
      const number=start+i;
      const a=value(left,number), b=value(right,number);
      button.value=number;
      button.firstElementChild.textContent=number;
      button.lastElementChild.textContent=a+'→'+b;
      button.dataset.changed=String(a!==b);
      button.setAttribute('aria-label','Объект № '+number+'. '+from+' — '+a+
        ', '+to+' — '+b+', '+verdict(number,b));
    }
    showObject(id);
  }
  function selectStage(stage,e) {
    after.value=stage;
    archivePractice?.stages(e,before.value,after.value);
    const [a,b]=pair();
    const variants=before.value==='order';
    $('irisOrderConditions').hidden=!variants;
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
    const names=variants?'Этап '+stage+'. IrisOrder → Iris2022':'Этапы '+before.value+' → '+stage;
    $('irisCompareTotals').textContent=names+'. Ошибки '+a.total+' → '+b.total+
      ', ложные отклики '+a.fp+' → '+b.fp+', пропуски '+a.fn+' → '+b.fn+'.';
    $('irisChanges').textContent=a===b?'Выбран один и тот же этап. Для сравнения выберите другой.' :
      'Изменилось ответов — '+changed.length+' из 150.'+
      (changed.length && changed.length<=10?' Объекты № '+changed.join(', ')+'.':'');
    showRange(selected);
  }
  function compare(first,last,id,e) {
    before.value=first;
    range.value=51;
    selected=id;
    selectStage(last,e);
  }
  choiceGroup(graph,selectStage);
  choiceGroup(objects,(id,e)=>{
    showObject(id);
    archivePractice?.object(e,before.value,after.value,id);
  });
  before.onchange=after.onchange=e=>selectStage(Number(after.value),e);
  range.onchange=()=>showRange(Number(range.value));
  $('irisCompare45').onclick=e=>compare(4,5,54,e);
  $('irisCompareOrder').onclick=()=>compare('order',14,62);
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
    errors:'Между этапами 6 и 14 изменились 45 решений. Появилось 40 ошибок, а пять прежних исправлены. Ложных откликов стало больше на 25 (с 3 до 28), пропусков — на 10 (с 5 до 15).',
    changes:'При 12 ошибках на каждом этапе изменились шесть ответов. Исправлены ошибки на № 54, 94 и 134. Новые ошибки появились на № 57, 73 и 78. Ложных откликов стало на один меньше, пропусков — на один больше.',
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
    if(name==='changes') archivePractice?.changes(e,fields,answers,digest);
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

const states={
  starting:'Диспетчер готовит отдельную копию проекта.',
  running:'Расчёт выполняется.',
  cancelling:'Остановка запрошена. Дождитесь подтверждения.',
  cancelled:'Серия остановлена. Итоговое сравнение не выполнено.',
  interrupted:'Связь с процессом наблюдения потеряна. Завершение расчёта не подтверждено.',
  failed:'Расчёт или проверка результата завершились с ошибкой.',
  completed:'Расчёт завершён. Целостность протокола проверена.'
};

function compareSeries(run,archive) {
  const box=$('irisRows');
  if(box.dataset.receipt===run.receiptSha256) return;
  let responses=0,structure=0,errors=0;
  const rows=run.stages.map((row,i)=>{
    const reference=archive[i], objects=differences(reference,row);
    const changed=[];
    for(const k of ['D','S']) row[k].forEach((v,j)=>{
      if(v!==reference[k][j]) changed.push(k+(j+1)+' ('+reference[k][j]+' → '+v+')');
    });
    let total=0;
    for(let id=1;id<=150;id++) if(value(row,id)!==target(id)) total++;
    const match=total===reference.published;
    errors+=Number(!match);
    responses+=objects.length;
    structure+=changed.length;
    const details=document.createElement('details');
    details.dataset.match=String(match && !objects.length && !changed.length);
    const title=document.createElement('summary');
    title.textContent='Этап '+(i+1)+'. Ошибок '+total+', в статье '+reference.published+
      '. Различий в ответах '+objects.length+', в структуре '+changed.length+'.';
    details.append(title);
    for(const line of [
      'Ответ на № 51 — '+value(row,51)+', на № 61 — '+value(row,61)+'.',
      objects.length?'Изменились ответы на объекты № '+objects.join(', ')+'.':'Все 150 ответов совпали с протоколом.',
      'Длины дендритов D — '+row.D.join(', ')+'. Числа синапсов S — '+row.S.join(', ')+'.',
      changed.length?'Изменения относительно протокола — '+changed.join(', ')+'.':'Все десять значений структуры совпали.'
    ]) {
      const p=document.createElement('p');
      p.textContent=line;
      details.append(p);
    }
    return details;
  });
  box.replaceChildren(...rows);
  box.dataset.receipt=run.receiptSha256;
  $('irisVerdict').textContent=(!responses && !structure && !errors
    ?'Совпали все 14 итогов из таблицы 1, 2 100 ответов и 140 значений структуры из дополнительных протоколов.'
    :'Итоги отличаются на '+errors+' из 14 этапов. Различий в ответах '+responses+' из 2 100, в структуре '+structure+' из 140.')+
    ' Это проверка реконструкции на тех же данных. Для оценки обобщения нужна независимая выборка.';
  $('irisProfileHash').textContent=run.profileSha256;
  $('irisEngineHash').textContent=run.engineSha256;
  $('irisReceiptHash').textContent=run.receiptSha256;
}

function control(archive) {
  const panel=$('irisReproduce');
  panel.hidden=false;
  let current=null,pending=null,plan=null,busy=false,timer;
  const visible=()=>panel.open && !$('iris2022').hidden && !document.hidden;
  function show() {
    const run=current?.run, state=run?.state;
    const active=['starting','running','cancelling'].includes(state);
    $('irisNoControl').hidden=!current || current.enabled;
    $('irisLive').hidden=Boolean(current && !current.enabled && !run && !pending);
    $('irisConfirm').hidden=!plan;
    $('irisStart').hidden=!current?.enabled || active || !!pending || !!plan;
    $('irisCost').hidden=$('irisStart').hidden && plan?.action!=='irisStart';
    $('irisStop').hidden=!active || state==='cancelling' || !!pending || !!plan;
    $('irisRetry').hidden=!pending;
    for(const key of ['Start','Stop','Commit','Dismiss','Refresh','Retry']) $('iris'+key).disabled=busy;
    $('irisRunState').textContent=!current?'Состояние не подтверждено.':run?states[state]:'Контрольную серию ещё не запускали.';
    $('irisRunData').hidden=!run;
    $('irisRunComparison').hidden=state!=='completed';
    if(run) {
      $('irisRunId').textContent=run.id;
      const count=run.stages.length*150+run.partial;
      $('irisProgress').value=count;
      $('irisProgressLabel').textContent='Полных этапов '+run.stages.length+' из 14. Получено '+count+' из 2 100 ответов.';
      if(state==='completed') compareSeries(run,archive);
    }
  }
  function issue(message) {
    $('irisRunIssue').textContent=message;
    $('irisRunIssue').hidden=!message;
  }
  function confirm(start) {
    const queue=current.queue;
    plan=start?{action:'irisStart',queue,after:current.run?.id??''}
      :{action:'irisCancel',queue,id:current.run.id};
    $('irisPlan').textContent=start?
      'Начать новую серию на этом компьютере? На странице будет показан последний запуск. Ранее сохранённые результаты останутся в папке диспетчера.':
      'Остановить серию '+plan.id+'? Для полного сравнения потребуется новый запуск.';
    show();
    $('irisPlan').focus();
  }
  async function exchange(send=false) {
    if(busy) return;
    clearTimeout(timer);
    busy=true;
    issue('');
    show();
    try {
      if(send) {
        const response=await fetch('/api/iris2022',{method:'POST',
          headers:{'Content-Type':'application/json','X-NeuroModeler':'portal'},body:JSON.stringify(pending)});
        const answer=await response.json();
        if(response.status===409 && answer.ok===false) {
          const messages={
            iris_source:'Не удалось подтвердить исходный профиль и программу.',
            iris_busy:'Предыдущий расчёт ещё занят.',
            iris_storage:'Не удалось проверить сохранённые данные.',
            iris_disabled:'Запуск отключён в диспетчере.'
          };
          issue(messages[answer.error]??'Диспетчер отклонил запрос. Проверьте текущее состояние серии.');
          pending=null;
        } else if(!response.ok || answer.ok!==true || answer.queue!==pending.queue ||
                  answer.id!==(pending.id??pending.command)) throw Error();
        else pending=null;
      }
      const response=await fetch('/api/iris2022',{headers:{'X-NeuroModeler':'portal'},cache:'no-store'});
      const status=await response.json();
      if(!response.ok || status.ok!==true || (status.run && !Object.hasOwn(states,status.run.state))) throw Error();
      const last=status.run;
      if(pending && status.queue===pending.queue && pending.action==='irisStart' && last?.id===pending.command)
        pending=null;
      if(pending && status.queue===pending.queue && pending.action==='irisCancel' &&
         last?.id===pending.id && ['cancelling','cancelled','completed','failed'].includes(last.state))
        pending=null;
      if(pending) {
        if(status.queue!==pending.queue || (last?.id??'')!==(pending.id??pending.after)) {
          issue('Серия или диспетчер изменились. Прежняя команда больше не отправляется.');
          pending=null;
        } else issue('Команда не подтверждена. При повторе сохранится её исходный номер.');
      }
      if(plan && (plan.queue!==status.queue || (last?.id??'')!==(plan.id??plan.after) ||
          (plan.id && !['starting','running'].includes(last.state)) || (!plan.id && !status.enabled))) plan=null;
      current=status;
    } catch {
      current=plan=null;
      issue(pending?'Исход команды неизвестен. Обновите состояние или повторите ту же отправку.':
        'Не удалось получить подтверждённые данные. Проверьте локальный диспетчер и обновите состояние.');
    } finally {
      busy=false;
      show();
      if(visible()) timer=setTimeout(()=>exchange(),current?.run?.state==='running'?3000:6000);
    }
  }
  $('irisStart').onclick=()=>confirm(true);
  $('irisStop').onclick=()=>confirm(false);
  $('irisRefresh').onclick=()=>exchange();
  $('irisDismiss').onclick=()=>{
    const button=plan.id?'irisStop':'irisStart';
    plan=null;
    show();
    $(button).focus();
  };
  $('irisCommit').onclick=()=>{
    pending={...plan,command:crypto.randomUUID()};
    plan=null;
    exchange(true);
  };
  $('irisRetry').onclick=()=>exchange(true);
  function toggle() {
    clearTimeout(timer);
    if(visible()) exchange();
    else { plan=null; show(); }
  }
  panel.ontoggle=toggle;
  window.addEventListener('hashchange',toggle);
  document.addEventListener('visibilitychange',toggle);
}

async function initialize() {
  try {
    const {stages,order}=await readArchive();
    const resetData=explorer(stages,order), resetTasks=exercise(stages);
    resetLesson=()=>{resetData();resetTasks();};
    resetLesson();
    $('irisLoading').hidden=true;
    $('irisLesson').hidden=false;
    if(document.documentElement.dataset.dispatch==='on') control(stages);
  } catch {
    $('irisLoading').textContent='Не удалось проверить архив Iris2022. Обновите страницу после проверки локальных данных.';
  }
}

export function start() {
  return startup??=initialize();
}
