// Optional developer lab. No writes to the researcher workbook or requests to the dispatcher.
export const example = {S:2,W:3,P:8,A:0.75};
const defaults = {S:0,W:1,P:4,A:1};
const labels = {S:'StartTick',W:'WidthTicks',P:'PeriodTicks',A:'Amplitude'};
const ticks = 24;
const fmt = x=>String(x).replace('.',',');
export function readNumber(raw,integer=false) {
  const s=raw.trim();
  if(!(integer?/^\d+$/:/^(?:\d+(?:[.,]\d+)?|[.,]\d+)$/).test(s)) return NaN;
  const n=Number(s.replace(',','.'));
  return Number.isFinite(n) && (!integer || Number.isSafeInteger(n)) ? n : NaN;
}
export function problem({S,W,P,A}) {
  const count=x=>Number.isInteger(x) && x<=2147483647;
  if(!count(S) || S<0) return 'StartTick задаёт целый номер такта от 0 до 2 147 483 647.';
  if(!count(P) || P<1) return 'PeriodTicks должен быть целым от 1 до 2 147 483 647. Нулевой период не допускает вычисления остатка.';
  if(!count(W) || W<1 || W>P) return 'WidthTicks должен быть целым от 1 до PeriodTicks включительно. Уменьшите ширину или увеличьте период.';
  if(!Number.isFinite(A) || A<0 || A>1) return 'Amplitude задаётся числом от 0 до 1. Для дробной части используйте точку или запятую.';
  return '';
}
export function sample(shape,k) {
  if(problem(shape) || !Number.isSafeInteger(k) || k<0) return null;
  const {S,W,P,A}=shape;
  const phase=k<S?null:(k-S)%P;
  return {phase,value:phase!==null && phase<W?A:0};
}

// Fingerprints of the distributed Example01 inputs, with either LF or CRLF line endings.
export const inputs =
{
  "Interface.xml": [
    "3170df51b32416a9fad1e4f0f77117c6335a96058906c36e8ac88fb1250ee34e",
    "fd1638d8ac9076df9b7965f98ac3ac6ce57643340ccb987a93bd582545cb1bf5"
  ],
  "Model_00.xml": [
    "e423f3f537a04adc822d7f424ea32668892bd5e894e2b11009b27e8134684dcb",
    "74d156ceb17d1af98479d410dd7d32e803ad3f5396dfb2d06f6735d9ab8656a8"
  ],
  "Parameters_00.xml": [
    "3cec599f4e1f88d3a818ab316ec861f8cf6b2b0dfcad1746e47140b3e1eba859",
    "ef7dacc7510118b7eaeca228515f451ba72c5c0d8dee41230372a297ff9afa76"
  ],
  "project.ini": [
    "d5c0199bc7a8291cc463ead7f30ac746a3643431242b61bc582081adcc3b37dd",
    "945568918343e7aa65ae9ee445cfd3839b25bc44f079a999ca88ff0f723c8b26"
  ],
  "README.md": [
    "bf714a4cbac11e01f71a704a5d7d42ee8d3bd8f8134d8b05a0f5ad1257c39e4f",
    "019079779e8e1681f15a5e231345c5187c87df925f0e0343e5e631bd723a8984"
  ]
};

const keys=(obj,names)=>obj!==null && typeof obj==='object' && !Array.isArray(obj) &&
  Object.keys(obj).length===names.length && names.every(name=>Object.hasOwn(obj,name));
