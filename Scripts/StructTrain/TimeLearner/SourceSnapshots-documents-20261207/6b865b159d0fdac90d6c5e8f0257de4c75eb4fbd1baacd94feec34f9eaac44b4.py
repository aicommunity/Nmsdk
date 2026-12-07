from pathlib import Path
import json, shutil, hashlib

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'sources'
old=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-25-revision5-clarified-source-ef13')
diagram_cache=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-28-revision6-method-diagrams-fr861/diagrams')
records=[]
def copy_asset(path,name,kind,origin=None,expected=None):
    data=path.read_bytes(); sha=hashlib.sha256(data).hexdigest()
    if expected and sha!=expected: raise ValueError('Source hash mismatch '+str(path))
    target=ROOT/'figures'/name
    target.write_bytes(data)
    records.append(dict(file=str(target.relative_to(ROOT)),source=str(path),sha256=sha,bytes=len(data),kind=kind,origin=origin))

catalog=json.loads((old/'illustrations.json').read_text(encoding='utf-8'))
selected_concepts={'assigned-peak','separate-early-peak','merged-peaks','missing-peak','incomplete-window','n0-measured-search','n1-measured-search'}
for rec in catalog['concepts']:
    if rec['id'] in selected_concepts:
        copy_asset(old/rec['png']['path'],rec['id']+'.png','measured',rec['source_ref'],rec['png']['sha256'])
for rec in catalog['trials']:
    if rec['case_id'] in {'classic-n1-native-n2','branch-n1-native-n2','classic-phasea-saved6of8'}:
        copy_asset(old/rec['png']['path'],rec['case_id']+'-'+rec['response']+'.png','measured',rec['source_ref'],rec['png']['sha256'])

for ident in ['pattern-four-pulses','classic-single-stream','branch-single-stream','resistance-logarithmic-division','implementation-classes','probe-lifecycle']:
    copy_asset(diagram_cache/(ident+'.png'),ident+'.png','conceptual',str(SRC/'revision6'/(ident+'.dot')))

for label,cache in [('classic','C:/Users/Bakhshiev/AppData/Local/Temp/timelearner-cadence-selected-visual-fr1524'),('branch','C:/Users/Bakhshiev/AppData/Local/Temp/timelearner-Branch-cadence-selected-visual-fr1624')]:
    base=Path(cache); selection=json.loads((base/'selection.json').read_text(encoding='utf-8'))
    wanted=({'classic-short-r0-preserve-4','classic-short-r0-reset-4','classic-short-r1-preserve-7','classic-short-r1-reset-7','classic-short-r0-reset-0'} if label=='classic' else {'branch-short-r0-preserve-4','branch-short-r0-reset-4','branch-short-r0-preserve-0'})
    for ident in sorted(wanted):
        for suffix in ['', '-positive-full']:
            name=ident+suffix+'.png'
            if label=='classic': expected=selection['records']['figures/'+name]['sha256']
            else: expected=next(f['sha256'] for r in selection['selected'] if r['id']==ident for f in r['files'] if f['name']==name)
            copy_asset(base/name,name,'measured',selection.get('cache',selection.get('source_cache')),expected)
    (SRC/(label+'-selected-source.json')).write_text(json.dumps(selection,ensure_ascii=False,indent=2),encoding='utf-8')

base='''digraph X {
graph [rankdir=TB,bgcolor=white,pad=.10,nodesep=.25,ranksep=.28];
node [shape=box,fontname="Times New Roman",fontsize=18,margin=".08,.05"];
edge [fontname="Times New Roman",fontsize=16,arrowsize=.7];
'''
diagrams={
'training-overview':base+'''
start [label="Исходная модель\\nПаттерн и ограничения"];
capture [label="Измерить собственные уровни\\nи опорный отклик"];
search [label="Локальная настройка\\nпо измеренным пробам"];
verify [label="Измерить все пути\\nна одной конечной структуре"];
ready [shape=diamond,label="Измерения достоверны\\nи допуски выполнены?"];
yes [shape=oval,label="Обучающие условия\\nвыполнены"];
more [shape=diamond,label="Новый проход\\nразрешён?"];
stop [shape=oval,label="Модель и причина\\nостановки"];
start->capture->search->verify->ready;
ready->yes [label="да"];ready->more [label="нет"];
more->search [label="да"];more->stop [label="нет"];
capture->stop [label="отказ измерения"];
search->stop [label="отказ или предел"];
}
''',
'local-search':base+'''
start [label="Выбрать L и параметр\\nнастройки амплитуды"];
limit [shape=diamond,label="Новая проба\\nразрешена?"];
measure [label="Создать модель\\nИзмерить пару откликов"];
valid [shape=diamond,label="Окно завершено и\\nвершина определена?"];
fail [shape=oval,label="Повтор по правилу\\nили отказ измерения"];
errors [label="Ошибки времени\\nи амплитуды"];
local [shape=diamond,label="Оба локальных\\nдопуска выполнены?"];
yes [shape=oval,label="Локальная готовность пути"];
next [label="Сохранить точку\\nПредложить вариант"];
stop [shape=oval,label="Достигнут предел\\nдействий"];
start->limit;limit->measure [label="да"];limit->stop [label="нет"];
measure->valid;valid->errors [label="да"];valid->fail [label="нет"];
errors->local;local->yes [label="да"];local->next [label="нет"];next->limit;
}
''',
'resistance-refinement':base+'''
start [label="Точки одной геометрии\\nпри одинаковых условиях"];
good [shape=diamond,label="Не менее трёх разных R\\nСогласованные точки\\nВременной допуск\\nСмена знака ошибки?"];
inter [label="Предложить R\\nпо интерполяции\\n1/4 ≤ α ≤ 3/4"];
scan [label="Следующий R\\nограниченного просмотра"];
check [label="Новая проба\\nОба допуска"];
result [shape=diamond,label="Оба допуска\\nвыполнены?"];
yes [shape=oval,label="Локальная готовность"];
no [shape=oval,label="Сохранить точку\\nПродолжить по ограничениям"];
start->good;good->inter [label="все условия"];good->scan [label="нет"];
inter->check;scan->check;check->result;result->yes [label="да"];result->no [label="нет"];
}
'''}
spec={'kind':'timelearner_scientific_diagram_sources','schema_version':1,'diagrams':[]}
for ident,dot in diagrams.items():
    (SRC/(ident+'.dot')).write_text(dot,encoding='utf-8')
    spec['diagrams'].append(dict(id=ident,source=ident+'.dot',caption=ident))
(SRC/'new-diagrams.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
(SRC/'figure-provenance.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'copied_assets':len(records),'output':str(ROOT)},ensure_ascii=False))
