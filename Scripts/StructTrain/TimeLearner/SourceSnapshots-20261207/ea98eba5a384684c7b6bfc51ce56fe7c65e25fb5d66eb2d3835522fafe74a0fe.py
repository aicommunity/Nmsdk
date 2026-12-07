from pathlib import Path
import os,json
T=Path(os.environ['TEMP']);D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
m=json.loads((T/'tl-final-migration467-independent-current-20261205.json').read_bytes());c=json.loads((T/'tl-final-component16-independent-current-20261205.json').read_bytes())
assert m['terminal.json']['execution']=='completed' and m['terminal.json']['source_records_verified']==467
assert c['terminal.json']['execution']=='completed' and c['receipt.json']['members']==279 and c['receipt.json']['tests']['tests']==16
p=D/'Final467ScriptRetirementServerAcceptance-20261205.json';v=json.loads(p.read_bytes());v['independent_restoration_of_new467_and_component_archives']=True
v['independent_migration467']=dict(terminal=m['terminal.json'],receipt=m['receipt.json'],control_commit='6fd2844961c06c17506fff575d89501706406ade')
v['independent_component16']=dict(terminal=c['terminal.json'],receipt=c['receipt.json'],control_commit='670a2f5eaa29aa4d2fb037993337033203f47089')
p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'Final467ScriptRetirementServerAcceptance-20261205.ru.md';text=p.read_text('utf8');old='''Независимое восстановление двух новых архивов и общая проверка текущего CLI
и документации ещё не завершены. Manifest complete=false сохранён; весь
этап9 и полный план этим документом не объявляются выполненными.
''';new='''Оба новых архива независимо восстановлены. На .12 проверены все62 файла,
воссозданы13 reused packets и точные Root/Bin/Pulse fixture repositories;
production CLI снова проверил467 записей и отрицательный restored-path case.
На .4 восстановлены все279 файлов Elder, заново проверены XML-счётчики16
cases, все242 dependency source и Git-control bundle. Ни исходные пути
исполнителей, ни новый запуск compiler/tests/нейронной модели для этой
проверки Elder не потребовались.

Общая проверка актуального CLI и документации ещё не завершена.
Manifest complete=false сохранён; весь этап9 и полный план этим документом
не объявляются выполненными.
''';assert text.count(old)==1;p.write_text(text.replace(old,new),'utf8')
print('both external primary restorations accepted; independent production CLI467 passes; stage9 remains partial')