const stages=['save','console','designer'];
const names=['сохранение','повтор в консоли','повтор в окне'];
const on=new Set([2,3,4,10,11,12,18,19,20]);
export function reportProblem(report) {
  if(!keys(report,['inputs','executables','samples','standard','invalid_width']))
    return 'Нужен полный summary.json после запуска с параметром --standard.';
  const files=Object.keys(inputs);
  if(!keys(report.inputs,files)) return 'В протоколе нужны пять исходных файлов Example01.';
  for(const name of files)
    if(!inputs[name].includes(report.inputs[name])) return 'Отличается контрольная сумма исходного файла '+name+'.';
  const exe=report.executables;
  if(!keys(exe,['preflight','invalid-width','missing',...stages]) ||
     Object.values(exe).some(v=>typeof v!=='string' || !/^[a-f0-9]{64}$/.test(v)) ||
     !['preflight','invalid-width','save'].every(k=>exe[k]===exe.console) ||
     new Set([exe.console,exe.missing,exe.designer]).size!==3)
    return 'Проверьте контрольные суммы трёх разных программ. Учебная консоль должна оставаться одной и той же на четырёх шагах.';
  const bad=report.invalid_width, absent=report.standard;
  if(!keys(absent,['code','missing']) || absent.code!==1 || absent.missing!=='NCoursePulse')
    return 'В обычной сборке ожидается отказ загрузки из-за отсутствия NCoursePulse с кодом 1.';
  if(!keys(bad,['check_config','diagnostic','accepted_by_course']) || ![0,1,2].includes(bad.check_config) ||
     typeof bad.diagnostic!=='boolean' || bad.accepted_by_course!==false)
    return 'Требуется отрицательная проверка ширины. Пример с шириной больше периода принимать нельзя.';
  if(!bad.diagnostic && bad.check_config===0) return 'Код 0 без диагностики ширины недостаточен для вывода об отказе. Проверьте Build и Reset отдельно.';
  if(!keys(report.samples,stages)) return 'Нужны три ряда отсчётов для сохранения и повторного чтения.';
  for(const [i,key] of stages.entries()) {
    const row=report.samples[key];
    if(!Array.isArray(row) || row.length!==ticks) return 'Этап «'+names[i]+'» должен содержать 24 отсчёта.';
    for(let k=0;k<ticks;k++) {
      const expected=on.has(k)?0.75:0;
      if(row[k]!==expected) return 'Этап «'+names[i]+'», такт '+k+'. Ожидается '+fmt(expected)+'.';
    }
  }
  return '';
}

export function commands(windows) {
  const exe=windows?'.exe':'', py=windows?'python':'python3';
  const base='cmake -S . -B build-';
  const setup=' -G Ninja -DCMAKE_BUILD_TYPE=Release -DNMSDK_DEVELOPER_EXAMPLE=';
  const options=' -DNMSDK_DEPLOY_GUI_TO_BIN=OFF -DNMSDK_CONTROL_TEST=OFF -DNMSDK_EDUCATION_TEST=OFF';
  const app='build-course01/runtime/Release/NeuroModeler';
  return [
    base+'standard01'+setup+'OFF -DBUILD_TESTING=OFF'+options,
    'cmake --build build-standard01 --target NeuroModelerConsole --parallel 2',
    base+'course01'+setup+'ON -DBUILD_TESTING=OFF -DNMSDK_DEVELOPER_TESTS=ON -DNMSDK_PORTAL_NETWORK=OFF'+options,
    'cmake --build build-course01 --target NeuroModeler NeuroModelerConsole CoursePulseShape CoursePulseRegistry --parallel 2',
    'ctest --test-dir build-course01 -C Release -R "^Developer[.]CoursePulse[.]" --output-on-failure',
    py+' -B Developer/PulseExample/tests/roundtrip.py --console '+app+'Console'+exe+
      ' --gui '+app+exe+' --standard build-standard01/runtime/Release/NeuroModelerConsole'+exe+' --out evidence01'
  ];
}

