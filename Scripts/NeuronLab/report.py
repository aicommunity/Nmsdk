"""Build the offline project index and check the actual graph of each GUI run."""
from worker import *
from collections import Counter
from lxml import etree as xml
import re
d=root/'Docs/GUI/NeuronLab'
gui=Path(sys.argv[1])
catalog=json.loads((lab/'catalog.json').read_bytes())
jobs={}
for f in gui.glob('*/*/experiment.json'):
    meta=json.loads(f.read_bytes())
    jobs[meta['name']]=f.parent
def parse(x):
    return xml.fromstring(x.read_bytes(),xml.XMLParser(encoding='windows-1251')).find('Model')
def wires(g):
    return Counter((z[0].text,z[0].get('Name'),y.text,y.get('Name')) for z in g.find('Links') for y in z[1:])
def entries(g,p=''):
    for el in g.findall('Components/*'):
        path=p+el.tag
        yield path,el
        yield from entries(el,path+'.')
def props(g):
    return {path+'.'+x.tag: (x.text or '').strip() for path,e in entries(g) for x in e.findall('Parameters/*')
        if x.tag not in ('Coord','Name','CalculationDurationThreshold','DebugSysEventsMask','Parent','MaxCalculationDuration','Version') and not len(x)}
def same(text,got):
    if text==got:return True
    if got is None:return False
    try:
        x,y=[np.array([float(i.replace(',','.')) for i in v.split()]) for v in [text,got]]
        return x.shape==y.shape and np.allclose(x,y,rtol=1.e-12,atol=1.e-25)
    except ValueError:return False
audited=[]
summary=['# Каталог опытов','', '## Разборы','']
for entry in catalog['articles']:
    summary += [f"### [{entry['title']}]({entry['url']})",'',entry['text'],'',', '.join(entry['models'])+' · '+'–'.join(map(str,entry['window']))+' мс. '+entry['task'],'']
summary+=['## Штатные проекты','', 'Архив означает ранее записанные результаты NeuroModeler. Звёздочка отмечает рабочую реконструкцию. В столбце Simulink указан идентификатор отдельной записи с переменным шагом.','',
'| Проект | Гц | Такты | Каналы | Источник | Simulink |', '|---|---:|---:|---:|---|---|']
checks=json.loads((d/'checks.json').read_bytes())
for e in catalog['projects']:
    name=e['name'];folder=jobs[name];src=samples/e['path']
    before=parse(next((folder/'model').glob('Model*.xml')))
    after=parse(folder/'assembled.xml')
    req=wires(before);actual=wires(after)
    expected=props(before);expected.update(props(parse(next((folder/'model').glob('Parameters*.xml')))))
    observed=props(after)
    trace=json.loads((folder/'trace.json').read_bytes())
    details={k:[v[:120],str(observed.get(k))[:120]] for k,v in expected.items() if not same(v,observed.get(k))}
    cycles=[r for r in checks if r['id']==src.parent.relative_to(samples).as_posix()]
    with (folder/'trace.bin').open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    series=e['companion'].get('series','')
    title=name+(' *' if e['reconstruction'] else '')
    summary.append(f"| [{title}](../../../Bin/Configs/SpikeSamples/NM-Neurons/{src.parent.relative_to(samples).as_posix()}/README.md) | {e['hz']} | {e['ticks']} | {len(e['columns'])} | "+('Архив' if e['kind']=='archive' else 'Новый контроль')+f' | {series} |')
    record=dict(name=name,ini=e['path'],Hz=e['hz'],ticks=e['ticks'],duration=e['interval'][1],nodes=len(trace['components']),
                requested=sum(req.values()),observed=sum(actual.values()),missing=list((req-actual).elements()),added=list((actual-req).elements()),
                parameters=len(expected),parameterDifferences=details,run_sha=sha,exact=len(cycles)==4 and all(r['sha']==sha and r['finite'] for r in cycles),
                references=len(cycles[0]['signals']),points=len(e['paper']),simulink=series,classes=trace['components'],
                signals=trace['columns'][2:],inputs=[k for k in trace['columns'] if k.endswith('.Output') and 'Generator' in trace['components'].get(k.rpartition('.')[0],'')])
    audited.append(record)
    if not record['exact'] or record['missing']:print("REVIEW",name,record['missing'][:1])
(d/'Inventory.json').write_text(json.dumps(audited,ensure_ascii=False,indent=2),encoding='utf8')
with (d/'Comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,'name Hz ticks duration nodes requested observed parameters references points simulink exact run_sha'.split(),extrasaction='ignore')
    writer.writeheader();writer.writerows(audited)
(d/'Catalog.ru.md').write_text('\n'.join(summary)+'\n',encoding='utf8')
print({k:sum(r[k] for r in audited) for k in ('exact','requested','observed','parameters','references','points')})
print(Counter(k.rsplit('.',1)[1] for r in audited for k in r['parameterDifferences']).most_common(14))
