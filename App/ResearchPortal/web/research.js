// The reader only loads the embedded edition. Calculation and progress belong to the separate lessons.
const $=id=>document.getElementById(id);
const root=$('researchBody');
const view={query:'',ref:'',type:'',pilot:false};
const lesson=new Map([['28.01','#fig5'],['30.01','#iris2022']]);
const number=new Intl.NumberFormat('ru-RU',{maximumFractionDigits:9});
const fmt=v=>typeof v==='number'?number.format(v):String(v);
const lower=s=>s.toLowerCase().replaceAll('ё','е');
const route=id=>'#research/'+id;
let book, questions, loading, all, lastId;

function el(tag,cls='',text){
  const n=document.createElement(tag);
  if(cls)n.className=cls;
  if(text!==undefined)n.textContent=text;
  return n;
}
function wrap(tag,cls,...kids){const n=el(tag,cls);n.append(...kids);return n;}
function para(t){return el('p','',t);}
function link(href,text,cls=''){
  const n=el('a',cls,text);
  n.href=href;
  if(!href.startsWith('#')){
    const u=new URL(href);
    if(u.protocol!=='https:' || !['neuromodeler.ru','doi.org','ceur-ws.org','www.elibrary.ru'].includes(u.host))
      throw Error();
    n.target='_blank';n.rel='noopener noreferrer';
    n.append(el('span','rsExt',' ↗'));
  }
  return n;
}
function button(text,action,cls='quiet'){
  const b=el('button',cls,text);
  b.type='button';b.onclick=action;return b;
}
function details(label,...content){return wrap('details','rsDetails',el('summary','',label),...content);}
function table(caption,columns,rows){
  const t=el('table','rsTable');
  t.append(el('caption','',caption));
  const head=t.createTHead().insertRow();
  for(const col of columns){const th=el('th','',col);th.scope='col';head.append(th);}
  const body=t.createTBody();
  for(const row of rows){
    const tr=body.insertRow();
    row.forEach((v,i)=>{
      const cell=el(i?'td':'th','',fmt(v));
      if(!i)cell.scope='row';
      cell.dataset.label=columns[i];tr.append(cell);
    });
  }
  return t;
}
function tag(text,caution=false){return el('span',caution?'rsTag rsCaution':'rsTag',text);}
function actionLink(item){
  return link(item.lesson,item.id==='28.01'?'Измерить в Fig5':'Разобрать этапы в Iris2022','quiet');
}
function option(id,text,items){
  const control=el('select');control.id=id;
  control.add(new Option(text,''));
  for(const [k,v] of items)control.add(new Option(v,k));
  return control;
}
function changedTitle(title){
  $('researchTitle').textContent=title;
  document.title=title+' · NeuroModeler';
}
function matches(row,words){
  return (!view.ref || view.ref===String(row.work.ref)) && (!view.type || view.type===row.item.relation)
    && (!view.pilot || row.item.lesson) && words.every(s=>row.search.includes(s));
}
function catalog(returning){
  changedTitle('Разбор публикаций');
  const search=el('input');search.type='search';search.id='researchSearch';
  search.placeholder='Тема, автор, вариант или номер';search.value=view.query;
  const refs=option('researchWork','Все работы',book.works.map(w=>[w.ref,
    '['+w.ref+'] '+w.authors.split(',')[0]+' · '+w.year]));
  const type=option('researchType','Все связи',Object.entries(book.relationLabels));
  const only=el('input');only.type='checkbox';only.id='researchOnly';
  const reset=button('Сбросить',()=>{search.value=refs.value=type.value='';only.checked=false;update();search.focus();});
  refs.value=view.ref;type.value=view.type;only.checked=view.pilot;
  const total=el('p','rsCount');total.id='researchCount';total.setAttribute('role','status');
  const panel=wrap('div','panel rsFilters',
    wrap('div','rsInputs',wrap('label','','Поиск',search),wrap('label','','Публикация',refs),
      wrap('label','','Связь с работой',type)),
    wrap('div','rsTools',wrap('label','',only,'Только с практикумом'),reset,total));
  const list=el('div','rsList');list.id='researchList';
  let previous;
  function update(){
    Object.assign(view,{query:search.value,ref:refs.value,type:type.value,pilot:only.checked});
    const terms=lower(search.value.trim()).split(/\s+/);
    const rows=all.filter(row=>matches(row,terms));
    total.textContent='Работ '+new Set(rows.map(r=>r.work)).size+' из '+book.works.length+
      ' · Заданий '+rows.length+' из '+all.length;
    previous=undefined;list.replaceChildren();
    for(const {work,item} of rows){
      if(previous!==work){
        previous=work;
        const info=wrap('div','rsBook',el('p','rsMeta','['+work.ref+'] · '+work.year),
          el('h2','',work.title),el('p','rsSmall',work.authors));
        list.append(wrap('article','panel rsWork',info,el('div','rsQuestions')));
      }
      const a=link(route(item.id),'','rsQuestion');
      a.dataset.study=item.id;
      const meta=wrap('span','rsRow',el('span','rsIndex',item.id),el('span','',item.topicTitle));
      if(item.lesson)meta.append(tag('Практикум'));
      if(item.status==='disputed')meta.append(tag('Нужна сверка',true));
      a.append(meta,el('span','rsAsk',item.question));
      list.lastElementChild.lastElementChild.append(a);
    }
    if(!rows.length)list.append(para('Задания не найдены. Измените запрос или сбросьте фильтры.'));
  }
  search.oninput=refs.onchange=type.onchange=only.onchange=update;
  const topic=link(route('topic-110'),'Кабельная модель · где измерен максимум?');
  topic.id='cableOpen';
  root.replaceChildren(el('p','rsLead','Начните с исследовательского вопроса. Изучите сохранённые данные и сверьте свой вывод. В Fig5 и Iris2022 есть упражнения по архивным записям.'),
    wrap('div','rsIntro',el('span','rsSmall','Пример измерения'),link(route('05.02'),'Сколько разрядов в пачке?')),
    wrap('div','rsIntro',el('span','rsSmall','Самостоятельная тема 110'),topic),panel,list,
    el('p','rsSmall',book.notice));
  update();
  if(returning && lastId){
    const back=lastId==='topic-110'?topic:list.querySelector('[data-study="'+lastId+'"]');
    if(back){back.focus({preventScroll:true});back.scrollIntoView({block:'center'});}
  }
}
function marker(work,code){
  const id=Number(code.slice(1));
  const spot=work.locators.find(s=>code[0]==='F'?s.figures.includes(id):
    code[0]==='T'?s.tables.includes(id || null):s.filePage===id);
  if(!spot)throw Error();
  const what=code[0]==='F'?'Рис. '+id:code[0]==='T'?(id?'Табл. '+id:'Таблица без номера'):'Текст';
  let where=spot.printPage?'с. '+spot.printPage:'лист '+spot.filePage;
  if(spot.volumeFilePage)where+=' · лист выпуска '+spot.volumeFilePage;
  return what+' · '+where;
}
function provenance(w,x){
  const loc=wrap('ul','rsLoc',...x.markers.map(m=>el('li','',marker(w,m))));
  const links=el('div','rsLinks');
  if(w.sourceUrl)links.append(link(w.sourceUrl,w.doi?'DOI '+w.doi:
    w.sourceUrl.includes('elibrary.ru')?'Карточка в eLIBRARY':'Публикация'));
  links.append(link(w.bibliography,'Библиография ['+w.ref+']'),link(x.url,'Материалы сайта · '+x.page));
  const title=el('h2','','Первоисточник');
  const box=wrap('aside','panel rsSource',title,el('h3','',w.title),para(w.authors),el('p','rsSmall',w.edition),
    el('h3','','Где искать'),para(w.pageBasis),loc,links);
  const scope=[x.registered?'Тема связана с работой в каталоге программы.':'Этой связи нет в каталоге программы.',
    x.citedOnPage?'Страница сайта ссылается на работу.':'На странице сайта нет ссылки на эту работу.',
    x.listedInIndex?'В библиографии есть обратная ссылка.':'В библиографии нет обратной ссылки на эту страницу.'];
  box.append(details('Редакция и привязка',para(w.limits),para(scope.join(' '))));
  const variants=x.variants.map(s=>el('li','',s.split(':').at(-1)));
  box.append(details('Связанные варианты · '+variants.length,
    para('Перечень относится к теме. Вывод ограничен условиями данного задания.'),
    wrap('ul','rsVariants',...variants)));
  return box;
}
function traceBlock(d){
  const div=el('div','rsData');
  div.append(el('p','rsSmall',fmt(d.rows)+' тактов · '+fmt(d.nominalHz)+' Гц · шаг '+fmt(d.stepUs)+' мкс'));
  if(d.mode===1)div.append(para('Генерация разрядов отключена. Участков тела '+d.Ns+', длина дендрита '+d.Nd+'.'));
  div.append(table('Передние фронты',['Сигнал','Всего','Первые такты'],
    Object.entries(d.fronts).map(([k,r])=>[k,r.count,r.firstThreeTicks.length?r.firstThreeTicks.join(', '):'Нет фронтов'])));
  if(d.counts32000)div.append(table('Два окна наблюдения',['Сигнал','Первые 32 000','Вся запись','Последний такт события'],
    Object.keys(d.counts32000).map(k=>[k,d.counts32000[k],d.fronts[k].count,d.lastTicks[k]])));
  if(d.range)div.append(table('Диапазоны сигналов',['Сигнал','Минимум','Максимум'],
    Object.entries(d.range).map(([k,x])=>[k,...x])));
  if(d.maximum!==undefined)div.append(table('Потенциал в условных единицах',['Перед первым','Перед вторым','Максимум'],
    [[...d.beforePulses,d.maximum]]));
  if(d.lastInputTick!==undefined)div.append(para('Последний передний фронт входного сигнала приходится на такт '+d.lastInputTick+'.'));
  if(d.lastFiveTicks)div.append(para('Пять последних фронтов Multi.Signal приходятся на такты '+d.lastFiveTicks.join(', ')+'.'));
  if(d.points)div.append(table(d.points[0].unit==='ms'?'Задержка, мс':'Максимум потенциала, условные единицы',
    ['Точка','Архив','По графику','Контрольный столбец'],d.points.map(x=>[x.case,x.archive,x.graph,x.native])));
  for(const [cell,events] of Object.entries(d.events||{})){
    div.append(table('Разряды · '+cell,['Такт','Смещение, мс','Время, мс'],events.map(x=>[x.tick,x.offsetMs,x.timeMs])));
    if(d.firstPeakMs)div.append(para('Вершина на участке 105–200 мс по концу такта · '+fmt(d.firstPeakMs[cell])+' мс.'));
  }
  return div;
}