export function developer({el,attr,p,article,button,link,heading,fold,status,muted}) {
  const h=t=>heading(2,t), code=t=>el('code','',t), bold=t=>el('strong','',t);
  const title=(i,t)=>el('p','cr-eyebrow',i+'  /  '+t);
  const row=(...nodes)=>el('div','cr-row',...nodes);
  const choice=(id,label,fn)=>attr(button(label,'quiet',fn),id);
  const result=(box,ok,text)=>{
    if(ok===null) box.removeAttribute('data-ok'); else box.dataset.ok=String(ok);
    box.textContent=text;
  };
  function field(id,label,value,integer) {
    const input=attr(el('input'),id);
    input.inputMode=integer?'numeric':'decimal';
    input.value=value; input.maxLength=20; input.autocomplete='off'; input.spellcheck=false;
    const hint=attr(el('span','dev-hint'),id+'Hint');
    input.setAttribute('aria-describedby',hint.id);
    return {box:el('label','cr-field',el('span','',label),input,hint),input,hint,
            value:()=>readNumber(input.value,integer)};
  }
  function options(id,items,choose) {
    const buttons=items.map(([name,caption],i)=>choice('dev'+name,caption,()=>set(i)));
    function set(i) {
      buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
      choose(i);
    }
    const group=el('div','dev-options',buttons);
    group.setAttribute('role','group');group.setAttribute('aria-label',id);
    set(0);
    return group;
  }
  function predictions() {
    const tasks=[
      ['End','Первый такт паузы после первого импульса',5,true,'К номеру первого активного такта прибавьте ширину. Правый конец интервала исключён.'],
      ['Level','Значение Output на такте 10',0.75,false,'Вычтите задержку 2. Остаток от деления на 8 определяет, попали ли мы в первые три такта периода.'],
      ['Count','Ненулевые отсчёты за такты 0–23',9,true,'Отметьте все начала через каждые 8 тактов от такта 2. Считайте отсчёты внутри интервалов, а не число интервалов.'],
      ['Width','Длительность импульса при 2000 Гц, мс',1.5,false,'Переведите ширину в миллисекунды по формуле 1000 · W / f. При удвоении частоты длительность уменьшается вдвое.']
    ];
    const note=attr(status('Ответьте для Example01. Допустимы точка и запятая.'),'devPredictionNote');
    const fields=tasks.map(([name,text,,integer])=>field('dev'+name,text,'',integer));
    const resetHint=i=>{
      const {hint,input}=fields[i];
      hint.textContent=''; hint.removeAttribute('data-ok'); input.removeAttribute('aria-invalid');
      result(note,null,'Ответ изменён. Повторите проверку.');
    };
    fields.forEach(({input},i)=>input.addEventListener('input',()=>resetHint(i)));
    const check=attr(el('button','primary','Проверить прогноз'),'devCheck');
    check.type='submit';
    const form=el('form','dev-stack',el('div','dev-grid',fields.map(f=>f.box)),row(check,choice('devClear','Очистить',()=>{
      fields.forEach(({input},i)=>{input.value='';resetHint(i);});
      result(note,null,'Прогноз очищен.'); fields[0].input.focus();
    })),note);
    form.addEventListener('submit',e=>{
      e.preventDefault();
      let count=0;
      fields.forEach(({input,hint,value},i)=>{
        const n=value(), ok=n===tasks[i][2];
        if(ok) count++;
        input.setAttribute('aria-invalid',String(!ok));
        result(hint,ok,ok?'Верно.':Number.isNaN(n)?(tasks[i][3]?'Введите целое число от нуля.':'Введите неотрицательное число.'):tasks[i][4]);
      });
      result(note,count===4,count===4?'Все четыре ответа верны. Проверьте два соседних такта 4 и 5 в разделе «Шаги».':'Верно '+count+' из 4. Подсказки приведены у полей.');
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('01','Самопроверка'),h('Где заканчивается импульс?'),
        p('Рассмотрим первые 24 вызова источника при частоте 1000 Гц. Нумерация тактов начинается с нуля. Каждый отсчёт занимает 1 мс. В последнем вопросе изменим частоту, сохранив параметры.'),
        el('div','dev-params',Object.entries(example).map(([k,v])=>el('span','',labels[k],bold(k+' = '+fmt(v))))),form)),
      el('aside','cr-side',article(h('Правило расчёта'),
        p('S задаёт задержку, W — ширину, P — период в тактах, A — безразмерный уровень. До такта S выход равен нулю. Затем на каждом такте k вычисляем остаток'),
        el('p','dev-equation','r = (k − S) mod P'),
        p('При r < W выдаём A. В остальных случаях выход равен нулю. Первый импульс занимает интервал [S, S + W).'),
        fold('Область значений',p('S — целое число от нуля, W и P — целые числа от единицы, W ≤ P. Амплитуда A лежит в пределах от 0 до 1 включительно.'))),
      article(h('Что измеряем'),
        el('div','dev-link',code('Stimulus.Output'),el('span','','↓'),code('Recorder.InputMatrixData')),
        p('Регистратор получает сигнал источника. Нейрона в схеме нет, поэтому число разрядов по этому ряду определить нельзя.'))));
  }

  function laboratory() {
    const fields=Object.entries(labels).map(([k,name])=>[k,field('dev'+name,name,fmt(example[k]),k!=='A')]);
    const note=attr(status(''),'devReading');
    const strip=el('div','dev-strip');
    strip.setAttribute('role','group'); strip.setAttribute('aria-label','Отсчёты выхода по тактам');
    const count=el('strong','dev-count');
    let shape=null, next=0;
    const step=attr(button('Шаг','primary',()=>advance(next+1)),'devStep');
    const end=choice('devFinish','До такта 23',()=>advance(ticks));
    const reset=choice('devReset','Применить и сбросить',initialize);
    const bar=(n,active)=>{
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('aria-hidden','true'); svg.setAttribute('viewBox','0 0 20 50');
      svg.setAttribute('preserveAspectRatio','none');
      const path=document.createElementNS(svg.namespaceURI,'path');
      const h=46*n;
      path.setAttribute('d','M0 49h20v-'+(h+2)+'H0Z');
      path.setAttribute('fill',active?'currentColor':'#7b908b');
      svg.append(path);
      return svg;
    };
    const cells=Array.from({length:ticks},(_,k)=>{
      const b=button('','dev-cell',()=>read(k));
      strip.append(b);return b;
    });
    function read(k) {
      const {phase,value}=sample(shape,k);
      const reason=phase===null?'идёт задержка':('остаток '+phase+(phase<shape.W?' < W, интервал активен':' ≥ W, пауза'));
      cells.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===k)));
      result(note,null,'Такт '+k+' начинается в '+fmt(k/1000)+' с. '+reason[0].toUpperCase()+reason.slice(1)+'. Output = '+fmt(value)+'.');
    }
    function sync() {
      count.textContent='Вычислено '+next+' из 24';
      step.disabled=end.disabled=!shape || next===ticks;
    }
    function clear() {
      next=0;shape=null;
      cells.forEach((b,k)=>{
        b.disabled=true;b.replaceChildren(el('span','',String(k)));
        b.setAttribute('aria-pressed','false');
        b.setAttribute('aria-label','Такт '+k+' ещё не рассчитан');
      });
      sync();
      result(note,null,'Параметры изменены. Примените их и сбросьте счётчик.');
    }
    function initialize() {
      clear();
      const values=Object.fromEntries(fields.map(([k,f])=>[k,f.value()]));
      const reason=problem(values);
      if(reason) return result(note,false,reason+' Сброс отклонён. Выход равен нулю.');
      shape=values;sync();
      result(note,true,'Сброс выполнен. Output = 0. Следующий вызов соответствует такту 0.');
    }
    function advance(n) {
      if(!shape || n>ticks) return;
      for(;next<n;next++) {
        const {phase,value}=sample(shape,next), b=cells[next];
        b.disabled=false;
        b.prepend(bar(value,phase!==null && phase<shape.W));
        b.setAttribute('aria-label','Такт '+next+', выход '+fmt(value));
      }
      sync();read(next-1);
    }
    const preset=data=>{
      fields.forEach(([k,f])=>{f.input.value=fmt(data[k]);});initialize();
    };
    fields.forEach(([,f])=>f.input.addEventListener('input',clear));
    initialize();
    const response=attr(status('Выберите вывод по результату проверки.'),'devBoundary');
    const answer=(name,caption,ok,text)=>choice(name,caption,()=>result(response,ok,text));
    const edge=field('devMismatch','Первый такт расхождения','',true);
    const feedback=status('Для сравнения используйте Example01.');
    edge.input.addEventListener('input',()=>result(feedback,null,'Проверьте новое значение.'));
    const compare=choice('devCompare','Сверить такт',()=>{
      const k=edge.value();
      if(k===5) result(feedback,true,'Верно. На такте 5 остаток равен 3. Ошибка в условии продлевает импульс на один такт.');
      else result(feedback,false,k===4?'Такт 4 входит в оба интервала. Проверьте следующий такт.':'Отметьте первый остаток, для которого условия r < W и r ≤ W различаются.');
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('02','Модель в браузере'),h('От сброса к первому отсчёту'),
        p('Сравните проект Example01 с новым экземпляром класса. Параметры меняются только в этой вкладке. Частота равна 1000 Гц.'),
        row(choice('devExample','Example01',()=>preset(example)),choice('devDefaults','Новый компонент',()=>preset(defaults))),
        el('div','dev-vars',fields.map(([,f])=>f.box)),row(reset,step,end),count,strip,note,
        muted('Числа под столбцами обозначают номера тактов. Выберите вычисленный такт, чтобы прочитать уровень и фазу импульса. Выбор сохраняет положение счётчика.')),
      article(h('Найдите ошибку в условии'),
        p('В копии алгоритма для Example01 программист заменил r < W на r ≤ W. На каком такте его результат впервые разойдётся с исходным?'),
        row(edge.box,compare),feedback),
      article(h('Проверка из консоли'),
        p('Для W = 3 и P = 2 команда --check-config завершилась с кодом 0. Допустим ли расчёт?'),
        row(answer('devAllow','Да, файл загружен',false,'Загрузка файла и связи проверены только частично. Проверьте допустимость ширины при Build и Reset.'),
            answer('devReject','Нет, ширина больше периода',true,'Верно. Компонент должен отказаться от инициализации ещё до деления. Проверьте отказ при Build и Reset, затем исправьте параметры.')),response)),
      el('aside','cr-side',article(h('Проверьте границы'),
        el('ol','',
          el('li','','Поставьте W = P. После задержки проверьте соседние периоды. Между импульсами не останется пауз.'),
          el('li','','При A = 0 сравните фазу и измеренный выход. Активный интервал сохранится даже при нулевом сигнале.'),
          el('li','','Задайте W > P, затем P = 0. Оба набора должны быть отклонены перед первым шагом.'),
          el('li','','Верните Example01. На активном такте сбросьте источник. До первого вызова выход снова равен нулю.'))),
      article(h('Порядок проверок'),
        p('В PulseShape.h сначала проверяются параметры. Далее сравнивают k и S. Вычитание из беззнакового счётчика до этой проверки дало бы неверную фазу при k < S.'),
        p('Изменение свойства в NCoursePulse.h требует новой инициализации. После вычисления выхода счётчик увеличивается на единицу.'))));
  }

  function build() {
    const body=el('ol','dev-steps');
    const system=options('Система сборки',[['Windows','Windows'],['Linux','Linux']],i=>{
      const cmd=commands(i===0);
      const block=(...numbers)=>el('pre','',code(numbers.map(j=>cmd[j]).join('\n')));
      body.replaceChildren(
        el('li','',i===0?'Откройте Developer PowerShell для x64 с настроенными MSVC и Qt. Запускайте команды из корня исходного дерева.':'Откройте терминал в корне исходного дерева. Проверьте компилятор C++20 и доступность модулей Qt в среде сборки.'),
        el('li','','Соберите обычную консоль в отдельном каталоге для проверки отсутствующего класса.',block(0,1)),
        el('li','','Включите учебный пример и соберите консоль, приложение и тесты.',block(2,3)),
        el('li','','Проверьте форму сигнала, регистрацию, ошибочные данные и проект. Если появились только два теста C++, проверьте, как CMake нашёл Python.',block(4)),
        el('li','','Запустите полную проверку проекта с обеими консольными программами. Каталог evidence01 должен быть новым.',block(5)),
        el('li','','В evidence01/summary.json сравните три ряда по 24 отсчёта. Первый получен при сохранении проекта, два других — после его открытия в новых процессах консоли и Проектировщика.'));
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('03','Работа на компьютере'),h('Две сборки из одной редакции'),
        p('Понадобятся исходники NeuroModeler с соответствующими подмодулями и средствами сборки проекта, C++20, Qt с модулем offscreen, CMake, Ninja и Python 3.10 или новее. Используйте отдельную рабочую копию.'),
        p('Проверьте наличие Developer/PulseExample и параметра NMSDK_DEVELOPER_EXAMPLE в корневом CMakeLists.txt. Если их нет, сначала подключите пример из комплекта разработчика по его инструкции. Повторно накладывать изменения не следует.'),
        system,body)),
      el('aside','cr-side',article(h('Устройство примера'),
        p('В каталоге Developer/PulseExample начните с README.md. Функция sample в PulseShape.h вычисляет один отсчёт. Класс NCoursePulse связывает это правило с четырьмя свойствами и матрицей Output.'),
        fold('Чем отличается NPulseSchedule',p('В существующем NPulseSchedule начало и длительность задаются в секундах. Пересекающиеся импульсы складываются. Для одного периодического сигнала с целыми границами достаточно счётчика тактов. Найдите оба способа задания в исходниках и сравните эффект изменения частоты.')),
        p('В DeveloperLibrary.h найдите CreateClassSamples. Имя класса NCoursePulse используется при загрузке схемы. Stimulus — имя его экземпляра в проекте.'),
        p('В Libraries/Libraries.cpp проверьте подключение библиотеки к обеим программам. После изменения регистрации их нужно пересобрать.')),
      article(h('Что проверить вручную'),
        p('В Проектировщике откройте рабочую копию Example01. Сверьте имена Stimulus и Recorder, классы NCoursePulse и UStatisticDoubleMatrix, а также направление связи от источника к регистратору. На остановленной модели выполните File → Save Config. Перезапустите приложение, снова откройте копию и сверьте четыре свойства и связь.'),
        p('Выберите Calculate → Reset, затем Run N steps и задайте 24 шага. Сохраните StatisticLog/Stimulus.Output.txt до нового сброса. На такте 2 ожидается отметка 0,002 с.'),
        fold('В отладчике',p('Соберите CoursePulseRegistry в отдельном каталоге Debug. Поставьте точки останова в NCoursePulse::initialize и NCoursePulse::ACalculate. Проверьте nextTick для тактов 0, 1, 2, 4 и 5 до записи Output(0,0).')))));
  }

  function protocol() {
    const file=attr(el('input'),'devFile');
    file.type='file';file.accept='.json,application/json';file.hidden=true;
    const pick=attr(button('Выбрать summary.json','primary',()=>file.click()),'devChoose');
    pick.setAttribute('aria-describedby','devValidation');
    const note=attr(status('Файл не выбран.'),'devValidation');
    let revision=0;
    file.addEventListener('change',async()=>{
      const selected=file.files[0], ticket=++revision;
      file.value='';
      if(!selected) return result(note,null,'Файл не выбран.');
      if(selected.size>16384) return result(note,false,'Файл больше 16 КиБ. Выберите только summary.json.');
      result(note,null,'Проверяем данные…');
      try {
        const report=JSON.parse(await selected.text());
        if(ticket!==revision) return;
        const reason=reportProblem(report);
        if(reason) return result(note,false,reason);
        const detail=report.invalid_width.diagnostic?'Указана диагностика недопустимой ширины.':
          'Диагностика ширины компонентом в файле не отмечена. Сверьте отказ Build и Reset отдельно.';
        result(note,true,'Пять отпечатков входов и три ряда по 24 отсчёта совпали с Example01. В протоколе указаны три разные программы и две отрицательные проверки. '+detail+' Факт исполнения отдельно не проверен.');
      } catch {
        if(ticket===revision) result(note,false,'Не удалось прочитать протокол JSON. Выберите summary.json из каталога проверки.');
      }
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('04','Сопоставление данных'),h('Сверка с Example01'),
        p('После шага «Сборка» выберите evidence01/summary.json. Файл до 16 КиБ читается в этой вкладке. Его данные не отправляются на сервер и не записываются в тетрадь.'),
        file,pick,note,
        choice('devForget','Убрать результат',()=>{revision++; file.value=''; result(note,null,'Файл не выбран.');}),
        fold('Что проверяет страница',
          p('Сверяются SHA-256 пяти файлов проекта, согласованность обозначений учебной консоли, обычной консоли и приложения, сообщения об отсутствии класса и отказе принять некорректную ширину. Для пяти файлов учтены окончания строк LF и CRLF.'),
          p('В каждом ряду выход должен равняться 0,75 на тактах 2–4, 10–12 и 18–20. На остальных тактах ожидается ноль. Проверка останавливается на первом различии.')))),
      el('aside','cr-side',article(h('Граница вывода'),
        p('Согласованность файла с примером не удостоверяет происхождение данных. Протокол можно составить вручную.'),
        p('Для проверки реального опыта сохраните редакцию исходников и подмодулей, версии компилятора и Qt, команды сборки, отчёт CTest, исполняемые файлы и исходные журналы. Укажите первый отличающийся отсчёт и условия сброса.'))));
  }
  const pages=[predictions(),laboratory(),build(),protocol()];
  const nav=options('Этапы практикума',[['Predict','Прогноз'],['Lab','Шаги'],['Build','Сборка'],['Report','Протокол']],
    active=>pages.forEach((section,i)=>section.hidden=i!==active));
  return attr(el('div','',
    el('p','cr-lead','Раздел 10 для разработчика. Сначала предскажем выход NCoursePulse, затем проверим алгоритм по тактам. Сборка и запуск выполняются отдельно на вашем компьютере. Самопроверка в общий результат курса не входит.'),
    nav,...pages,link('← К темам курса','#course','dev-back')),'courseDev');
}
