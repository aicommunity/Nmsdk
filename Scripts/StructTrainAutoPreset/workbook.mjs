import fs from 'node:fs/promises'
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool'
const wb=Workbook.create(),dir='Reports/StructTrainAutoPreset/',r=JSON.parse(await fs.readFile('Bin/Configs/StructTrainAutoPreset/reference.json','utf8')),runs=JSON.parse(await fs.readFile(dir+'measurements.json','utf8'))
function tab(name,title,source,heads,rows,widths){
 const s=wb.worksheets.add(name),n=heads.length
 s.showGridLines=false
 s.getRange('A1').format.columnWidth=2.83203125
 s.getRangeByIndexes(1,1,6+rows.length,n).format.font={name:'Helvetica Neue',size:10}
 s.getRange('B2').values=[[title],[name]]
 s.getRange('B2').format.font={name:'Helvetica Neue',size:14,bold:true,color:'#233B50'}
 s.getRangeByIndexes(1,1,1,n).format.borders={bottom:{style:'thin',color:'#336B87'}}
 s.getRange('B5').values=[[source]]
 s.getRange('B5').format.font.italic=true
 const h=s.getRangeByIndexes(6,1,1,n)
 h.values=[heads];h.format.fill='#F2F2F2';h.format.font.bold=true;h.format.horizontalAlignment='center'
 widths.forEach((v,i)=>s.getCell(0,i+1).format.columnWidth=v)
 if(rows.length)s.getRangeByIndexes(7,1,rows.length,n).values=rows
 s.getRangeByIndexes(6,1,rows.length+1,n).format.rowHeight=14
 if(rows.length)s.getRangeByIndexes(7,2,rows.length,n-1).format.horizontalAlignment='center'
 s.freezePanes.freezeRows(7)
 return s
}
const vec=v=>v?.join('  ')??null
const log=tab('Консоль','Новые измерения NeuroModelerConsole','Источник — сохранённые модели и журналы консоли. Время процесса включает загрузку и сохранение.',
['Запуск','Статус','Длины','Синапсы','Лимит модели, с','Процесс, с','Порог','Архив','V1C','Из','В'],runs.map(x=>[x.name,x.state,vec(x.dendrites),vec(x.synapses),x.seconds,x.wall,x.threshold?Number(x.threshold):null,...[x.archive,x.V1C].map(z=>z==null?null:z?'равно':'различие'),x.from??null,x.to??null]),[29,21,24,24,21,17,17,15,15,10,10])
log.getRange('F8:H'+(8+runs.length)).setNumberFormat('0.00000')
const data=[28,20,13,12,12,8,10,18,26,37,43,49,50,43]
const seq=runs.find(x=>x.name==='epoch-51-61-r1')
const t=tab('Iris','Обучение на примерах 51 и 61','Ерёменко, Корсаков, Бахшиев, таблица после рис. 3. Пустая ячейка означает отсутствие полного замера.',
['Этап','Статья','Консоль','Разность','FP','FN','Точность','Баланс. точность'],data.map((v,i)=>{const a=seq?.answers?.[i];return [String(i+1),v,a?.errors??null,null,a?.n===150?a.fp:null,a?.n===150?a.fn:null,null,null]}),[20,13,14,14,12,12,16,24])
t.getRange('B23:C25').values=[['Класс 2',50],['Прочие',100],['Всего',null]]
t.getRange('C25').formulas=[['=SUM(C23:C24)']]
for(let i=8;i<=21;i++){
 t.getRange('E'+i).formulas=[['=IF(COUNT(D'+i+')=1,D'+i+'-C'+i+',"")']]
 t.getRange('H'+i+':I'+i).formulas=[['=IF(COUNT(D'+i+')=1,IFERROR(1-D'+i+'/$C$25,"n.a."),"")','=IF(COUNT(F'+i+':G'+i+')=2,IFERROR(1-AVERAGE(F'+i+'/$C$24,G'+i+'/$C$23),"n.a."),"")']]
}
t.getRange('H8:I21').setNumberFormat('0.00%')
t.getRange('B2:J2').format.borders={bottom:{style:'thin',color:'#336B87'}}
t.getRange('J7:J21').values=[['Стенд 1+4'],...[29,20,13,13,12,11,15,27,33,39,46,47,45,null].map(n=>[n])]
t.getRange('J7:J21').format.font={size:10,name:'Helvetica Neue'};t.getRange('B44').format.font={size:10,name:'Helvetica Neue'};t.getRange('J7:J21').format.rowHeight=14;t.getRange('J7').format.columnWidth=17
t.getRange('J7').format.fill='#F2F2F2';t.getRange('J7').format.font.bold=true
const chart=t.charts.add('line',t.getRange('B7:D21'))
chart.title='Ошибки на 150 объектах Iris';chart.setPosition('B27','I42')
tab('Архив','Обучение с нуля и переходы','Архив Ерёменко. Номера переходов относятся к упорядоченному списку десяти образцов.',
['Серия','Повтор','Объект / переход','Тип','Длины','Синапсы','Итерации'],[...r.archive.cold,...r.archive.warm].map(x=>[x.case,x.repeat,x.id??x.from_index+' → '+x.to_index,x.kind??'переход',vec(x.dendrites),vec(x.synapses),x.iterations]),[20,13,24,16,24,24,16])
const max=v=>v?.length?Math.max(...v.map(Math.abs)):null
const v=tab('V1C','Предыдущий стенд V1C','TrainingReproducibility, 23.11.2026. Приведены максимумы абсолютных отклонений по дендритам.',
['Опыт','Статус','Длины','Синапсы','Итерации','Время, с','Δt, с','ΔA'],r.V1C.map(x=>[x.case,x.status,vec(x.dendrites),vec(x.synapses),x.iterations,x.elapsed_wall_seconds,max(x.dissynchronization),max(x.amp_difference)]),[23,20,24,24,14,16,16,17])
v.getRange('G8:I910').setNumberFormat('0.000000')
const tr=JSON.parse(await fs.readFile(dir+'traces.json','utf8'))
const traces=tab('Сигналы','Пики на последней итерации обучения','Штатный журнал NNeuronLearner. Вход 5 служит для калибровки. ΔA измеряется в единицах модели.',
['Объект','Вход','Итерации','Δt, с','ΔA','Пик сомы','Граф совпал'],tr.flatMap(x=>x.Dissynchronization.map((dt,i)=>[x.key,i+1,x.iterations,dt,x.AmpDifference[i],x.MaxIterSomaAmp[i],x.same?'да':'нет'])),[17,13,16,19,21,21,19])
traces.getRange('E8:G72').setNumberFormat('0.000000000')
const q=runs.filter(x=>x.name.startsWith('epoch-')||x.name.startsWith('iris-')).flatMap(x=>x.answers.filter(a=>a.n===150).map(a=>[x.name,Number(a.file.match(/\d+/)[0]),a.errors,a.fp,a.fn,vec(a.structure.slice(0,5)),vec(a.structure.slice(5)),a.answers[50],a.answers[60]]))
tab('Ответы','Проверка второго класса Iris','В каждой строке учтено 150 ответов. Два последних столбца показывают ответы на исходные примеры.',
['Опыт','Этап','Ошибки','FP','FN','Длины','Синапсы','№ 51','№ 61'],q,[24,12,13,11,11,25,25,12,12])
t.getRange('B44').values=[['Стенд 1+4 — DiscrepancyDiagnosis, 24.11.2026. Стадии 2–26 с шагом 2, без исходной проверки № 51.']]
t.getRange('B23:D26').format.font={size:10,name:'Helvetica Neue'};t.getRange('B23:D26').format.rowHeight=14;t.getRange('B26:D26').values=[['Средний вход',20,runs.find(x=>x.name==='iris-mean-r1')?.answers[0]?.errors??null]]
const timing=runs.filter(x=>x.name.includes('speed'))
if(timing.length===6){
 const ts=tab('Время','Повторный запуск № 22','Последовательный запуск с прогревом. Включено чтение и сохранение модели.',
 ['Опыт','Процесс, с','Модель, с','Статус'],timing.map((x,i)=>[i===0?'Прогрев':String(i),x.wall,x.seconds,x.state]),[23,23,22,25])
 ts.getRange('B15').values=[['Медиана']]
 ts.getRange('C15').formulas=[['=MEDIAN(C9:C13)']]
 ts.getRange('B15:C15').format.font={size:10,name:'Helvetica Neue'};ts.getRange('B15:C15').format.rowHeight=14;ts.getRange('C8:D15').setNumberFormat('0.000')
}
wb.recalculate()
console.log((await wb.inspect({kind:'table',range:'Iris!B23:C25',maxChars:220})).ndjson)
for(const name of ['Iris','Консоль','Архив','V1C','Сигналы','Ответы',...(timing.length===6?['Время']:[])])await fs.writeFile(dir+'_work/'+name+'.png',new Uint8Array(await (await wb.render({sheetName:name,range:name==='Iris'?'A1:J44':'A1:I12',scale:0.75,format:'png'})).arrayBuffer()))
await (await SpreadsheetFile.exportXlsx(wb)).save(dir+'Результаты-экспериментов-Ерёменко.xlsx')