// Preserve distinctions between classification by object, paired outputs and aggregate totals.
function dataBlock(name) {
  const d=book.evidence[name], rows=Object.entries(d);
  if(d.fronts)return traceBlock(d);
  const outcomes=['Верный одиночный','Ошибочный одиночный','Нет ответа','Несколько'];
  const numbers=x=>[x.correct,x.wrong,x.silent,x.multiple];
  const errors=series=>table('Ошибки на 150 объектах',['Этап','Число ошибок'],series.map((n,i)=>[i+1,n]));
  switch(name){
    case 'figure04':return table('Метки на рисунке 4',['Вход','Mixed','Slow','Первый вход, с'],
      [[d.input,d.Mixed,d.Slow,d.firstInputS]]);
    case 'cold22':return table('Обучение на объекте № 22',['Вариант','Итерации','Такты','Время модели, с'],
      rows.map(([k,r])=>[k,r.iterations,r.ticks,r.seconds]));
    case 'Mixed':
    case 'Equal':{
      const summary=table('Обучение за всю серию',['Режим','Паттерны','Время модели, с'],
        rows.map(([k,r])=>[k,r.patterns,r.modelSeconds]));
      if(d.A.steps22===undefined)return summary;
      return wrap('div','rsData',summary,para('В режиме Equal-22-A для обучения на объекте № 22 потребовалось '+fmt(d.A.steps22)+' итерации.'));
    }
    case 'presetIII':return table('Результаты проверки при лимите '+d.C.limitSeconds+' с в режиме C',
      ['Режим','Проверено структур','Получено ответов','Не завершено'],
      rows.map(([k,r])=>[k,r.patterns,r.spikes,r.unfinished??0]));
    case 'fixed22':return table('Число предъявлений',['Режим','Всего','Завершение','Эффективные шаги'],
      rows.map(([k,r])=>[k,r.total,r.tail,r.effective]));
    case 'MC01':
    case 'MC02':
    case 'Spike':return table('Решения по '+d.n+' объектам',['Прототипы по классам',...outcomes],
      [[d.counts,...numbers(d)]]);
    case 'holdout':{
      const data=rows.map(([key,r])=>[key.split('-')[0]+' · '+fmt(r.threshold*1000),r]);
      return wrap('div','rsData',
        table('Оценка пар «объект — выход»',['Вариант · порог, мВ','Сбалансированная точность'],
          data.map(([label,r])=>[label,r.ba])),
        table('Решения по объектам',['Вариант · порог, мВ',...outcomes],
          data.map(([label,r])=>[label,...numbers(r)])));
    }
    case 'Iris2022':return wrap('div','rsData',
      table('Изменённые ответы',['Объект','Этап 4','Этап 5'],d.answers04to05),
      table('Сохранение ответа',['Этап','Ответ на № 51','Ответ на № 61','Ложные срабатывания','Пропуски'],
        Object.entries(d.selectivity).map(([k,r])=>[k,r.iris51,r.iris61,r.fp,r.fn])),errors(d.errors));
    case 'IrisOrder':return wrap('div','rsData',
      table('Все различия в решениях',['Этап','Объект','Iris2022','IrisOrder'],
        d.changes.map(x=>[x.stage,x.object,x.Iris2022,x.IrisOrder])),errors(d.errors));
    case 'epoch-51-61':return errors(d.console);
    case 'IrisMean2022':return table('Средний паттерн',['В публикации','В реконструкции','Ложные срабатывания','Пропуски'],
      [[d.paper.errors,d.control.errors,d.control.fp,d.control.fn]]);
    case 'mean':return wrap('div','rsData',
      table('Число ошибок',['Столбец исторической таблицы','Ошибки'],
        [['Архив',d.archive],['Текущая версия в отчёте',d.current],['Совместимый режим',d.compat],['Реконструкция',d.reconstruction]]),
      table('Сопоставление ответов на одни и те же 150 объектов',['Показатель','Объекты'],
        [['Расхождения архива и совместимого режима',d.archiveVsCompat],
         ['Ошибки архива, исправленные в реконструкции',d.corrected],
         ['Новые ошибки в реконструкции по сравнению с архивом',d.newErrors]]));
    case 'pairs':return table('Порядок предъявления',['Вариант','Целевой объект','Дополнительный объект','Номер режима'],
      rows.map(([k,r])=>[k,r.target,r.additional,r.managed]));
    case 'gain107':return wrap('div','rsData',
      table('Пресинаптическое торможение · число разрядов',
        ['Реализация','Gain','Выключено','Включено'],
        d.flatMap(r=>[
          ['MATLAB',r.gain,r.off,r.on],
          ['Article',r.gain,r.off,r.on],
          ['Bio',r.gain,r.bioOff,r.bioOn],
          ['Bio2',r.gain,r.bioOff,r.bioOn],
          ['BioMidpoint',r.gain,r.off,r.on],
          ['Bio2Midpoint',r.gain,r.off,r.on]])),
      para('Article обозначает NArticleNeuron. В PulseLib у Bio и Bio2 сохранён исходный метод. У BioMidpoint и Bio2Midpoint изменён способ расчёта синапса, ионного канала и низкопороговой зоны. В C++ шаг соответствует 64 кГц. Ряд MATLAB с переменным шагом приведён к этой сетке для сравнения потенциалов.'));
    default:throw Error();
  }
}

