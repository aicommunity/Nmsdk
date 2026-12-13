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
               SingleComparison='Fig6_S1', SlowComparison='',
               N01Branch='SimpleNeuronTest', N01Nonlinear='SimpleNeuronTest',
               N02Inputs='Electric', N02Electric='Electric', N02Long='Pairs',
               N02Six='Pairs', N02Multi='Reset_once', N02Rate='FF20',
               N02Tree='ModGenSyn', N02Size='SizeD3', N03Capacity='N03T300',
               N05Edges='', N05Profile='Y2021T200K2', N05Return='')


def records(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def generate():
    cases = records(out / 'Matched-Cases.csv')
    docs = records(root / 'Project-Descriptions.csv')
    assert {r['project'] for r in docs} == {
        p.relative_to(samples).as_posix() for d in ('Article2022', 'ModelComparison')
        for p in (samples/d).iterdir() if p.is_dir()}
    rows = []
    lines = ['# От публикации к конфигурации NeuroModeler', '',
             'Выберите тему и откройте файл project.ini в каталоге проекта. Команда **Project Description** открывает инструкцию. Частота в таблице определяет шаг моделирования. Потенциал выражен в условных безразмерных единицах.', '',
             'В правой колонке приведены родственные серии из [сопоставления с Simulink](Matched-Cases.csv). Совпадение темы не гарантирует совпадения воздействий, параметров и метода. Для проверки конкретного расчёта сопоставьте поля group, case и Hz с [перечнем компонентов](Project-Atlas.csv) и сверьте протокол. Прочерк означает, что прямую привязку к серии здесь не проводили.', '',
             'В перечне Ns, Nd, Nsyn, Mode, Gain и ModelVariant относятся к эталонному компоненту. Пустое поле означает отсутствие явной записи в Model_00.xml. В столбце native_classes приведён состав штатного нейрона по сохранённой схеме до Build().', '']
    for label, code in [('2022', 'andjournal'), ('N01', 'neuromodeler.ru'),
                        ('N02', 'radiotec'), ('N03', 'icmconfs'), ('2015', 'ceur-ws')]:
        section = [r for r in docs if code in r['source']]
        lines += [f"## [{label}]({section[0]['source']})", '']
        if label == 'N03':
            lines += ['Ссылка ведёт на страницу сборника. См. [разбор авторского текста](../Results/N03-Source/README-RU.md).', '']
        if label == '2015':
            lines += ['Опыты с мотонейроном и клеткой Реншоу иллюстрируют отдельные механизмы рисунков 8–10. [Границы воспроизведения](../CEUR-2015-RU.md).', '']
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
                         if key == 'N02Pace' else related[key])
                paths = {r['source_model'] for r in cases if r['group'] == group}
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
