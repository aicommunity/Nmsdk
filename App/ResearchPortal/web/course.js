import {accept, actions, addAttempt, amplitudeKey, assess, destination, draftValues, latest, localRecord,
        passed, readState, revision, route, skills, storageKey, validProof, validate} from './course-model.js';

import {createArchiveProofs, createConsoleProof, sameFig5Samples, sameIrisRecords} from './course-proof.js';

const $=id=>document.getElementById(id);
function el(tag,css,...children) {
  const box=document.createElement(tag);
  if(css) box.className=css;
  box.append(...children.flat().filter(x=>x!=null));
  return box;
}
function link(text,href,css='') {
  const a=el('a',css,text); a.href=href; return a;
}
function button(title,css,fn) {
  const b=el('button',css,title);
  b.type='button'; b.addEventListener('click',fn);
  return b;
}
function fold(title,...items) {
  return el('details','',el('summary','',title),...items);
}
function attr(node,id) { node.id=id;return node; }
const p=(...children)=>el('p','',...children);
const muted=text=>el('p','cr-muted',text);
const heading=(level,text)=>el('h'+level,'',text);
const number=n=>String(n).replace('.',',');
const date=ms=>new Date(ms).toLocaleString('ru-RU',{dateStyle:'short',timeStyle:'short'});
const list=(tag,items)=>el(tag,'',items.map(v=>el('li','',v)));
const address=id=>'#course/'+id;
const ref=task=>address(task.id.slice(0,2))+'/'+task.id;
const article=(...children)=>el('article','panel cr-box',...children);
const status=(text,css='')=>{
  const q=el('p',css,text);q.setAttribute('role','status');return q;
};
const table=(caption,headers,rows)=>{
  const cell=(content,scope)=>{const t=el('th','',content); t.scope=scope; return t;};
  return el('table','cr-table',el('caption','',caption),
    el('thead','',el('tr','',headers.map(v=>cell(v,'col')))),
    el('tbody','',rows.map(row=>el('tr','',row.map((v,i)=>i?el('td','',v):cell(v,'row'))))));
};
const book=localRecord(()=>window.localStorage,text=>{
  $('courseNotice').hidden=!text;
  $('courseNotice').textContent=text;
});
const notes=new Map();
let pages, generation=0, active=null;

function proofCount(state) {
  const current=state.evidence.filter(book.verified);
  const archive=current.filter(p=>p.action.startsWith('archive-')).length;
  return 'Подтверждено по архиву — '+archive+'. Действий в программе — '+(current.length-archive)+'.';
}
// Only a host adapter which has verified the full action and its provenance should call this.
// Neither a submitted answer, an archive, the location hash nor a DOM event is such an adapter.
// A proof describes the observed operation. No claim is made about the
// operator's identity. This allowlist is narrower than all the course skills.
const laboratoryTopics=new Set(['01','02','04','06','07']);
export function previewWindow(rows,source) {
  const designer=source==='designer';
  const training=source==='structural-training';
  if(!designer && !training && source!=='neuron-lab') throw Error();
  const snapshot=window.localStorage.getItem(storageKey);
  const original=readState(snapshot);
  const current=()=>window.localStorage.getItem(storageKey)===snapshot &&
    $('courseNotice').hidden && JSON.stringify(book.load())===JSON.stringify(original);
  if(!current()) throw Error();
  const review=items=>{
    if(!Array.isArray(items) || items.length>(designer||training?1:32)) throw Error();
    const candidate=readState(snapshot);
    const proofs=new Set(), runs=new Set();
    let previous=0;
    const signature=[], lines=[];
    let added=0;
    for(const row of items) {
      if(!validProof(row) || row.skill!=='desktop' || row.interface!=='window' ||
         (designer ? row.topic!=='03' : training ? row.topic!=='05' : !laboratoryTopics.has(row.topic)) || row.runKey===row.proofKey ||
         row.completedAt<previous || proofs.has(row.proofKey) || runs.has(row.topic+row.runKey)) throw Error();
      const contract=actions[row.topic+':desktop'];
      const old=original.evidence.find(r=>r.topic===row.topic && r.action===row.action &&
        r.interface==='window' && r.runKey===row.runKey);
      if(old && old.proofKey!==row.proofKey) throw Error();
      proofs.add(row.proofKey);
      runs.add(row.topic+row.runKey);
      previous=row.completedAt;
      signature.push([row.topic,row.action,row.runKey,row.proofKey,row.completedAt]);
      const fresh=accept(candidate,row);
      if(fresh) added++;
      lines.push({topic:row.topic, fresh, description:contract[2], when:date(row.completedAt)});
    }
    return {candidate,lines,added,signature:JSON.stringify(signature)};
  };
  const practiceReview=review(rows);
  return {lines:practiceReview.lines, added:practiceReview.added, save(confirmed){
    // Validate the entire second response before making a single local write.
    const verified=review(confirmed);
    if(verified.signature!==practiceReview.signature || !current()) throw Error();
    if(!verified.added) return 0;
    verified.candidate.evidence.sort((a,b)=>b.completedAt-a.completedAt);
    const serialized=JSON.stringify(verified.candidate);
    readState(serialized);
    window.localStorage.setItem(storageKey,serialized);
    updatePractice();
    return verified.added;
  }};
}

