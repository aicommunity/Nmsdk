"""Run from Nmsdk root with Python 3 and lxml. Only the two atlas files are written."""
import csv
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import read, samples, groups

root = Path('Docs/Audit/Neuron-Models-Comparison')
out = root / 'Model-History'
# Related protocols only. Never transfer their pass/fail flags to a GUI project.
related = dict(CSNMMethods='Fig8_S1', IaFComparison='Fig5', IaFMidpoint='Fig5',
               SingleComparison='Fig6_S1', SlowComparison='SlowControl',
               N01Branch='SimpleNeuronTest', N01Nonlinear='SimpleNeuronTest',
               N02Inputs='Electric', N02Electric='Electric', N02Long='Pairs',
               N02Six='Pairs', N02Multi='Reset_once', N02Rate='FF20',
               N02Tree='ModGenSyn', N02Size='SizeD3', N03Capacity='N03T300',
               N05Profile='Y2021T200K2')


def records(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def n05():
    direct = root / 'MATLAB/Direct'
    frame = root / 'Results/2015/Frame'
    legacy = root / 'Results/Legacy-Networks'
    model, = {r['file'] for r in records(direct/'Series.csv') if r['series']=='016-B_50-0'}
    result, links = [], {}
    for key, group, series, suffix in [
            ('N05Edges','Y2021T350K0','016-B_T350_open_long-0',''),
            ('N05Return','N05F50K1','016-B_50-0','1')]:
        links[key] = (group, model)
        archive, = [r for r in records(direct/'Archive-Index.csv') if r['series']==series]
        signals = [r for r in records(direct/archive['ledger']) if r['series']==series]
        assert len(signals)==6 and all(r['first_sha256']==r['second_sha256'] for r in signals)
        edges = key=='N05Edges'
        ledger = frame/'NativeEdges/Repeat.csv' if edges else legacy/'Repeat.csv'
        repeats = [r for r in records(ledger) if r['group']==group and r['Hz']=='8000'
                   and r.get('mode','forward')=='forward']
        assert len(repeats)==2 and len({r.get('numeric_sha256') or r['sha256_numeric'] for r in repeats})==1
        for cell, block in [('Motor','Size3 Cell'),('Renshaw','Simple Cell')]:
            for impl in ['PulseLib','NArticleNeuron']:
                if edges:
                    # Only the native synapse is changed in forward. The lower pair is the level control.
                    native = impl=='PulseLib'
                    table = frame/('NativeEdges/Comparison.csv' if native else 'Comparison.csv')
                    r, = [x for x in records(table) if x['group']==group and x['Hz']=='8000'
                          and x['cell']==cell and (x['mode']=='forward' if native else
                          (x['window'],x['method1'],x['method2'],x['matlab_series'])==
                          ('early','MATLAB',impl,series))]
                    values = [r[k] for k in ('count1','count2','delta_first_ms','error_pct',
                                             'paired_0p25ms','max_indexed_ms')]
                else:
                    table = legacy/'Measurements.csv'
                    obs, = [r for r in records(table) if r['group']==group and r['cell']==cell
                            and r['Hz']=='8000' and r['implementation']==impl]
                    # Only take MATLAB events from this table. Its C++ columns are for 32 kHz.
                    source, = {r['matlab_events_ms'] for r in records(direct/'Legacy-Comparison.csv')
                               if r['series']==series and r['group']==group and r['cell']==cell}
                    a,b = [list(map(float,x.split(';'))) for x in (source,obs['events_ms'])]
                    assert int(obs['inputs'])==43 and len(b)==int(obs['count'])
                    freq = lambda v: (len(v)-1)/(v[-1]-v[0])
                    i=j=paired=0
                    while i<len(a) and j<len(b):
                        if abs(a[i]-b[j])<=0.25:
                            paired+=1
                            i+=1
                            j+=1
                        elif a[i]<b[j]:
                            i+=1
                        else:
                            j+=1
                    values = [len(a),len(b),b[0]-a[0],100*(freq(b)/freq(a)-1),paired,
                              max(abs(x-y) for x,y in zip(a,b)) if len(a)==len(b) else '']
                result.append([key,group,series,block+suffix,cell,impl,8000,*values,table.relative_to(root).as_posix()])
    with (out/'N05-Projects.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('project group series block cell implementation Hz matlab_count cpp_count delta_first_ms frequency_error_pct paired_025ms max_indexed_ms cpp_table'.split())
        writer.writerows(result)
    return links


def generate():
    extra = n05()
    cases = records(out / 'Matched-Cases.csv')
    docs = records(root / 'Project-Descriptions.csv')
    assert {r['project'] for r in docs} == {
        p.relative_to(samples).as_posix() for d in ('Article2022', 'ModelComparison')
        for p in (samples/d).iterdir() if p.is_dir()}
    rows = []
    lines = ['# От публикации к конфигурации NeuroModeler', '',
             'Выберите тему и откройте файл project.ini в каталоге проекта. Команда **Project Description** открывает инструкцию. Частота в таблице определяет шаг моделирования. Потенциал выражен в условных безразмерных единицах.', '',
             'В правой колонке приведены родственные серии из [сопоставления с Simulink](Matched-Cases.csv). Совпадение темы не гарантирует совпадения воздействий, параметров и метода. Для проверки конкретного расчёта сопоставьте поля group, case и Hz с [перечнем компонентов](Project-Atlas.csv) и сверьте протокол. SlowControl — отдельная контрольная схема Simulink, построенная для SlowComparison. В поле related_model указан сценарий её создания.', '',
             'В перечне Ns, Nd, Nsyn, Mode, Gain и ModelVariant относятся к эталонному компоненту. Пустое поле означает отсутствие явной записи в Model_00.xml. В столбце native_classes приведён состав штатного нейрона по сохранённой схеме до Build().', '']
    for label, code in [('2022', 'andjournal'), ('N01', 'neuromodeler.ru'),
                        ('N02', 'radiotec'), ('N03', 'icmconfs'), ('2015', 'ceur-ws')]:
        section = [r for r in docs if code in r['source']]
        lines += [f"## [{label}]({section[0]['source']})", '']
        if label == 'N03':
            lines += ['Для SlowComparison см. [сопоставление потенциалов тела и низкопороговой зоны](../Results/SlowComparison/README-RU.md). Ссылка в заголовке ведёт на страницу сборника. См. [разбор авторского текста](../Results/N03-Source/README-RU.md).', '']
        if label == '2015':
            lines += ['Опыты с мотонейроном и клеткой Реншоу иллюстрируют отдельные механизмы рисунков 8–10. [Границы воспроизведения](../CEUR-2015-RU.md). [Серии N05Edges, N05Return и N05Profile при 8 кГц](N05-Projects-RU.md).', '']
        lines += ['Проект | Инструкция | Гц | Штатный и эталонный компоненты | Серия Simulink',
                  '---|---|---:|---|---']
        for doc in section:
            folder = samples / doc['project']
            key = folder.name
            body = (folder/'README.md').read_text(encoding='utf8')
            assert hashlib.sha256(body.encode()).hexdigest() == doc['sha256_lf'], key
            assert doc['source'] in body and doc['title'] in body, key
            hz, = re.findall(rb'<GlobalTimeStep>(\d+)</GlobalTimeStep>', (folder/'project.ini').read_bytes())
            cells = read(folder/'Model_00.xml').find('Model/Components')
            refs = [c for c in cells if c.get('Class','').startswith('NArticleNeuron')]
            pairs, series, used = [], [], set()
            for cell in refs:
                name = cell.tag
                group = (key if key in groups else ('PaceDepth' if name == 'P14' else 'PaceSize')
                         if key == 'N02Pace' else extra[key][0] if key in extra else related[key])
                paths = {r['source_model'] for r in cases if r['group'] == group}
                if key=='SlowComparison':
                    paths={'Scripts/Education/Comparison/slow_control.m'}
                    assert Path(next(iter(paths))).is_file()
                if key in extra:
                    paths = {extra[key][1]}
                if group:
                    path, = paths
                    if group not in series:
                        series.append(group)
                params = [cell.findtext('Parameters/'+field, '') for field in
                          ('Ns','Nd','Nsyn','Mode','Gain','ModelVariant')]
                if key in groups:
                    assert (name, *map(float, params[:5])) in groups[key]
                natives = [''] if key in groups else (
                    ['Sequential','Midpoint'] if key == 'CSNMMethods' else ['N'+name])
                for tag in natives:
                    cls, parts = '', ''
                    if tag:
                        native = cells.find(tag)
                        cls = native.attrib['Class']
                        used.add(tag)
                        counts = Counter(n.get('Class') for n in native.iter() if n.get('Class'))
                        parts = ' '.join(f'{k}*{n}' for k,n in sorted(counts.items()))
                    rows.append([label, doc['source'], doc['project'], int(hz), tag, cls, parts,
                                 name, cell.get('Class'), *params, group, path if group else ''])
                pairs.append(('/'.join(natives)+' и ' if natives[0] else '') + name)
            assert refs and used == {c.tag for c in cells if 'Neuron' in c.get('Class','') and c not in refs}
            link = '../../../../'+folder.as_posix()
            lines.append(f"[{key}]({link}/project.ini) | [{doc['title']}]({link}/README.md) | "
                         f"{int(hz)} | {', '.join(pairs)} | {', '.join(series) or '—'}")
        lines.append('')
    lines += ["Перечень и указатель формируются из корня Nmsdk командой `python Scripts/Education/Comparison/project_atlas.py`. Требуется lxml.", ""]
    assert len({r[2] for r in rows}) == len(docs)
    with (out/'Project-Atlas.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('publication source project Hz native native_class native_classes reference reference_class Ns Nd Nsyn Mode Gain ModelVariant related_group related_model'.split())
        writer.writerows(rows)
    (out/'Project-Atlas-RU.md').write_bytes('\n'.join(lines).encode())
    print(len(docs), len(rows))


if __name__ == '__main__':
    generate()
