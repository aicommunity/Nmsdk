import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const root='Reports/StructTrainAutoPreset/Validation', tmp='Reports/StructTrainAutoPreset/_work/validation';
const wb=Workbook.create(), levels=['I','II','III'];
const rows=(await Promise.all(levels.map(async l=>JSON.parse(await fs.readFile(root+'/'+l+'/results.json','utf8'))))).flat();
const summary=wb.worksheets.add('Сравнение'), tests=wb.worksheets.add('Запуски'), details=wb.worksheets.add('Входы'), shapes=wb.worksheets.add('Структура'), history=wb.worksheets.add('Архив');
const keys=[...new Set(rows.map(r=>r.key))];
const val=(s,addr,v)=>s.getRange(addr).values=[[v]];
function layout(s,title,header,n,widths,source){
  s.showGridLines=false;
  const block=s.getRangeByIndexes(0,0,n+6,header.length+1);
  block.format.font={name:'Helvetica Neue',size:10,color:'#192E42'};
  block.format.verticalAlignment='center';
  s.getRange('A1:A6').format.columnWidth=2.83203125;
  widths.forEach((v,i)=>s.getRangeByIndexes(1,i+1,n+5,1).format.columnWidth=v);
  val(s,'B2',title);val(s,'B3',s.name);val(s,'B5',source);
  s.getRange('B5').format.font.italic=true;
  s.getRange('B2').format.font={size:14,name:'Helvetica Neue',bold:true,color:'#153D54'};
  s.getRangeByIndexes(1,1,1,header.length).format.borders={bottom:{style:'thin',color:'#9BBAC3'}};
  const h=s.getRangeByIndexes(5,1,1,header.length);
  h.values=[header];h.format.fill='#F2F2F2';h.format.font.bold=true;
  h.format.horizontalAlignment='center';h.format.rowHeight=30;h.format.wrapText=true;
  const b=s.getRangeByIndexes(6,1,n,header.length);
  b.format.rowHeight=14;b.format.horizontalAlignment='right';
  s.getRangeByIndexes(6,1,n,1).format.horizontalAlignment='left';
  s.freezePanes.freezeRows(6);s.freezePanes.freezeColumns(4);
}
const write=(s,a)=>s.getRangeByIndexes(6,1,a.length,a[0].length).values=a;
const fmt=(s,col,n,code)=>s.getRange(col+'7:'+col+(6+n)).setNumberFormat(code);
const state=r=>r.state==='limit'?'лимит':r.mode==='B'?'без обучения':'завершено';
const base=r=>[r.label,r.key,r.mode,r.rep];
const body=rows.map(r=>[...base(r),state(r),r.train_s,r.check_s??null,r.total_s??null,r.iterations,r.editsD,r.editsS,r.preset_us,r.wall,r.max_ms??null,r.rms_ms??null,r.span_ms??null,r.unit?.relmax??null,r.unit?.relrms??null,r.own?.relmax??null,r.cal?.relmax??null,r.neutral?.sum??null,r.working?.sum??null,r.spike??null,r.working?.spikes[0]??null,r.builds,r.neutral?.sum_t??null,r.working?.sum_t??null,...['own','unit','cal'].flatMap(k=>[r[k]?.maximum??null,r[k]?.rms??null,r[k]?.relrms??null]),r.no_peak?.join(', ')||null]);
layout(tests,'Все независимые запуски',['Версия','Iris','Режим','Повтор','Результат','Обучение, с','Контроль, с','Всего, с','Итерации','Изм. длины','Изм. числа связей','Подготовка, мкс','Процесс, с','Макс. Δt, мс','СКО Δt, мс','Размах, мс','Макс. к эталону','СКО к эталону','Макс. к цели','Макс. к соме 5','Σ пик при 100','Σ пик при 0,0115','Спайк','Первый спайк, с','Сборки','Σ время 100, с','Σ вр. 0,0115, с',...['цель','эталон','сома 5'].flatMap(x=>['Макс. |ΔA|, '+x,'СКО ΔA, '+x,'Отн. СКО, '+x]),'Без пика, вход'],body.length,[12,12,11,11,18,14,14,14,11,12,13,16,13,13,13,12,14,14,14,14,15,15,10,14,10,...Array(12).fill(16)],'По results.json каждой версии. Лимит означает незавершённое обучение за 100 с. Пустое время пика означает отсутствие измерения или положительного отклика. Относительные ошибки даны в процентах.');
write(tests,body);
for(const c of ['G','H','I','N','Y'])fmt(tests,c,body.length,'0.0000');
for(const c of ['O','P','Q','M'])fmt(tests,c,body.length,'0.000');
for(const c of ['R','S','T','U'])fmt(tests,c,body.length,'0.00%');
for(const c of ['V','W'])fmt(tests,c,body.length,'0.000000');
for(const c of ['AA','AB','AC','AD','AF','AG','AI','AJ'])fmt(tests,c,body.length,'0.000000');
for(const c of ['AE','AH','AK'])fmt(tests,c,body.length,'0.00%');
const per=rows.flatMap(r=>r.final.D.map((v,j)=>[...base(r),j+1,r.initial.D[j],r.initial.S[j],v,r.final.S[j],r.no_peak?.includes(j+1)?null:r.neutral?.t[j]??null,r.neutral?.a[j]??null,r.working?.t[j]??null,r.working?.a[j]??null,r.target?.[j]??null,r.unit_amp,r.tau_s?.[j][0]??null,r.tau_s?.[j][1]??null,r.dt?.[j]??null,r.unit?.diff[j]??null,r.own?.diff[j]??null,r.cal?.diff[j]??null,r.unit?.relative[j]??null,r.own?.relative[j]??null,r.cal?.relative[j]??null,r.neutral?.inputs[j]??null,r.working?.inputs[j]??null]));
layout(details,'Дендриты и сомы по входам',['Версия','Iris','Режим','Повтор','Вход','Длина до','Связи до','Длина после','Связи после','Пик 100, с','Ампл. 100','Пик 0,0115, с','Ампл. 0,0115','Своя цель','Эталон','Мин. T, с','Макс. T, с','Δt, мс','ΔA к эталону','ΔA к цели','ΔA к соме 5','Отн. к эталону','Отн. к цели','Отн. к соме 5','Имп. 100, с','Имп. 0,0115, с'],per.length,[12,11,11,11,10,10,10,11,11,13,15,14,15,15,15,15,15,12,15,15,15,15,15,15,15,15],'По results.json. Вход 5 калибровочный. Знак отклонения соответствует измерению минус эталон. T измерена на входном сегменте.');
write(details,per);
for(const c of 'KLMNOPQRTUV')fmt(details,c,per.length,'0.000000');
fmt(details,'S',per.length,'0.000');
for(const c of 'WXY')fmt(details,c,per.length,'0.00%');
for(const c of ['Z','AA'])fmt(details,c,per.length,'0.0000');
const phys=JSON.parse(await fs.readFile(tmp+'/physics.json','utf8'));
layout(shapes,'Параметры входных сегментов',['Версия','Iris','Режим','Повтор','Вход','Реком. D','Реком. S','Принят','T расч., с','R до, Ом','C до, Ф','R после, Ом','C после, Ф','Мин. R синапса, Ом','Макс. R синапса, Ом','Мин. вес','Макс. вес','Операции D','Операции S','Реком. R, Ом','Реком. C, Ф'],phys.length,[12,11,11,11,10,11,11,11,15,16,15,16,15,17,17,10,10,14,14,17,17],'По dendrites.csv. Для исходной интеграции и версии после слияний показана последняя попытка расчёта. Векторы всех контактов сохранены в CSV.');
write(shapes,phys);
for(const c of 'JKLMNOPUV')fmt(shapes,c,phys.length,'0.00000E+00');
const archive=JSON.parse(await fs.readFile(tmp+'/archive.json','utf8'));
layout(history,'Сопоставление с опытами Ерёменко',['Iris','Архив, ит.','4c7f408d, ит.','Текущая A, ит.','Архив, длины','Архив, связи','4c7f408d, длины','4c7f408d, связи','Текущая A, длины','Текущая A, связи'],archive.length,[12,12,14,14,21,21,21,21,21,21],'По reference.json, traces.json и результатам серии II. Для № 51, 61 и среднего в архивной таблице обучения с нуля строк нет.');
write(history,archive);
const n=keys.length*levels.length;
layout(summary,'Начальное приближение и структурное обучение',['Версия','Iris','A, с','C, с','Итог C','Ускорение A/C','Экономия','Δt A, мс','Δt B, мс','Δt C, мс','ΔA A','ΔA B','ΔA C','Спайк A','Спайк B','Спайк C'],n,[12,10,12,12,14,13,13,11,11,11,11,11,11,10,10,10],'Первый повтор. Δt и ΔA — максимальные абсолютные ошибки времени и относительные ошибки амплитуды к общему эталону.');
let i=0;
for(const l of levels)for(const k of keys){
 const line=7+i++, ids='ABC'.split('').map(m=>7+rows.findIndex(r=>r.label===l&&r.key===k&&r.mode===m&&r.rep===1));
 const [a,b,c]=ids, finished=rows[c-7].state==='complete';
 const link=(col,id)=>"='Запуски'!"+col+id;
 const formulas=[link('B',a),link('C',a),link('G',a),link('G',c),link('F',c),finished?'=IFERROR(D'+line+'/E'+line+',"n.a.")':null,finished?'=IFERROR(1-E'+line+'/D'+line+',"n.a.")':null,...['O','R','X'].flatMap(col=>ids.map(id=>(id===c&&!finished)||(col==='O'&&rows[id-7].max_ms==null)?null:link(col,id)))];
 srow(summary,line,formulas);
 if(k===keys[0])summary.getRange('B'+line+':Q'+line).format.borders={top:{style:'thin',color:'#75A0AE'}};
}
function srow(s,r,formulas){formulas.forEach((f,j)=>{if(f)s.getCell(r-1,j+1).formulas=[[f]]})}
for(const c of 'DEGIJK')fmt(summary,c,n,'0.000');
for(const c of 'HLMN')fmt(summary,c,n,'0.00%');
summary.getRange('F7:F'+(n+6)).conditionalFormats.add('containsText',{text:'лимит',format:{fill:'#FBE2D4',font:{bold:true,color:'#9E3011'}}});
['I — 8743a357. II — a4aa7f5f. III — исправленная реализация.', 'A — классика. B — только приближение (обучение 0 с). C — приближение и дообучение.','Ускорение рассчитано только при завершении C. Значение 100 в столбце «C, с» означает длительность наблюдения при достижении лимита.'].forEach((t,i)=>val(summary,'B'+(n+8+i),t));
wb.recalculate();
function chart(top,title,cols,names) {
  const ch=summary.charts.add("bar");
  ch.title=title; ch.hasLegend=true;
  ch.setPosition("B"+top,"P"+(top+17));
  ch.barOptions.direction="column"; ch.barOptions.grouping="clustered";
  const first=n-6,end=n+6;
  for(let i=0;i<cols.length;i++){
    const series=ch.series.add(names[i]);
    series.categories=keys;
    const values=summary.getRange(cols[i]+first+":"+cols[i]+end).values.map(a=>a[0]);
    if(values.every(x=>typeof x==='number'))series.values=values;
    series.categoryFormula="'Сравнение'!$C$"+first+":$C$"+end;
    series.formula="'Сравнение'!$"+cols[i]+"$"+first+":$"+cols[i]+"$"+end;
    series.fill=({A:"#225570",B:"#C47131",C:"#168577"})[names[i]];
  }
  ch.legend.position="bottom";
}
chart(n+13,"Модельное время обучения, с • последняя серия, предел 100 с","DE","AC");
chart(n+33,"Максимальная ошибка времени, мс • последняя серия","IJK","ABC");
chart(n+53,"Максимальная ошибка амплитуды относительно эталона • последняя серия","LMN","ABC");
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!',options:{useRegex:true,maxResults:10}});
console.log(errors.ndjson);
console.log((await wb.inspect({kind:'table',range:'Сравнение!B7:H8',include:'values,formulas',tableMaxRows:2,tableMaxCols:7})).ndjson);
for(const s of [summary,tests,details,shapes,history]){
 const preview=await wb.render({sheetName:s.name,range:'A1:'+ (s===summary?'Q':s===history?'K':'N')+'11',scale:1,format:'png'});
 await fs.writeFile(tmp+'/'+s.name+'.png',new Uint8Array(await preview.arrayBuffer()));
}
await (await SpreadsheetFile.exportXlsx(wb)).save(root+'/Результаты.xlsx');