export function recordPractice(proof) {
  const added=book.record(proof);
  if(added) updatePractice();
  return added;
}

// An explicit exercise in the existing archive reader. Only live actions in
// this page count. None of these buttons submit a simulation.
export const archivePractice=createArchiveProofs(recordPractice);
const archiveNotes={
  '01':'Откройте «Условия и источники». На графике выберите такт перед первым импульсом и следующий за ним. Оставьте выбранным первый такт с единичным входом.',
  '05':'Нажмите «Сравнить 4 и 5». В таблице ответов выберите № 54 и № 57. В проверке по архиву заново ответьте на четыре вопроса об изменении решений. Для одного объекта ошибка исправлена, для другого появилась.',
  '06':'В каждом окне восстановления выберите такты максимумов CSNM и IaF. В задании «Максимумы восстановления» заново введите четыре времени по концу такта и проверьте ответ.'
};
function startReading(e,id) {
  const hint=status(archiveNotes[id]);
  const box=attr(article(heading(2,'Работа с архивом · тема '+id),hint),'archiveTask');
  const section=id==='05'?'iris2022':'fig5-signals';
  const note=el('p','note');
  const show=(message,done=false)=>{
    hint.textContent=message;
    if(id!=='01') {
      note.replaceChildren('Тема '+id+'. '+message+' ',link('К теме',address(id),'link'));
      $(id==='05'?'irisFeedback':'signalFeedback').after(note);
    }
    if(done) {
      box.dataset.complete='true';
      box.querySelectorAll('input,button').forEach(n=>n.disabled=true);
    }
  };
  if(!archivePractice.begin(e,id,show,()=>{box.remove();note.remove();})) return;
  if(id==='01') {
    const choices=el('fieldset','',el('legend','','Откуда взяты данные на графике?'));
    for(const [key,label] of [['reference','Архив Fig5'],['current','Мой расчёт Fig5'],['other','Архив Iris2022']]) {
      const radio=el('input','');
      radio.type='radio'; radio.name='measuredSource'; radio.value=key;
      choices.append(el('label','',radio,label));
    }
    const hz=attr(el('input',''),'archiveHz');
    hz.inputMode='numeric'; hz.autocomplete='off';
    box.append(choices,el('label','','Частота расчёта, Гц',hz),
      attr(button('Проверить выбранный такт','primary',event=>{
        archivePractice.identify(event,choices.querySelector('input:checked'),hz);
      }),'archiveSubmit'));
  }
  box.append(link('Вернуться к теме '+id,address(id),'link'));
  $(id==='05'?'irisLoading':'signalLoading').before(box);
  location.hash='#'+section;
}

function updatePractice() {
  const state=book.load();
  if($('courseProofCount')) $('courseProofCount').textContent=proofCount(state);
  if(active && $('coursePractice')) $('coursePractice').replaceWith(practice(active,state));
}
const direct=createConsoleProof();
function consoleField() {
  const box=el('div','cr-field');
  const message=status('');
  const input=(key,title,lines)=>{
    const label=el('label','',title);
    label.htmlFor=key;
    const field=attr(el('textarea',''),key);
    field.spellcheck=false;
    field.autocomplete='off';
    field.rows=lines;
    field.maxLength=220;
    box.append(label,field);
    return field;
  };
  const make=attr(button('Получить код','quiet',e=>{
    if(!e.isTrusted || document.hidden) return;
    show(direct.begin());
    ps.focus();
    ps.select();
  }),'courseConsoleIssue');
  const ps=input('courseConsoleWin','PowerShell в Windows',2);
  const sh=input('courseConsoleLinux','Оболочка Linux',2);
  ps.readOnly=sh.readOnly=true;
  box.append(p('Выполните только строку для своей системы. В том же терминале пройдите пример ',
    link('«Рассчитать Fig5»','#help/console/example'),' в справке. Оба кода завершения должны быть нулевыми. Сверьте 3 200 строк каждого из трёх новых файлов.'),
    p('Затем уберите переменную, в том числе при отказе. В PowerShell выполните ',
      el('code','','Remove-Item Env:\\NMSDK_COURSE_REQUEST'),', в Linux — ',
      el('code','','unset NMSDK_COURSE_REQUEST'),'.'));
  const check=input('courseConsoleCheck','Строка NM08-C1 после проверки проекта',3);
  const run=input('courseConsoleRun','Строка NM08-R1 после расчёта',3);
  const apply=attr(button('Сверить строки','primary',async e=>{
    if(!e.isTrusted || document.hidden || !box.isConnected) return;
    apply.disabled=true;
    try {
      const proof=await direct.check(check.value,run.value);
      if(!box.isConnected || $('course').hidden) return;
      check.value=run.value='';
      recordPractice(proof);
      const mark=document.querySelector('#coursePractice [data-skill=console] .cr-good');
      if(mark) { mark.tabIndex=-1; mark.focus(); }
    } catch(error) {
      message.textContent=error.message;
    } finally { apply.disabled=false; }
  }),'courseConsoleAccept');
  box.append(apply,message);
  function show(code) {
    make.textContent='Сменить код';
    ps.value="$env:NMSDK_COURSE_REQUEST='"+code+"'";
    sh.value="export NMSDK_COURSE_REQUEST='"+code+"'";
    check.value=run.value=message.textContent='';
    box.hidden=false;
  }
  box.hidden=true;
  if(direct.current()) show(direct.current());
  return el('div','',
    muted('Для добровольной проверки подготовьте отдельную чистую копию Fig5. Код действует час в этой вкладке до перезагрузки. Смена кода отменит прежний. Обе строки проверяются локально. Сохраняется только отметка с временем и контрольными суммами.'),
    make,box);
}