function svg(tag,attrs,text){
  const n=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
  if(text!==undefined)n.textContent=text;
  return n;
}
function measurement(d){
  const size=option('researchLength','',[['4','L = 4'],['1','L = 1']]);
  const span=option('researchWindow','',[200,100,50].map(n=>[n,'0–'+n+' мс']));
  size.remove(0);span.remove(0);
  const plot=el('div','rsDiagram');
  const chosen=el('p','rsReadout');chosen.id='researchEvents';chosen.setAttribute('role','status');
  const label=el('p','rsSmall'), start=d.fronts['PGenerator.Output'].firstThreeTicks[0];
  const fields=['По рисунку 5','По ряду Signal','По ряду LTZone.Output'].map((_,i)=>{
    const a=el('input');a.id=['researchPaper','researchSignal','researchComposite'][i];
    a.type='text';a.inputMode='numeric';a.maxLength=3;a.autocomplete='off';return a;
  });
  const reason=wrap('fieldset','rsReasons',el('legend','','Какой вывод допустим?'));
  for(const [key,text] of [
    ['one','Частоту разрядов определяет только размер тела.'],
    ['joint','Меняются и размер тела, и коэффициент перезаряда. Причину расхождения ещё нужно проверить.'],
    ['same','Совпадение числа разрядов доказывает совпадение обеих записей.']]){
    const radio=el('input');radio.type='radio';radio.name='researchReason';radio.value=key;
    reason.append(wrap('label','',radio,text));
  }
  const feedback=el('p','rsFeedback');feedback.id='researchFeedback';feedback.setAttribute('role','status');
  function reset(){
    feedback.textContent='';delete feedback.dataset.state;
  }
  function draw(){
    const L='L'+size.value, width=Number(span.value);
    const channels=[L+'.Signal','N'+L+'.LTZone.Output'];
    const ms=t=>(t-start)*1000/d.nominalHz;
    label.textContent='Таблица 1 работы [5] · коэффициент перезаряда '+fmt(d.feedback[L])+
      '. Рисунок 5 справа · при L = '+size.value+' значение Nₚ равно '+d.paperCount[L]+'.';
    const chart=svg('svg',{viewBox:'0 0 448 178',role:'img','aria-label':'Фронты после входного импульса. Выберите метку под графиком для чтения такта и времени.'});
    for(let i=0;i<=4;i++){
      const x=24+i*100;
      chart.append(svg('line',{x1:x,x2:x,y1:30,y2:142,class:'rsGrid'}),
        svg('text',{x,y:165,'text-anchor':'middle'},fmt(i*width/4)));
    }
    const marks=[];
    channels.forEach((ch,j)=>{
      const y=68+69*j;
      const events=d.eventTicks[ch].filter(t=>ms(t)<width);
      chart.append(svg('text',{x:24,y:y-43},ch),
        svg('line',{x1:24,x2:424,y1:y,y2:y,class:'rsBase'}));
      const buttons=wrap('div','rsMarks',el('span','',ch));
      for(const tick of events){
        const x=24+400*ms(tick)/width;
        const stripe=svg('line',{x1:x,x2:x,y1:y-33,y2:y,class:j?'rsOrange':'rsTeal'});
        chart.append(stripe);
        const b=button(fmt(ms(tick)),null);
        b.setAttribute('aria-label',ch+' · '+fmt(ms(tick))+' мс');
        b.setAttribute('aria-pressed','false');
        b.onclick=()=>{
          plot.querySelectorAll('button').forEach(n=>n.setAttribute('aria-pressed',String(n===b)));
          chart.querySelectorAll('line').forEach(n=>n.classList.toggle('rsCurrent',n===stripe));
          chosen.textContent=ch+' · такт '+tick+' · '+fmt(ms(tick))+' мс после стимула.';
        };
        buttons.append(b);
      }
      marks.push(buttons);
    });
    plot.replaceChildren(chart,el('p','rsAxis','Время после стимула, мс'),...marks);
    chosen.textContent='Выберите время фронта под диаграммой, чтобы увидеть его такт.';
  }
  size.onchange=()=>{form.reset();reset();draw();};
  span.onchange=draw;
  const form=el('form','rsMeasure');
  const check=el('button','primary','Проверить измерение');check.type='submit';check.id='researchCheck';
  form.append(el('h3','','Каково Nₚ на рисунке и сколько фронтов в каждом ряду за 200 мс?'),
    wrap('div','rsInputs',...fields.map((a,i)=>wrap('label','',['Рисунок 5','Signal','LTZone.Output'][i],a))),
    reason,check,feedback);
  form.oninput=reset;
  form.onsubmit=e=>{
    e.preventDefault();
    const L='L'+size.value;
    const expect=[d.paperCount[L],d.eventTicks[L+'.Signal'].length,d.eventTicks['N'+L+'.LTZone.Output'].length];
    const wrong=fields.findIndex((a,i)=>!/^\d+$/.test(a.value.trim()) || Number(a.value)!==expect[i]);
    feedback.dataset.state='retry';
    if(wrong===0)feedback.textContent='Сверьте число для выбранного L со значением по рисунку 5 над диаграммой.';
    else if(wrong>0)feedback.textContent='Проверьте ряд '+(wrong===1?L+'.Signal':'N'+L+'.LTZone.Output')+
      ' на полном участке от 0 до 200 мс. Считайте каждую вертикальную метку один раз.';
    else if(form.elements.researchReason.value!=='joint')feedback.textContent='Числа верны. Сравните оба параметра в таблице 1 и подумайте, какой вывод следует из этого сопоставления.';
    else{
      feedback.dataset.state='ok';
      feedback.textContent=L==='L4'?'Верно. На рисунке три разряда, в обоих рядах четыре. Причина расхождения не установлена.':
        'Верно. Число разрядов на рисунке совпало с числом фронтов у составной модели. Для проверки времени отдельных разрядов этого недостаточно.';
    }
  };
  draw();
  return wrap('div','rsStudy',el('h3','','Фронты разрядов в N02Size'),
    para('Сопоставьте две реализации при L = 4, затем при L = 1. Время отсчитано от начала такта '+start+
      '. На один такт приходится '+fmt(d.stepUs)+' мкс. Правая граница окна в подсчёт не входит. Signal — выход NArticleNeuron, LTZone.Output — выход составной модели PulseLib.'),
    wrap('div','rsTools',wrap('label','','Размер тела',size),wrap('label','','Участок после стимула',span)),label,plot,chosen,form);
}

