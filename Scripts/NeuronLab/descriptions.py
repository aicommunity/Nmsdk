"""Add an idempotent measured protocol below each title. Never edit the original XML."""
from worker import *
import zlib
docs=root/'Docs/GUI/NeuronLab'
entries=json.loads((lab/'catalog.json').read_bytes())['projects']
audit={r['name']:r for r in json.loads((docs/'Inventory.json').read_bytes())}
start='<!-- begin-neuron-lab -->'
stop='<!-- end-neuron-lab -->'
for e in entries:
    name=e['name'];folder=(samples/e['path']).parent
    graph=audit[name]
    assert graph['exact'] and not graph['missing']
    path=folder/'README.md'
    raw=path.read_bytes()
    text=raw.decode('utf-8-sig')
    if start in text:text=text[:text.index(start)].rstrip()+'\n'+text.split(stop,1)[1].lstrip('\r\n')
    title,body=text.split('\n',1)
    body=body.replace('\r\n','\n').strip()
    f=lab/'References'/name
    meta=json.loads(f.with_suffix('.json').read_bytes())
    cols=meta['columns']
    data=np.frombuffer(zlib.decompress(f.with_suffix('.dat').read_bytes()[4:]),'<f8').reshape(-1,len(cols))
    observed=graph['inputs']
    inputs=', '.join(observed[:4])+(' …' if len(observed)>4 else '')
    if not inputs:inputs='Проверьте внутренние источники на схеме'
    origin='архивный расчёт NeuroModeler' if e['kind']=='archive' else 'контроль текущей версии NeuroModeler'
    if e['reconstruction']:origin+=' после исправления'
    note=[start,e['variant'],'','## Условия контрольного расчёта','',
        f"Конфигурация **{name}**. Запись после сброса охватывает {e['interval'][1]*1000:g} мс при частоте {e['hz']} Гц ({e['ticks']} тактов). Число компонентов с учётом вложенных — {graph['nodes']}, число связей — {graph['observed']}.",
        '',f"Входы для проверки — {inputs}. Источник чисел ниже — {origin}. Экстремумы даны по записанным отсчётам без интерполяции.",'',
        '| Выход | Минимум | Максимум | Время пика, мс |','|---|---:|---:|---:|']
    candidates=[]
    for suffix in ['Output[0]','LTZone.OutputPotential','ExcChannel.Output','.SumPotential','.Signal','LTZone.Output','.Output']:
        candidates.extend(k for k in cols[2:] if k.endswith(suffix) and k not in candidates and k not in observed)
    for k in (candidates or cols[2:])[:3]:
        v=data[:,cols.index(k)];t=data[int(v.argmax()),1]*1000
        note.append(f'| {k} | {v.min():.9g} | {v.max():.9g} | {t:.7g} |')
    note+=['','Время максимума относится к первому достижению наибольшего значения. У постоянного сигнала это первый отсчёт. Задержку разряда можно определить по фронтам входного и выходного импульсов.']
    if e.get('fixed')==32000:note+=['','При 32 кГц такт исторических часов равен 31 мкс. 32 000 тактов охватывают 992 мс.']
    if name=='CableNeuronMulti_CSNM':note+=['','В снимке после сборки отсутствуют старые поля CompartmentR и SynapticR. Нельзя считать их действующими параметрами текущих каналов.']
    if name=='CableNeuronMulti_Lengths_ver94':note+=['','Внутренний StatePredictor при запуске меняет задержки и длительность паттерна. Сверяйте фронты по фактической записи.']
    if name in ('N02Rate','N03Capacity'):note+=['','У транзитного генератора значение Frequency меняется во время работы. Частоту паттерна задаёт PatternFrequency.']
    note+=['',stop,'']
    title='## '+e['title']
    for original,replacement in [('этом проекте','этой конфигурации'),('данном проекте','данной конфигурации'),('исходном проекте','исходной конфигурации'),('проекте','конфигурации'),('проекта','конфигурации'),('опыт','эксперимент')]:
        body=body.replace(original,replacement)
    result=title.strip()+'\n\n'+'\n'.join(note)+'\n'+body+'\n'
    path.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+result.encode('utf8'))