function practice(topic,state) {
  const box=attr(article(heading(2,'Практика и самопроверка')),'coursePractice');
  box.append(p('Ответ в тетради, просмотр архива и открытие окна сами по себе не подтверждают действие в программе.'));
  for(const item of topic.evidence) {
    const contract=actions[topic.id+':'+item.skill];
    const rows=state.evidence.filter(row=>row.topic===topic.id && row.skill===item.skill);
    const record=rows.filter(book.verified), earlier=rows.filter(row=>!book.verified(row));
    const entry=el('section','cr-skill',el('span','cr-eyebrow',skills[item.skill]),heading(3,item.title),p(item.check));
    entry.dataset.skill=item.skill;
    entry.dataset.status=!contract?'manual':record.length?'verified':earlier.length?'recheck':'pending';
    const reading=contract?.[0].startsWith('archive-');
    if(reading) entry.append(muted('Архивное задание. Подтверждает работу с готовой записью. Собственный запуск учитывается отдельно.'));
    if(item.skill==='desktop' && (laboratoryTopics.has(topic.id) || ['03','05'].includes(topic.id)) &&
       document.documentElement.dataset.dispatch==='on')
      entry.append(p(topic.id==='03' ? 'Оставьте Проектировщик с повторно открытой схемой активным. В ' :
        topic.id==='05' ? 'Оставьте «Структурное обучение» на паузе в конце шестого этапа. В ' :
        'В том же сеансе оставьте окно «Нейронные эксперименты» активным. В ',
        link('управлении','#control'),' выберите «Показать подтверждения» у нужного окна. Добавление в личный журнал выполняется отдельно.'));
    if(record.length) {
      const timeline=record.map(row=>el('li','',date(row.completedAt)+' · '+contract[2]));
      entry.append(el('strong','cr-good',reading?'Подтверждена работа с архивом':'Подтверждено локально'),el('ul','cr-proof',timeline));
    } else if(earlier.length) {
      entry.append(el('strong','cr-muted','Повторите практику в браузере'),
        p('Прежняя проверка не подтверждала амплитуду. Заново выполните оба запуска по шагам темы 08. В Проектировщике задайте амплитуду 1 и продолжите это задание из браузера.'));
    } else if(contract) {
      entry.append(el('strong','cr-muted','Практика ещё не подтверждена'),muted('Что потребуется подтвердить'),p(contract[2]));
    } else entry.append(el('strong','cr-muted','Для самостоятельной сверки'));
    if(earlier.length) entry.append(fold('Прежние проверки · '+earlier.length,
      muted('Без подтверждения амплитуды. Эти записи сохранены отдельно от текущего зачёта.'),
      list('ul',earlier.map(row=>date(row.completedAt)))));
    if(reading && !record.length) entry.append(attr(button('Начать проверку по архиву','quiet',
      e=>startReading(e,topic.id)),'courseReadArchive'));
    if(topic.id==='08' && item.skill==='console' && !record.length) entry.append(consoleField());
    box.append(entry);
  }
  box.append(fold('Что означает локальное подтверждение',
    p('Это личная отметка в этом браузере для текущего адреса портала. Для работы с архивом проверяются новые измерения в этой вкладке. Для собственного расчёта нужны команда и её результат. Если действие выполнено, но подтверждения нет, сохраните свою запись для самостоятельной проверки.'),
    p('Повторная доставка одного свидетельства не создаёт ещё одной отметки. Разные действия из двух интерфейсов могут относиться к одному расчёту. Личный журнал можно изменить в самом браузере. Для независимой проверки сохраните исходный протокол.')));
  return box;
}