function rules(item){
  const rules=book.readingRules;
  const texts=[rules[0].replace(' T0 обозначает таблицу без номера.','')];
  if(item.topic.startsWith('neuron:')){
    texts.push(rules[1],rules[2]);
    if(item.evidence.some(k=>book.evidence[k].nominalHz===32000))texts.push(rules[3]);
    if(item.evidence.some(k=>book.evidence[k].points))
      texts.push('У рисунков 6 и 7 работы [28] измерен максимум Output[0], у рисунка 8 — задержка первого разряда с поправкой Output[2]. Архивные величины вычислены по ряду, графические получены оцифровкой рисунка, контрольные взяты из отдельного столбца сводки. Число десятичных знаков не характеризует точность считывания рисунка.');
  } else if(item.id.startsWith('30.')||item.id==='34.02')texts.push(rules[5].split(' В серии рисунков')[0]);
  return details('Как читать данные',...texts.map(para));
}
// A checked answer survives a visit to a pilot within this tab. It carries no course credit.
const selections=new Map();

function decision(id,blocks){
  const task=questions[id];
  const form=el('form','rsMeasure rsDecision');
  form.id='researchDecision';
  const options=wrap('fieldset','rsReasons',el('legend','',task.question));
  const result=el('p','rsFeedback');
  result.id='researchReasoning';
  result.setAttribute('role','status');
  const controls=task.options.map((option,i)=>{
    const radio=el('input');
    radio.type='radio';radio.name='conclusion';radio.value=String(i);
    options.append(wrap('label','',radio,el('span','',option.text)));
    return radio;
  });
  const check=el('button','primary','Проверить вывод');
  check.type='submit';check.id='researchDecide';
  check.setAttribute('aria-controls',result.id);
  const reconsider=button('Начать заново',()=>{
    form.reset();clear();controls[0].focus();
  });
  reconsider.id='researchAgain';
  const toolbar=wrap('div','rsTools',check,reconsider);
  if(task.basis.length){
    const showData=button('К данным',()=>{
      for(const block of blocks)block.open=true;
      blocks[0].querySelector('summary').focus();
      blocks[0].scrollIntoView({block:'start'});
    });
    showData.id='researchBasis';
    toolbar.append(showData);
  }
  function clear(){
    selections.delete(id);
    result.textContent='';
    delete result.dataset.state;
  }
  function explain(i){
    const valid=i===task.answer;
    const prefix=valid?'Верно. ':'Проверьте ещё раз. ';
    result.textContent=prefix+task.options[i].feedback;
    result.dataset.state=valid?'ok':'retry';
    selections.set(id,i);
  }
  form.oninput=clear;
  form.onsubmit=event=>{
    event.preventDefault();
    const i=controls.findIndex(r=>r.checked);
    if(i===-1){
      result.textContent='Выберите один из трёх вариантов.';
      result.dataset.state='empty';controls[0].focus();
    }else explain(i);
  };
  form.append(el('h3','','Проверьте свой вывод'),options,toolbar,result,
    el('p','rsSmall','Проверенный ответ сохраняется до обновления страницы. В курс он не переносится.'));
  if(selections.has(id)){
    const index=selections.get(id);
    controls[index].checked=true;
    explain(index);
  }
  return form;
}

