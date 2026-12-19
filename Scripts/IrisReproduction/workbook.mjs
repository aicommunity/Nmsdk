// Run from the repository root with @oai/artifact-tool in the Node module path.
import {Workbook,FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import fs from 'node:fs/promises';
const dir='Reports/StructTrainClassic/EremenkoReproduction/';
const temp='build/iris-repro/outputs/iris20261217/';
await fs.mkdir(temp,{recursive:true});
const load=async file=>JSON.parse(await fs.readFile(dir+file,'utf8'));
async function rows(file) {
 const text=(await fs.readFile(dir+file+'.csv','utf8')).trim();
 return text.split(/\r?\n/).slice(1).map(s=>s.split(',').map(v=>v===''?null:Number.isFinite(+v)?+v:v));
}
const wb=Workbook.create();
const summary=wb.worksheets.add('Сводка');
const sheets=[];
const blue='#15364C',teal='#00776D',white='#FFFFFF',red='#AD452C',soft='#E8F4F2';
function font(range,color,bold=false,size=10){range.format.font={name:'Calibri',size,color,bold};}
function banner(ws,end,title,sub){
 ws.showGridLines=false;
 for(const [row,text,fill,c,sz] of [[1,title,blue,white,15],[2,sub,soft,blue,10]]){
   const line=ws.getRange('A'+row+':'+end+row);line.merge();ws.getRange('A'+row).values=[[text]];
   line.format.fill=fill;line.format.rowHeight=row===1?30:25;line.format.verticalAlignment='center';font(line,c,true,sz);
 }
}
function grid(ws,headers,values,widths){
 const col=i=>String.fromCharCode(65+i),end=col(headers.length-1),bottom=4+values.length;
 const block=ws.getRange('A4:'+end+bottom);
 block.values=[headers,...values];font(block,blue);
 block.format.rowHeight=17;block.format.verticalAlignment='center';
 for(let i=0;i<widths.length;i++)ws.getRange(col(i)+'4:'+col(i)+bottom).format.columnWidth=widths[i];
 const header=ws.getRange('A4:'+end+'4');header.format.fill=teal;font(header,white,true);header.format.rowHeight=24;
 ws.freezePanes.freezeRows(4);
}
function page(name,title,note,h,d,w,snap) {
 const s=wb.worksheets.add(name);sheets.push([name,snap]);
 banner(s,String.fromCharCode(64+h.length),title,note);grid(s,h,d,w);return s;
}
let obj=await rows('objects');
const o=page('Iris','Решения по каждому объекту','1 означает разряд. Класс 2 — строки Iris 51–100. Пики рассчитаны без сброса. Задержки приведены в секундах.',
['№','Цель','Архив','Сейчас','Mean4','Модель 2022','Смена','Пик 4','Пик 22','t₁','t₂','t₃','t₄','t₅'],
obj,[7,8,9,10,9,15,9,14,14,13,13,13,13,13],'A1:N18');
o.getRange('H5:N154').setNumberFormat('0.0000000');
o.getRange('A55:B104').format.fill=soft;
for(const r of obj)if(r[6])o.getRange('G'+(r[0]+4)).format.fill='#FEE5D6';
o.getRange('G5:G154').formulas=obj.map((_,i)=>['=IF(C'+(i+5)+'<>D'+(i+5)+',1,0)']);
let records=await rows('stages');
const stages=page('Этапы','Последовательное обучение № 51 → 61','Столбцы E и F содержат расчёты на авторских размерах. В G–K указано число отличающихся решений из 150.',
['Этап','Статья','Архив','Сейчас','Размеры','Сдвиг','G · сейчас','H · размеры','I · такт','J · 4 знака','K · 1333','№ 51','№ 61'],
records.map(r=>r.slice(0,13)),[9,10,10,10,11,10,13,14,10,13,11,9,9],'A1:M19');
stages.getRange('A10:M10').format.fill=soft;
page('Структуры','Сопоставление структур','D — длины дендритов. S — числа возбуждающих синапсов. Пятая ветвь калибровочная.',
 ['Этап','D авторов','S авторов','D сейчас','S сейчас'],records.map(r=>[r[0],...r.slice(13)]),[10,24,24,24,24],'A1:E18');
const a=await rows('sensitivity');
const sens=page('Передача','Чувствительность к числу работающих синапсов','Численный расчёт при неизменной длине первой ветви. Порог 0,0115.',
 ['Работают','Ложные','Пропуски','Ошибки','Пик № 51','Пик № 61'],a,[14,13,14,13,19,19],'A1:F26');
sens.getRange('E5:F26').setNumberFormat('0.0000000');
for(const i of [8,26])sens.getRange('A'+i+':F'+i).format.fill=soft;
const waves=await rows('signal51');
const wave=page('Сигнал','№ 51 в начале записи','Штатный регистратор. Потенциал пороговой зоны в относительных единицах. G — суммарная проводимость первой ветви, нСм.',
 ['Такт','Время, мс','Вход','G · 4','G · 22','Потенциал · 4','Потенциал · 22','Выход · 4','Выход · 22'],
 waves.map(r=>[r[0],r[1],r[2],r[6],r[16],r[4],r[14],r[5],r[15]]),[10,14,10,14,14,18,19,12,13],'A1:I14');
wave.getRange('D5:G1364').setNumberFormat('0.0000000');wave.getRange('A663:I663').format.fill=soft;
const init=await rows('synapses');
page('Синапсы','Передача сигнала на входе первого дендрита','1 означает наличие исправления. В столбцах D–G указана пиковая проводимость отдельных синапсов в нСм.',
 ['Сборка','PulseLib','Rdk','№ 1','№ 4','№ 5','№ 22','Работают'],init.map(r=>[r[0],r[1],r[2],+r[4].toFixed(5),r[7],r[8],r[25],r[3]]),[20,13,10,12,12,12,12,14],'A1:H'+(init.length+4));
const cold=await rows('cold');
page('Обучение','Обучение с нуля · 13 паттернов','D и S получены в текущем расчёте. Для каждой архивной серии указаны совпадения структуры из трёх повторов и число итераций.',
 ['Объект','D сейчас','S сейчас','I · совп.','I · итер.','II · совп.','II · итер.','III · совп.','III · итер.'],cold,[12,21,21,12,12,12,12,12,12],'A1:I17');
const native=await load('runs.json');
page('Запуски','Консольные проверки','merge91core и filefix — диагностические сборки. Полные SHA-256 и векторы ответов приведены в runs.json.',
 ['Сборка','Конфигурация','SHA-256 · начало','Ложные','Пропуски','Ошибки'],native.runs.map(r=>[r.label,r.case,r.sha.slice(0,18),r.stages[0].fp,r.stages[0].fn,r.stages[0].fp+r.stages[0].fn]),[17,26,26,12,12,12],'A1:F'+(native.runs.length+4));
banner(summary,'H','Iris 51 и 61   /   Проверка воспроизводимости','Средний паттерн. В статье указана сумма ошибок. Разбиение по типам восстановлено из авторских долей 98 % и 19 %.');
grid(summary,['Режим','Ложные','Пропуски','Ошибки','Точность','№ 51','№ 61','Источник'],
 [['Статья 2022',19,1,20,null,null,null,'Сводные данные'],['Архив 2026',null,null,null,null,null,null,'1dc2879785'],['Текущая версия',null,null,null,null,null,null,'1ec5785d4d'],['Повтор Mean4',null,null,null,null,null,null,'Отключены 5–22'],['Реконструкция 2022',null,null,null,null,null,null,'Модель задержки']],[25,12,13,12,13,9,9,22]);
for(let i=5;i<=9;i++){
 const c='CDEF'[i-6];
 if(i>5){
  const values='Iris!'+c+'5:'+c+'154';
  summary.getRange('B'+i+':C'+i).formulas=[['=COUNTIFS(Iris!B5:B154,0,'+values+',1)','=COUNTIFS(Iris!B5:B154,1,'+values+',0)']];
  summary.getRange('F'+i+':G'+i).formulas=[['=Iris!'+c+'55','=Iris!'+c+'65']];
 }
 summary.getRange('D'+i+':E'+i).formulas=[['=SUM(B'+i+':C'+i+')','=1-D'+i+'/150']];
}
summary.getRange('E5:E9').setNumberFormat('0.0%');
summary.getRange('A7:H7').format.fill=soft;
for(const [i,t] of [[11,'С 4 до 22 работающих синапсов на первой ветви. Вернулись шесть целевых реакций, добавились 23 ложных.'],[12,'Совпадение суммарных ошибок в реконструкции 2022 года не доказывает совпадение всех решений.']]){
 let r=summary.getRange('A'+i+':H'+i);r.merge();summary.getRange('A'+i).values=[[t]];font(r,i===11?teal:blue,true);r.format.rowHeight=21;
}
const chart=summary.charts.add("line",stages.getRange("A4:D18"));
chart.setPosition('A14','H30');chart.title='Ошибки по этапам дообучения';
for(let i=0;i<chart.series.items.length;i++)chart.series.items[i].line={fill:[teal,blue,red,blue][i],style:'solid',width:2};
wb.recalculate();
for(const [sheetName,range] of [['Сводка','A1:H30'],...sheets]){
 const image=await wb.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(temp+sheetName+'.png',new Uint8Array(await image.arrayBuffer()));
}
const file=temp+'Iris.xlsx';await (await SpreadsheetFile.exportXlsx(wb)).save(file);
const re=await SpreadsheetFile.importXlsx(await FileBlob.load(file));
console.log(JSON.stringify(re.worksheets.getItem('Сводка').getRange('A5:H9').values));
const totals=re.worksheets.getItem('Сводка').getRange('D5:D9').values.flat();
if(totals.join(',')!=='20,9,26,9,20')throw new Error('Bad totals '+totals);
await fs.copyFile(file,dir+'Iris.xlsx');