function needsReview(task,attempts) {
  return attempts.some(a=>a.ok) && !passed(attempts,task);
}
function shortState(task,state) {
  const attempts=state.attempts[task.id]??[];
  if(passed(attempts,task)) return 'Ответ проверен';
  if(needsReview(task,attempts)) return 'Проверьте заново';
  if(latest(attempts,task)) return 'Есть разбор';
  if(state.drafts[task.id]?.revision===revision(task)) return 'Черновик';
  return attempts.length?'Прежняя редакция':'Без ответа';
}
function complete(topic,state) {
  return topic.tasks.filter(t=>passed(state.attempts[t.id]??[],t)).length;
}
function clearPrompt(redraw) {
  const dialog=attr(el('dialog','cr-dialog'),'courseResetDialog');
  const cancel=button('Оставить данные','quiet',()=>dialog.close());
  cancel.autofocus=true;
  const forget=attr(button('Удалить','primary',()=>{
    if(!book.clear()) {dialog.close();return;}
    window.dispatchEvent(new Event('nm-course-clear'));
    notes.clear();
    dialog.close();
    redraw();
  }),'courseForget');
  dialog.setAttribute('aria-labelledby','courseResetTitle');
  dialog.append(attr(heading(2,'Удалить данные этого курса?'),'courseResetTitle'),
    p('Для текущего адреса будут удалены числовые ответы, черновики, история проверок и личные подтверждения практики. Результаты архивных упражнений, модели и расчёты сохранятся.'),
    el('div','cr-row',cancel,forget));
  return [attr(button('Удалить данные курса','link',()=>dialog.showModal()),'courseReset'),dialog];
}
function overview(course,state) {
  const entries=attr(el('ol','cr-topics'),'courseIndex');
  const count=course.topics.reduce((n,t)=>n+complete(t,state),0);
  const recent=[];
  for(const topic of course.topics) {
    const done=complete(topic,state);
    const anchor=link('',address(topic.id),'cr-topic');
    anchor.dataset.topic=topic.id;
    anchor.append(el('span','cr-id',topic.id),el('span','cr-topicText',el('strong','',topic.title),el('span','',topic.goal)),
      el('span','cr-counter',done+' / 2'));
    entries.append(el('li','',anchor));
    for(const task of topic.tasks) {
      const a=state.attempts[task.id]?.[0];
      if(a) recent.push({task,at:a.at});
    }
  }
  recent.sort((a,b)=>b.at-a.at);
  const progress=el('progress','');progress.max=18;progress.value=count;
  progress.setAttribute('aria-label','Задания с проверенными ответами');
  const side=article(heading(2,'Моя тетрадь'),
    el('p','cr-total',el('strong','',String(count)),' из 18 заданий'),progress,
    muted('Здесь учтены только верные числовые ответы. Практика проверяется отдельно.'),
    attr(p(proofCount(state)),'courseProofCount'));
  const revisit=course.topics.flatMap(t=>t.tasks)
    .filter(t=>needsReview(t,state.attempts[t.id]??[]))
    .map(t=>link(t.id+' · '+t.title,ref(t)));
  const browser08=state.evidence.filter(r=>r.topic==='08' && r.skill==='browser');
  if(browser08.length && !browser08.some(book.verified))
    revisit.push(link('08 · Подтвердить амплитуду при продолжении из браузера',address('08')));
  if(revisit.length) side.append(attr(el('section','',heading(3,'Проверьте заново'),list('ul',revisit)),'courseRecheck'));
  if(recent.length) side.append(heading(3,'Последние проверки'),list('ul',recent.slice(0,4).map(({task})=>
    link(task.id.slice(0,2)+' · '+task.title,ref(task)))));
  else side.append(link('Открыть первую тему →',address('01'),'primary'));
  side.append(muted('Ответы остаются в этом браузере для текущего адреса и порта. При смене вычислительного сервера в том же портале они сохраняются.'),...clearPrompt(()=>{
    $('courseBody').replaceChildren(overview(course,book.load()));
    $('courseTitle').focus();
  }));
  const main=el('div','cr-main',article(heading(2,'Выберите тему'),entries));
  const tools=article(heading(2,'Как работать'),
    p('Начните с любой темы или сразу со своего исследования. В каждой теме есть пример и вторая задача с изменёнными условиями.'),
    p('При изучении записи отделяйте архивные данные от результатов собственного расчёта. Для заданий с программой нужна установленная копия NeuroModeler.'),
    link('Открыть справку →','#help'));
  const extra=article(heading(2,'Для разработчика'),
    attr(link('10. Периодический источник на C++ →','#course/10'),'courseDeveloper'),
    muted('Отдельный практикум. Вход свободный, тетрадь 01–09 остаётся без изменений.'));
  return el('div','cr-layout',main,el('aside','cr-side',side,extra,tools));
}
function aside(topic,state) {
  const links=topic.links.map(x=>link(x.label,destination(x)));
  const nav=article(heading(2,'В этой теме'));
  for(const task of topic.tasks) {
    const item=link('',ref(task),'cr-taskLink');
    item.append(el('strong','',task.title),attr(el('span','',shortState(task,state)),'progress-'+task.id));
    nav.append(item);
  }
  nav.append(link('Все темы курса','#course'));
  const box=article(heading(2,'Материалы и справка'),list('ul',links),link('Вся справка →','#help'));
  if(['08','09'].includes(topic.id) && document.documentElement.dataset.dispatch!=='on')
    box.append(muted('Открыт архивный режим. Для собственных запусков понадобится портал с диспетчером.'));
  // Research pages are optional. A reading link carries no skill credit.
  if($('research') && (topic.id==='04'||topic.id==='05')) {
    const studies=topic.id==='04'
      ? [link('28.01 · Fig5. Как отличить первый разряд от максимума потенциала?','#research/28.01')]
      : [link('30.01 · Iris2022. Какие ответы изменились при одинаковом числе ошибок?','#research/30.01'),
         link('30.05 · Iris2022. Что меняется при одной и той же структуре?','#research/30.05')];
    box.append(heading(2,'Разборы публикаций'),list('ul',studies));
  }
  return el('aside','cr-side',nav,box);
}