// input_data.txt rows 51, 61 and 134, rounded to microseconds. The first
// vector is common to Stage01..14. The other fourteen come from Lag01..14.
// test_iris_pairs.py reads all 28 files independently and verifies both XMLs.
const irisDelaysUs={
  "51":[[150000,100000,125424,108333,200000],[152750,105750,129750,113250,200750],[153250,106250,130250,113750,200750],[153750,106750,130750,114250,200250],[154250,107250,131250,114750,200250],[154750,107750,131750,115250,200250],[155250,107750,131750,115250,200250],[155750,108250,131750,115250,200250],[156250,108750,131750,115250,200250],[156750,109250,131750,115250,200250],[157250,109750,131750,115250,200250],[157750,110250,131750,115250,200750],[158250,110750,131750,115250,200750],[158750,110250,131750,115250,200750],[158250,110250,131750,115250,200750]],
  "61":[[38889,0,84746,75000,200000],[41750,5250,89250,80250,200750],[42250,6250,89750,80250,200250],[42750,6750,90250,80750,200250],[43250,7250,90750,81250,200250],[43750,7750,91250,81750,200250],[44250,8250,91250,82250,200750],[44750,8750,91250,82250,200750],[45250,9250,91250,82250,200750],[45750,9750,91250,82250,200750],[46250,9750,91250,82250,200750],[46750,10750,91250,82250,200750],[47250,11250,91250,82250,200750],[47750,10750,91250,82250,200750],[47250,10750,91250,82250,200750]],
  "134":[[111111,66667,138983,116667,200000],[114250,72250,143750,121750,200750],[114750,72750,144250,122250,200750],[115250,73250,144750,122750,200250],[115750,73750,145250,123250,200250],[116250,74250,145250,123750,200250],[116750,74750,145750,123750,200750],[117250,75250,145750,123750,200750],[117750,75750,145750,123750,200750],[118250,76250,145250,123750,200750],[118750,76750,145250,123750,200750],[119250,77250,145250,123750,200250],[119750,77750,145750,123750,200750],[120250,77250,145750,123750,200750],[119750,77250,145750,123750,200750]]
};

// Separate Windows console runs. These are deliberately absent from the author archive.
const irisControls={
  "Stage05": "000000000000000000000000000000000000000000000000001111111111011111010101111111111110001111111111111100000000000000000100000000000001010000000000000000",
  "Lag05": "000000000000000000000000000000000000000000000000001111110111011111010101011110111110001111111111111100000000000000000100000000000001000000000000000000",
  "Lag06": "000000000000000000000000000000000000000000000000001111111111111111011101111111111110001111111111111100000000000000000100000001000001000000000000000000",
  "Stage06": "000000000000000000000000000000000000000000000000001111111111111111111101111111111110001111111111111100000000000000000100000001000001011000000000000000"
};

function irisRunTable(stage,id,ref){
  const summary=[],differences=[];
  for(const name of ['Stage'+stage,'Lag'+stage]){
    const bits=irisControls[name];
    const changed=[];
    let fp=0,fn=0;
    for(let i=1;i<=150;i++){
      const answer=Number(bits[i-1]);
      if(bits[i-1]!==ref.bits[i-1])changed.push(i);
      if(i>=51 && i<=100)fn+=1-answer;
      else fp+=answer;
    }
    summary.push([name,bits[id-1],fp,fn,fp+fn,changed.length]);
    if(changed.length)differences.push(para(name+' расходится с архивом на объектах № '+changed.join(', ')+'.'));
  }
  return details('Сравнить с расчётами на этапе '+stage,
    para('В Windows по отдельности запустили два проекта в консоли NeuroModeler 0.0.0.21. За 101 с модельного времени каждый проект выдал 150 ответов. Здесь приведены сохранённые результаты.'),
    table('Этап '+stage+' · расхождения считаем по отношению к авторской записи',
      ['Источник','№ '+id,'Ложные отклики','Пропуски','Ошибки','Расхождения'],
      [['Архив',ref.bits[id-1],ref.fp,ref.fn,ref.total,'—'],...summary]),
    ...differences,
    para('Число ошибок получаем при сравнении с классами объектов. Число расхождений получаем при сравнении двух записей. Сопоставьте обе величины.'),
    para('Параметры реконструкции подбирали с учётом архива. Совпадение ответов на этих объектах не устанавливает единственности реконструкции или точности на новых данных.'));
}

function irisPairs(item){
  const area=el('section','rsStudy');
  area.id='irisPairs';
  const notice=el('p','rsSmall');
  notice.setAttribute('role','status');
  const open=button('Сравнить входы двух проектов',async()=>{
    open.disabled=true;
    notice.textContent='Проверяем архив Iris2022…';
    try{
      const {readArchive}=await import('./iris.js');
      const {stages}=await readArchive();
      const names=stages.map((_,i)=>String(i+1).padStart(2,'0'));
      const keys=names.flatMap(n=>['stage','lag'].map(s=>'structural:variant:replay-'+s+'-'+n));
      if(keys.length!==item.variants.length || !keys.every(key=>item.variants.includes(key)))throw Error();
      const content=irisContrast(stages,names);
      area.replaceChildren(content);
      if(area.isConnected && !$('research').hidden)content.querySelector('select').focus();
    }catch{
      open.disabled=false;
      notice.textContent='Не удалось проверить архив или состав пар. Проверьте локальные данные и повторите сравнение.';
    }
  });
  open.id='irisPairsOpen';
  area.append(open,notice);
  return area;
}

// Match transfer.py fronts(start=0, period=1334) for the fifth input only.
// Keep the two absolute clock readings separate. Reassociating the subtraction
// changes the result at boundaries in double precision.
function fifthFront(id,delayUs){
  const origin=(id-1)*1334, offset=delayUs/1e6+0.1;
  const k=Math.trunc(offset*2000);
  return k+Number((origin+k)*500/1e6-origin*500/1e6<offset);
}