function history(task,attempts) {
  const panel=attr(fold('История проверок · '+attempts.length),'history-'+task.id);
  panel.append(muted('Сохраняется до 40 проверок задания. Если вы верно ответили хотя бы один раз в текущей редакции, повторные попытки сохраняют этот результат.'));
  const entries=el('ol','cr-history');
  attempts.forEach(entry=>{
    const current=entry.revision===revision(task);
    const title=current ? (entry.ok ? (passed([entry],task)?'Верно':'Ранее зачтено. Сейчас ответ вне допуска') :
      'Проверьте решение') : 'Прежняя редакция';
    const values=Object.entries(entry.inputs).map(([id,v])=>{
      const field=current && task.fields.find(f=>f.id===id);
      return field ? field.label+' — '+v+' '+field.unit : id+' — '+v;
    });
    entries.append(el('li','',el('strong','',date(entry.at)+' · '+title),p(values.join(' · '))));
  });
  if(entries.childElementCount) panel.append(entries);
  return panel;
}
function exercise(task,state) {
  const id=task.id, variant=task.kind==='transfer', entries=state.attempts[id]??[];
  let unsaved=state.drafts[id]?.revision===revision(task)?state.drafts[id].inputs:null;
  const previous=latest(entries,task);
  const values=unsaved??previous?.inputs??{};
  const box=attr(article(el('p','cr-eyebrow',variant?'Перенос навыка':'Практическое задание'),heading(2,task.title),p(task.prompt)),'task-'+id);
  box.dataset.task=id;box.tabIndex=-1;
  if(needsReview(task,entries)) box.append(attr(muted(id==='04a' ?
    'Допуск теперь отсчитывается от времени разряда до округления. Прежний зачёт сохранён в истории. Повторите измерение и проверьте ответ.' :
    'Прежний зачёт сохранён в истории. Проверьте ответ по текущему заданию.'),'recheck-'+id));
  const form=el('form','cr-fields');form.noValidate=true;
  form.setAttribute('aria-label',task.title);
  const fields={};
  const feedback=attr(status('','cr-feedback'),'feedback-'+id);
  feedback.tabIndex=-1;
  const review=attr(fold('Разбор после ответа'),'review-'+id);
  review.hidden=true;
  const hint=attr(fold('Подсказка',p(task.hint)),'hint-'+id);
  const itemKey=f=>'answer-'+id+'-'+f.id;
  const current=()=>Object.fromEntries(task.fields.map(f=>[f.id,fields[f.id].value.trim()]));
  const showResults=states=>{
    let right=0;
    for(const [index,f] of task.fields.entries()) {
      const input=fields[f.id], result=states[index], ok=result==='correct';
      if(ok) right++;
      input.setAttribute('aria-invalid',String(!ok));
      const info=input.parentElement.querySelector('.cr-fieldStatus');
      info.textContent=ok?'Верно':result==='wrong'?'Проверьте значение':result==='integer'?'Нужно целое число':'Введите число без единиц';
      info.dataset.ok=String(ok);
    }
    const ready=states.every(v=>v==='correct'||v==='wrong');
    feedback.dataset.ok=String(right===states.length);
    feedback.textContent=!ready?'Заполните все поля числами. Неполный ответ не записан в историю.':
      right===states.length?'Все значения верны. Действия в программе проверяются отдельно.':
      'Верных значений: '+right+' из '+states.length+'. Можно исправить ответ или открыть разбор.';
    review.hidden=!ready;
    if(ready && review.childElementCount===1)
      review.append(heading(3,'Как получить результат'),p(task.solution),heading(3,'Что проверить при расхождении'),p(task.pitfall));
    return ready;
  };
  for(const field of task.fields) {
    const input=attr(el('input',''),itemKey(field)), tip=attr(el('span','cr-fieldStatus'),itemKey(field)+'-status');
    input.type='text';input.inputMode='decimal';input.maxLength=32;input.autocomplete='off';
    input.value=values[field.id]??'';
    input.setAttribute('aria-describedby',tip.id);
    const label=el('label','',field.label+' ('+field.unit+')');label.htmlFor=input.id;
    fields[field.id]=input;
    const row=el('div','cr-field',label,input,tip);
    if(field.tolerance) row.append(muted('Допуск ±'+number(field.tolerance)+' '+field.unit));
    form.append(row);
    input.addEventListener('input',()=>{
      review.hidden=true;review.open=false;feedback.textContent='';
      for(const field of Object.values(fields)) {
        field.removeAttribute('aria-invalid');
        field.parentElement.querySelector('.cr-fieldStatus').textContent='';
      }
      book.change(record=>{
        record.drafts[id]={revision:revision(task),inputs:draftValues(task,current())};
        const progress=$('progress-'+id);
        if(progress) progress.textContent=shortState(task,record);
      });
    });
  }
  const submit=attr(el('button','primary','Проверить ответ'),'check-'+id);
  submit.type='submit';form.append(submit);
  form.onsubmit=event=>{
    event.preventDefault();
    const inputs=current(), states=assess(task,inputs);
    if(!showResults(states)) {
      fields[task.fields[states.findIndex(v=>v==='invalid'||v==='integer')].id].focus();
      return;
    }
    book.change(record=>{
      record.attempts[id]=addAttempt(record.attempts[id]??[],task,inputs);
      delete record.drafts[id];
      $('progress-'+id).textContent=shortState(task,record);
      if(!needsReview(task,record.attempts[id])) $('recheck-'+id)?.remove();
      $('history-'+id).replaceWith(history(task,record.attempts[id]));
    });
    review.open=false;
    submit.textContent='Проверить ещё раз';
    feedback.focus();
  };
  box.append(hint,form,feedback,review,history(task,entries));
  if(previous&&!unsaved) {
    const states=assess(task,values);
    showResults(states);
    if(!previous.ok && states.every(s=>s==='correct'))
      feedback.textContent='Ответ соответствует уточнённому допуску. Нажмите «Проверить ещё раз», чтобы записать новую проверку.';
    submit.textContent='Проверить ещё раз';
  }
  return box;
}

// Render a small SVG on the same numeric axis as the accessible text/table below it.
function svg(tag,props,content) {
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(props)) node.setAttribute(k,String(v));
  if(content!=null) node.textContent=content;
  return node;
}
function plot(label,width=320,height=134) {
  return svg('svg',{viewBox:'0 0 '+width+' '+height,role:'img','aria-label':label,class:'cr-svg'});
}
async function fig5Slice(rows,id) {
  const detail=id==='06';
  if(!await sameFig5Samples(rows)) throw Error();
  const window=detail?[105,200]:[99,105];
  const [a,b]=window;
  const subset=rows.slice(a*8-1,b*8);
  const x=t=>32+267*(t-a)/(b-a);
  const figure=plot('Архив Fig5. '+(detail?'Две кривые потенциала':'Импульс и маркеры разряда')+' от '+a+' до '+b+' мс');
  const label=(x,y,text,anchor='start')=>figure.append(svg('text',{x,y,'text-anchor':anchor},text));
  if(detail) {
    const values=subset.flatMap(row=>[row[2],row[5]]);
    const [lo,hi]=[Math.min(...values),Math.max(...values)];
    const y=v=>25+69*(hi-v)/(hi-lo||1);
    for(const [col,cls] of [[2,'cr-a'],[5,'cr-b']]) {
      const points=subset.map(row=>x(1000*row[1])+','+y(row[col])).join(' ');
      figure.append(svg('polyline',{points,class:cls}));
    }
    label(32,14,'Больше ↑');label(298,14,'Потенциал','end');
  } else {
    for(const [c,cy,legend] of [[8,35,'Вход'],[3,65,'CSNM'],[6,95,'IaF']]) {
      label(1,cy+4,legend);
      figure.append(svg('line',{x1:44,x2:299,y1:cy,y2:cy,class:'cr-axis'}));
      for(const row of subset) if(row[c]) {
        if(c===8) figure.append(svg('rect',{x:x(1000*row[0]),y:cy-13,width:x(1000*row[1])-x(1000*row[0])+.2,
          height:13,class:'cr-fill'}));
        else figure.append(svg('circle',{cx:x(1000*(row[0]+row[c+1])),cy,r:4,class:c===3?'cr-fill':'cr-alt'}));
      }
    }
  }
  figure.append(svg('line',{x1:32,x2:299,y1:103,y2:103,class:'cr-axis'}));
  label(32,123,number(a)+' мс');label(299,123,number(b)+' мс','end');
  const legend=detail?'Сплошная линия — CSNM, штриховая — IaF. Выше расположено большее значение потенциала.':
    'Закрашенный участок — входной импульс. Точки показывают разряды по маркеру и смещению.';
  const view=el('figure','cr-figure',figure,el('figcaption','',legend,' ',
    link('Выбрать точный отсчёт →','#fig5-signals')));
  if(id==='04' && !$('fig5-signals')) {
    const events=[];
    for(const [i,row] of subset.entries()) {
      for(const [model,marker] of [['CSNM',3],['IaF',6]]) {
        if(row[marker]===1) events.push([model+' · '+(a*8-1+i),number(row[0]*1000),
          number((row[marker+1]*1000).toFixed(6))]);
      }
    }
    view.append(attr(fold('Маркеры и смещения',table('Такты с маркером 1 на участке 99–105 мс',
      ['Модель и такт','t₀, мс','Смещение, мс'],events)),'courseMarkers'));
  }
  return view;
}
// The course can be installed without the publications reader. Offer the raw
// observations only. Do not select changed objects or count answers for the learner.
function irisPairs(records) {
  const pairs=[[4,5],[11,14]], size=10;
  const select=(name,choices)=>attr(el('select','',choices.map(text=>el('option','',text))),name);
  const pair=select('courseStages',pairs.map(([a,b])=>a+' и '+b));
  const range=select('courseObjects',Array.from({length:150/size},(_,i)=>(i*size+1)+'–'+(i+1)*size));
  const caption=status('','cr-muted'), target=el('div','');
  const box=attr(fold('Ответы по этапам',
    p('Цель равна 1 для объектов № 51–100 и 0 для остальных. D₁ — длина первой ветви в сегментах, S₁ — число синапсов на ней.'),
    el('div','cr-ranges',el('label','','Этапы',pair),el('label','','Объекты',range)),
    caption,target),'courseIrisPairs');
  function render() {
    const [a,b]=pairs[pair.selectedIndex], lo=size*range.selectedIndex;
    const values=[a,b].map(n=>{
      const r=records[n-1];
      return 'Этап '+n+'. D₁ = '+r.D[0]+', S₁ = '+r.S[0]+'.';
    });
    const data=Array.from({length:size},(_,i)=>{
      const k=lo+i;
      return [k+1,k>=50 && k<100 ? 1 : 0,records[a-1].bits[k],records[b-1].bits[k]];
    });
    caption.textContent=values.join(' ')+' Объекты № '+(lo+1)+'–'+(lo+size)+'.';
    target.replaceChildren(table('Архив Iris2022. Ответы по номерам объектов',
      ['№','Цель','Этап '+a,'Этап '+b],data));
  }
  pair.addEventListener('change',render);
  range.addEventListener('change',render);
  render();
  return box;
}