function irisContrast(stages,names){
  const stage=option('pairStage','',names.map(n=>[n,'Этап '+n]));
  const object=option('pairObject','',Object.keys(irisDelaysUs).map(n=>[n,'№ '+n]));
  stage.remove(0);object.remove(0);
  stage.value='05';object.value='61';
  const rows=el('div','rsData');
  const answer=el('input');answer.id='pairShift';answer.inputMode='decimal';answer.autocomplete='off';
  const feedback=el('p','rsFeedback');feedback.id='pairFeedback';feedback.setAttribute('role','status');
  const check=el('button','primary','Проверить разность');check.type='submit';
  const task=wrap('form','rsMeasure',
    wrap('label','','На сколько миллисекунд увеличилась задержка пятого входа в файле?',answer),
    el('p','rsSmall','Вычтите задержку Stage из задержки Lag. Укажите до трёх знаков после запятой. Сравните результат с одним тактом при частоте 2 кГц.'),
    wrap('div','rsTools',check),feedback);
  const ticks=el('input');ticks.id='pairTicks';ticks.inputMode='numeric';ticks.autocomplete='off';
  const explain=el('p','rsSmall');explain.id='pairIndices';
  const timing=el('p','rsFeedback');timing.id='pairTiming';timing.setAttribute('role','status');
  const compare=el('button','primary','Проверить сдвиг');compare.type='submit';
  const gridTask=wrap('form','rsMeasure',el('h4','','Что получится на сетке тактов?'),explain,
    wrap('label','','На сколько тактов позже начинается импульс в Lag? Если фронты совпали, введите 0.',ticks),
    wrap('div','rsTools',compare),timing,
    el('p','rsSmall','Это отдельный расчёт по формуле fronts из transfer.py. Отсчёт начинается с нуля, на каждый объект отведено 1 334 такта. Входной файл Lag уже содержит поправку на передачу по ветви. Прибавлять её второй раз нельзя.'));
  gridTask.id='pairGrid';
  function resetTicks(){
    timing.textContent='';delete timing.dataset.state;ticks.removeAttribute('aria-invalid');
  }
  ticks.oninput=resetTicks;
  function indices(){
    const id=Number(object.value), data=irisDelaysUs[id];
    return [fifthFront(id,data[0][4]),fifthFront(id,data[Number(stage.value)][4])];
  }
  gridTask.onsubmit=event=>{
    event.preventDefault();
    if(gridTask.hidden)return;
    const [a,b]=indices(), diff=b-a;
    const valid=ticks.value.trim()===String(diff);
    ticks.setAttribute('aria-invalid',String(!valid));
    timing.dataset.state=valid?'ok':'retry';
    timing.textContent=valid?
      'Верно. Сдвиг фронта на сетке равен '+fmt(diff*0.5)+' мс. Разность задержек в файлах и разность номеров тактов описывают разные величины. Чтобы установить время импульса в программе, нужна запись генератора.':
      'Вычтите номер такта Stage из номера такта Lag. Введите целое число тактов. Миллисекунды здесь переводить в такты не требуется.';
    if(!valid)ticks.focus();
  };
  function reset(){
    feedback.textContent='';delete feedback.dataset.state;answer.removeAttribute('aria-invalid');
    gridTask.hidden=true;ticks.value='';explain.textContent='';resetTicks();
  }
  answer.oninput=reset;
  task.onsubmit=event=>{
    event.preventDefault();
    const text=answer.value.trim().replace(',','.');
    const delays=irisDelaysUs[object.value], n=Number(stage.value);
    const shift=(delays[n][4]-delays[0][4])/1000;
    const valid=/^0?\.\d{1,3}$/.test(text) && Number(text)===shift;
    feedback.dataset.state=valid?'ok':'retry';
    answer.setAttribute('aria-invalid',String(!valid));
    if(valid){
      feedback.textContent='Верно. В файлах разность равна '+fmt(shift)+' мс. Пятая ветвь состоит из одного сегмента. Один такт составляет 0,5 мс.';
      const [a,b]=indices();
      explain.textContent='Пятый вход для объекта № '+object.value+'. По расчёту с учётом начальной задержки 100 мс фронт в Stage приходится на такт '+a+', в Lag на такт '+b+'. Номера отсчитаны от начала предъявления. На границе такта результат сравнения зависит от точности представления времени в программе.';
      gridTask.hidden=false;
    }else{
      feedback.textContent='Сравните два последних числа в строке 5. Введите разность в миллисекундах без обозначения единицы.';
      answer.focus();
    }
  };
  function render(){
    const n=Number(stage.value), id=Number(object.value);
    const {D,S,bits,published}=stages[n-1];
    const record=Number(bits[id-1]), expected=Number(id>=51 && id<=100);
    const delays=irisDelaysUs[id];
    const status=record===expected?'верное решение':record?'ложный отклик':'пропуск';
    const title='replay-stage-'+stage.value+' и replay-lag-'+stage.value+' · объект № '+id;
    const grid=table(title,['Вход','D','S','Stage, мс','Lag, мс'],
      D.map((d,i)=>[i+1,d,S[i],delays[0][i]/1000,delays[n][i]/1000]));
    rows.replaceChildren(grid,el('p','rsSmall','По таблице 1 статьи [30] на этом этапе ошибок — '+published+
      ' из 150. Для № '+id+' ожидается '+expected+', ответ в авторской записи — '+record+' ('+status+'). 1 означает наличие отклика, 0 — его отсутствие.'));
    if(n===5 || n===6)rows.append(irisRunTable(stage.value,id,stages[n-1]));
    else rows.append(el('p','rsSmall','Сохранённые расчёты двух проектов доступны для этапов 05 и 06.'));
    answer.value='';reset();
  }
  stage.onchange=object.onchange=render;
  render();
  return wrap('div','rsData',el('h3','','Что меняется при одной и той же структуре?'),
    para('Выберите объект № 61. Сначала сопоставьте два проекта этапа 05, затем повторите сравнение на этапе 06. Проследите за пятым входом, который задаёт калибровочный импульс.'),
    wrap('div','rsTools',wrap('label','','Этап обучения',stage),wrap('label','','Объект',object)),
    para('Внутри пары длина ветви D в сегментах и число синапсов S совпадают. Между этапами структура меняется. Столбцы Stage и Lag показывают задержки из файлов input_data.txt с округлением до 0,001 мс.'),
    rows,task,gridTask,para('В обоих проектах обучение выключено. Пары проверяют распознавание при заданной структуре. По одной разности входных задержек нельзя установить, изменится ли ответ нейрона.'),
    link('#iris2022','Посмотреть все 150 ответов на каждом этапе →'));
}