async function irisPlot(data) {
  const errors=data.publishedErrors;
  if(data.kind!=='archive' || data.version!==1 || data.initial!==51 || data.additional!==61 ||
     !Array.isArray(data.authorRecords) || data.authorRecords.length!==14 ||
     !Array.isArray(errors) || errors.length!==14) throw Error();
  const graph=plot('Число ошибок после каждого этапа дообучения. Значения доступны в таблице.',320,151);
  const rows=data.authorRecords.map((record,i)=>{
    if(typeof record.bits!=='string' || !/^[01]{150}$/.test(record.bits) ||
       ![record.D,record.S].every(v=>Array.isArray(v) && v.length===5 &&
         v.every(n=>Number.isSafeInteger(n) && n>=0))) throw Error();
    const wrong=[...record.bits].filter((v,k)=>(v==='1')!==(k>=50&&k<100)).length;
    if(wrong!==errors[i]) throw Error();
    const x=5+i*22, height=wrong*1.85;
    graph.append(svg('rect',{x,y:116-height,width:16,height,rx:2,class:'cr-fill'}),
      svg('text',{x:x+8,y:109-height,'text-anchor':'middle'},wrong),
      svg('text',{x:x+8,y:134,'text-anchor':'middle'},i+1));
    return [String(i+1),String(wrong),record.bits[50],record.bits[60]];
  });
  if(!await sameIrisRecords(data.authorRecords)) throw Error();
  return el('figure','cr-figure',graph,el('figcaption','','Сверху — число ошибок из 150. Снизу — этап.'),
    fold('Таблица этапов',table('Архив Iris2022. Ответы двух объектов',['Этап','Ошибки','№ 51','№ 61'],rows)),
    $('iris2022') ? null : irisPairs(data.authorRecords));
}
function starterTable(start) {
  if(start.schema!==1 || start.topic!=='09'||start.conditions.hz!==8000 || start.conditions.ticks!==3200 ||
      start.records.map(r=>r.variant).join('')!=='DEAC') throw Error();
  const box=attr(fold(start.title,p(start.source),p(start.reading),muted(start.scope)),'courseStarter');
  for(const variant of start.records) {
    const item=el('section','cr-record',heading(3,'Вариант '+variant.variant));
    item.dataset.variant=variant.variant;
    const commands=variant.commands.map(c=>c.tick+' → '+number(c.amplitude));
    item.append(p('Команды по порядку ввода. '+commands.join(' · ')),
      table('Выход генератора',['С такта','По такт','Уровень'],
        variant.intervals.map(v=>[v.first,v.last,number(v.level)])),
      table('Единичные маркеры',['Модель','Такты разрядов'],
        ['CSNM','IaF'].map(k=>[k,variant.markers[k].join(', ')||'Нет'])));
    box.append(item);
  }
  return box;
}

const jsonFiles=new Map();
async function load(url) {
  if(!jsonFiles.has(url)) {
    const done=fetch(url).then(response=>{
      if(!response.ok) throw Error();
      return response.json();
    }).catch(error=>{jsonFiles.delete(url);throw error;});
    jsonFiles.set(url,done);
  }
  return jsonFiles.get(url);
}

function illustration(topic,archive) {
  const id=topic.id;
  const box=el('div','cr-example');
  let result;
  if(id==='01'||id==='04'||id==='06') {
    result=archive.then(rows=>fig5Slice(rows,id));
  } else if(id==='02') {
    return table('Пример разметки при 8 000 Гц',['Такт','Начало, мс','Конец, мс'],
      [0,1,2].map(n=>[n,number(n/8),number((n+1)/8)]));
  } else if(id==='03') {
    return table('Две ветви модели Fig5',['Выход','Вход','Gain'],
      [['PGenerator.Output','CSNM.Input','0,3'],['PGenerator.Output','IaF.Input','1']]);
  } else if(id==='05') {
    const url='/archive/Iris2022.json';
    result=load(url).then(irisPlot).catch(error=>{jsonFiles.delete(url);throw error;});
  } else if(id==='07') return el('div','cr-example',
    p('Список X в секундах для ввода в «Серии»'),
    el('code','cr-values','0.015 0.060 0.090'),
    table('План серии. Номера повторов',['Поле X, с','Задержка, мс','Повторы'],
      [15,60,90].map(t=>[(t/1000).toFixed(3),t,'1 и 2'])));
  else if(id==='08') return table('Как установить происхождение',['Действие','Что сверить'],
    [['Запуск в фоне','Очередь, номер, инициатор'],['Продолжение','Номер прежнего задания и новую команду'],
      ['Повтор','Новый номер и ссылку на первичный расчёт']]);
  else if(id==='09') result=load('/course-starter.json').then(starterTable);
  else return null;
  box.append(status('Читаем сохранённые данные…'));
  result.then(view=>box.replaceChildren(view)).catch(()=>box.replaceChildren(
    status('Иллюстрация недоступна. Проверьте комплект данных портала. Условия задания остаются открыты.')));
  return box;
}

function reflection(topic) {
  const question=topic.reflection;
  const box=article(heading(2,'Ваш вывод'));
  const label=el('label','',question.question);label.htmlFor='courseNote';
  const note=attr(el('textarea',''),'courseNote');
  note.rows=4;note.maxLength=4000;note.autocomplete='off';
  note.value=notes.get(topic.id)??'';
  const criteria=fold('Критерии для самопроверки',list('ul',question.criteria));
  const about=attr(muted('Текст остаётся в памяти вкладки до перезагрузки. Перенесите нужный вывод в свой протокол. Свободный ответ программа не оценивает.'),'courseNoteAbout');
  note.setAttribute('aria-describedby',about.id);
  note.oninput=()=>notes.set(topic.id,note.value);
  box.append(label,note,about,criteria);
  return box;
}

function chapter(topic,state,archive) {
  const index=Number(topic.id);
  const next=pages.topics[index],prev=pages.topics[index-2];
  const nav=el('div','cr-row cr-next',
    prev?link('← '+prev.title,address(prev.id)):link('← Все темы','#course'),
    next?link(next.title+' →',address(next.id)):link('Все темы →','#course'));
  const intro=article(heading(2,'С чего начать'),p(topic.start),p(topic.concept),illustration(topic,archive));
  const work=article(heading(2,'Самостоятельная работа'),list('ol',topic.steps));
  const side=aside(topic,state);
  side.tabIndex=-1;
  const jump=button('К заданиям и материалам ↓','link cr-jump',()=>{
    side.focus({preventScroll:true}); side.scrollIntoView({block:'start'});
  });
  const body=el('div','cr-main',jump,intro,work,topic.tasks.map(t=>exercise(t,state)),reflection(topic),practice(topic,state),nav);
  return el('div','cr-layout',body,side);
}

export async function show(hash,moveFocus,archive) {
  if(location.hash!=='#'+hash || $('course').hidden) return;
  const token=++generation;
  const area=$('courseBody'), trail=$('courseTrail'), title=$('courseTitle');
  if(hash==='course/10') {
    active=null;
    area.replaceChildren(status('Открываем практикум…'));
    const {developer}=await import('./course-developer.js');
    if(token!==generation || location.hash!=='#'+hash || $('course').hidden) return;
    title.textContent='Периодический источник на C++';
    document.title=title.textContent+' · NeuroModeler';
    trail.replaceChildren(link('Курс','#course'),el('span','','Раздел 10 · Для разработчика'));
    area.replaceChildren(developer({el,attr,p,article,button,link,heading,fold,status,muted}));
    if(moveFocus && [document.body,$('main')].includes(document.activeElement)) title.focus({preventScroll:true});
    return;
  }
  const request=route(hash);
  area.replaceChildren(status('Открываем темы…'));
  pages??=validate(await load('/course.json'));
  if(token!==generation || location.hash!=='#'+hash || $('course').hidden) return;
  active=pages.topics.find(t=>t.id===request.topic)??null;
  const state=book.load();
  title.textContent=active?.title??'Практикум исследователя';
  document.title=title.textContent+' · NeuroModeler';
  trail.replaceChildren(active?link('Курс','#course'):el('span','','Курс'),
    el('span','',active?'Тема '+active.id+' из 9':'Все темы'));
  if(active) {
    area.replaceChildren(el('p','cr-lead',active.goal),chapter(active,state,archive));
  } else {
    area.replaceChildren(overview(pages,state));
    if(request.missing) area.prepend(p('Такой темы нет. Выберите тему из списка.'));
  }
  // A reader may already have reached an archive link while this page loaded.
  if(document.activeElement!==document.body && document.activeElement!==$('main')) return;
  const task=request.task && $('task-'+request.task);
  if(task) {
    task.focus({preventScroll:true});
    task.scrollIntoView({block:'start'});
  } else if(moveFocus) title.focus({preventScroll:true});
}

window.addEventListener('storage',event=>{
  if((event.key===storageKey || event.key===null) && event.newValue===null) {
    window.dispatchEvent(new Event('nm-course-clear'));
  }
  if(pages && location.hash!=='#course/10' && [storageKey,amplitudeKey,null].includes(event.key) && !$('course').hidden) {
    if(!active) $('courseBody').replaceChildren(overview(pages,book.load()));
    else updatePractice();
  }
});