function detail({work:w,item:x}){
  changedTitle(x.topicTitle);
  const trail=wrap('div','trail',link('#research','Все задания'),el('span','','Работа ['+w.ref+']'),
    el('strong','','Задание '+x.id));
  const card=el('article','panel rsCase'); card.dataset.study=x.id;
  const meta=wrap('div','rsRow',tag(book.relationLabels[x.relation]),
    tag(book.statusLabels[x.status],['contrast','disputed'].includes(x.status)));
  const size=x.id==='05.02';
  card.append(meta,el('h2','',x.question),el('h3','','Условия сравнения'),
    para(size?'На листе 7 авторской редакции 2012 года справа на рисунке 5 показано среднее число импульсов в пачке Nₚ в зависимости от числа участков тела L. Коэффициент перезаряда берём из продолжения таблицы 1 на том же листе. Сравните ординату с числом фронтов в двух архивных рядах после одного стимула.':x.conditions));
  if(size)card.append(measurement(book.evidence.N02Size));
  if(x.id==='28.08')card.append(para('Числа на странице 107 совпадают с результатами MATLAB в серии Common64. Откройте таблицу ниже и сравните шесть реализаций при одном и том же усилении. Для каждой вычтите число разрядов без торможения из числа с торможением.'));
  if(x.id==='30.05')card.append(irisPairs(x));
  const blocks=x.evidence.map(key=>details(book.evidenceLabels[key],dataBlock(key)));
  card.append(...blocks,rules(x),decision(x.id,blocks));
  const result=wrap('div','rsAnswer',el('h3','','Наблюдение'),para(x.observation),
    el('h3','','Вывод'),para(x.interpretation),el('h3','','Границы вывода'),para(x.limit));
  result.id='researchSolution';result.hidden=true;
  const reveal=button('Открыть ответ',()=>{
    result.hidden=!result.hidden;
    reveal.setAttribute('aria-expanded',String(!result.hidden));
    reveal.textContent=result.hidden?'Открыть ответ':'Скрыть ответ';
    if(!result.hidden)reveal.scrollIntoView({block:'start'});
  },'primary');
  reveal.id='researchReveal';reveal.setAttribute('aria-controls',result.id);
  reveal.setAttribute('aria-expanded','false');
  card.append(reveal,result);
  if(x.lesson)card.append(wrap('div','rsPractice',el('h3','','Самостоятельная работа с архивом'),
    para('Откройте сохранённые данные и проверьте вывод. Для выполнения упражнения новый расчёт не требуется.'),actionLink(x)));
  else card.append(el('p','rsSmall','Это задание разбирают по сохранённым материалам. Запуск расчёта на этой странице не предусмотрен.'));
  if($('course')){
    const exercise={
      '28.01':['04/04a','04 · Измерить задержку первого разряда'],
      '30.01':['05/05a','05 · Сопоставить этапы 4 и 5'],
      '30.05':['05','05 · Исследовать изменение структуры при обучении']
    }[x.id];
    if(exercise)card.append(link('#course/'+exercise[0],'Перейти к теме курса '+exercise[1],'quiet'));
  }
  const links=el('div','rsSiblings');
  for(const s of w.experiments)if(s!==x)links.append(link(route(s.id),s.id+' · '+s.question));
  const source=provenance(w,x);
  if(links.childElementCount)source.append(details('Ещё по этой работе',links));
  root.replaceChildren(trail,wrap('div','rsLayout',card,source));
}
// An independent topic. The two configurations, the parameter sweep and the
// separate 8 kHz control have different inputs and must remain distinguishable.
const cable110={"projects":[["CableNeuronMulti",200,10,20,-0.055,0.838837,1.5],["CableNeuronMulti_Lengths",4000,100,200,0,-0.061484,1.5]],"series":[[200,100,100,1.5,12.270849],[200,50,150,1.5,5.086526],[500,100,400,0.5,-0.07],[500,50,450,2,-0.069355],[1000,100,900,0.5,-0.07],[1000,50,950,0.5,-0.07]],"control":[[0,62,-0.056059,48,null],[1,63,1.13165,53,51]]};
function cable110Page(){
  changedTitle('Где измерен максимум потенциала?');
  const trail=wrap('div','trail',link('#research','Все задания'),el('span','','Самостоятельная тема 110'));
  const box=el('article','panel rsCase');box.id='cable110';
  const source=el('aside','panel rsSource');source.setAttribute('aria-label','Основания и ограничения');
  box.append(wrap('div','rsRow',tag('Кабельная модель'),tag('Сохранённые данные')),
    el('h2','','Что меняется при уменьшении шага сетки?'),
    para('Потенциал в кабельной модели вычисляется в узлах вдоль волокна. В этой реализации на правой границе поддерживается потенциал покоя. Канал выдаёт значение в последнем внутреннем узле.'),
    para('Длина кабеля L во всех шести условиях кратна пространственному шагу Δx. Последний внутренний узел расположен на расстоянии x = L − Δx от начала кабеля. Сравните первые две строки, затем найдите строки, в которых максимум зарегистрирован уже при первом отсчёте.'),
    para('План «Кабель» для CableNeuronMulti. Частота расчёта 2 кГц, один такт длится 0,5 мс. В каждой точке серии сохранён итог 400 тактов. Время первого максимума tₘₐₓ отсчитывается от начала записи по правым границам тактов.'),
    table('Шесть условий серии при 2 кГц',['L, мкм','Δx, мкм','x, мкм','tₘₐₓ, мс','Максимум, усл. ед.'],cable110.series));
  const form=el('form','rsMeasure');
  const count=el('input');count.id='cableFirst';count.inputMode='numeric';count.autocomplete='off';
  const reasons=el('fieldset','rsReasons');
  reasons.append(el('legend','','Какой вывод следует из первых двух строк?'));
  for(const [key,caption] of [
    ['speed','Равенство времени максимума означает одинаковую скорость распространения возбуждения.'],
    ['position','При одинаковой длине меняются шаг и положение точки наблюдения. По этой паре нельзя отделить влияние шага от влияния положения узла.'],
    ['endpoint','В обеих строках измерен потенциал в одной и той же точке на правой границе.']
  ]){
    const radio=el('input');radio.type='radio';radio.name='cableReason';radio.value=key;
    reasons.append(wrap('label','',radio,caption));
  }
  const check=el('button','primary','Проверить вывод');check.id='cableCheck';check.type='submit';
  const note=el('p','rsFeedback');note.id='cableFeedback';note.setAttribute('role','status');
  count.setAttribute('aria-describedby',note.id);
  const answer=wrap('div','rsAnswer',
    el('h3','','Наблюдение'),
    para('При длине 200 мкм узел измерения сместился со 100 до 150 мкм. Обе метки максимума равны 1,5 мс, но величина максимума изменилась. Чтобы оценить влияние шага, следует сохранять физическое положение точки наблюдения.'),
    el('h3','','Граница вывода'),
    para('В трёх строках максимум равен уровню покоя −0,07 усл. ед. и впервые отмечен через 0,5 мс. Это время первого отсчёта. Оно не устанавливает ни факт прихода возбуждения, ни задержку внутри такта.'));
  answer.hidden=true;answer.id='cableAnswer';check.setAttribute('aria-controls',answer.id);
  function clear(){
    note.textContent='';delete note.dataset.state;answer.hidden=true;
    count.removeAttribute('aria-invalid');
  }
  form.oninput=clear;
  form.onsubmit=event=>{
    event.preventDefault();clear();
    const text=count.value.trim(), value=form.elements.namedItem('cableReason').value;
    if(!/^[0-6]$/.test(text)){
      count.setAttribute('aria-invalid','true');note.textContent='Введите целое число от 0 до 6.';count.focus();return;
    }
    if(Number(text)!==cable110.series.filter(row=>row[3]===0.5).length){
      count.setAttribute('aria-invalid','true');
      note.textContent='Сосчитайте все строки с tₘₐₓ = 0,5 мс. Каждую пару длины и шага учитывайте один раз.';return;
    }
    if(value!=='position'){
      note.textContent=value==='speed'?'Число строк верно. По двум меткам максимума нельзя определить скорость фронта. Сравните координаты узлов.':
        value==='endpoint'?'Число строк верно. Проверьте столбец x, где указано место измерения.':'Число строк верно. Выберите вывод.';return;
    }
    note.dataset.state='ok';note.textContent='Верно. Время максимума совпало в разных точках кабеля.';
    answer.hidden=false;
  };
  form.append(wrap('label','','В скольких строках максимум достигнут уже при первом отсчёте?',count),reasons,
    wrap('div','rsTools',check,button('Сбросить ответ',()=>{form.reset();clear();count.focus();})),note);
  box.append(form,answer);
  box.append(details('Чем различаются два исходных проекта при 2 кГц',
    para('В обоих проектах выбран канал CableNeuron3.Soma1.ExcChannel.Output. Отсчёты взяты из контрольных записей текущих конфигураций, по 200 мс каждая. Единичный импульс подан с начала записи на 1 мс.'),
    table('Параметры кабеля и порог LTZone',['Проект','L, мкм','Δx, мкм','Диаметр, мкм','Порог, усл. ед.'],
      cable110.projects.map(r=>r.slice(0,5))),
    table('Максимум за 200 мс',['Проект','Максимум, усл. ед.','tₘₐₓ, мс'],cable110.projects.map(r=>[r[0],r[5],r[6]])),
    para('Изменились сразу несколько параметров. Два проекта не образуют пару, пригодную для измерения влияния только длины. План из шести условий выше построен на первом проекте.')));
  box.append(details('Отдельный контроль при 8 кГц и длине 200 мкм',
    para('В этом эксперименте задан один возбуждающий синапс. Диаметр равен 20 мкм, шаг вдоль кабеля 10 мкм, порог равен 1 усл. ед. За 30 мс записано 240 тактов. Импульс единичной амплитуды начинается в 5 мс и длится 1 мс. Такты нумеруются с нуля.'),
    para('При ContinuousCable = 0 внутренние узлы начинают каждый такт с потенциала покоя. При значении 1 переносят распределение потенциала из предыдущего такта.'),
    table('Контрольный канал CableNeuron3',['Режим','Шагов внутри такта','Максимум, усл. ед.','Такт максимума','Первый фронт, такт'],
      cable110.control.map(([mode,steps,peak,tick,front])=>[mode,steps,peak,tick,front??'Нет'])),
    para('В режиме 1 первый переход выхода CableNeuron3.LTZone.Output от 0 к 1 зарегистрирован в такте 51. Максимум канала пришёлся на такт 53. Метки правых границ этих тактов различаются на 2 × 0,125 = 0,25 мс.'),
    para('Различается и число внутренних шагов интегрирования. Наблюдаемую разницу нельзя приписать исключительно переносу состояния. Сравнение этих двух режимов не устанавливает эквивалентность кабельной и сегментной моделей.')));
  source.append(el('h3','','Основание задания'),
    link('https://neuromodeler.ru/index.php?Itemid=676&id=110&lang=ru&option=com_content&view=article','Тема 110 на сайте NeuroModeler'),
    para('Тема не имеет прямой привязки к публикации в каталоге. Здесь рассмотрена только кабельная часть. Измеряемая величина во всех трёх наборах данных — выход CableNeuron3.Soma1.ExcChannel.Output.'),
    el('h3','','Где найти данные'),
    para('В окне «Нейронные эксперименты» откройте вкладку «Темы» и выберите «Распространение возбуждения в кабельной и сегментной моделях». Проекты CableNeuronMulti и CableNeuronMulti_Lengths доступны отдельно.'),
    para('Для первого проекта план «Кабель» задаёт длину ModelMaxLength и шаг dx. В сводке Sweeps.json сохранено по одному измерению на условие. Два исходных ряда хранятся в контрольных записях лаборатории.'),
    para('Контроль 8 кГц описан в Cable.json. Два ряда проверены по таблице Comparison.csv для CableNeuron3. Нового расчёта на этой странице нет.'),
    link('#research','Вернуться к заданиям'));
  root.replaceChildren(trail,wrap('div','rsLayout',box,source));
}

async function load(){
  const [response,exercises]=await Promise.all([fetch('/ScienceCatalog.json'),fetch('/ScienceDecisions.json')]);
  if(!response.ok||!exercises.ok)throw Error();
  const [data,quiz]=await Promise.all([response.json(),exercises.json()]);
  if(quiz.schema!==1||quiz.locale!=='ru'||!quiz.items||Array.isArray(quiz.items))throw Error();
  if(data.schema!==1||data.locale!=='ru'||data.scope!=='published')throw Error();
  const list=data.works.flatMap(work=>work.experiments.map(item=>{
    if((item.lesson||'')!==(lesson.get(item.id)||''))throw Error();
    const q=quiz.items[item.id];
    const nonempty=s=>typeof s==='string' && s.trim().length>0;
    if(!q||!nonempty(q.question)||!Array.isArray(q.basis)||q.basis.length!==item.evidence.length||
        q.basis.some((key,i)=>key!==item.evidence[i])||!Number.isInteger(q.answer)||q.answer<0||q.answer>2||
        !Array.isArray(q.options)||q.options.length!==3||q.options.some(o=>!nonempty(o.text)||!nonempty(o.feedback))||
        new Set(q.options.map(o=>o.text)).size!==3)throw Error();
    const search=lower([work.ref,work.title,work.authors,work.doi,work.year,item.id,item.topicTitle,
      item.question,item.conditions,item.page,...item.variants,...item.evidence,
      ...item.evidence.flatMap(k=>Object.keys(data.evidence[k].fronts||{}))].join(' '));
    return {work,item,search};
  }));
  if(!list.length||new Set(list.map(r=>r.item.id)).size!==list.length)throw Error();
  if(Object.keys(quiz.items).length!==list.length)throw Error();
  all=list;book=data;questions=quiz.items;
}
export async function show(hash,moveFocus){
  if(!book)await (loading??=load().catch(error=>{loading=null;throw error;}));
  if(location.hash.slice(1)!==hash || $('research').hidden)return;
  if(hash==='research'){
    catalog(moveFocus);lastId=undefined;return;
  }
  if(hash==='research/topic-110'){
    lastId='topic-110';cable110Page();return;
  }
  const found=all.find(r=>route(r.item.id)==='#'+hash);
  if(!found){
    changedTitle('Задание не найдено');lastId=undefined;
    root.replaceChildren(para('В этой версии каталога такого номера нет.'),link('#research','Все задания'));return;
  }
  lastId=found.item.id;detail(found);
}
