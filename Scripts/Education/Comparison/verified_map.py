"""Join the component atlas to actual project help and numerical replay records."""
import csv
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[3]
docs = root / 'Docs/Audit/Neuron-Models-Comparison'
samples = root / 'Bin/Configs/SpikeSamples/NM-Neurons'


def rows(name):
    with (docs / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def build():
    descriptions = rows('Project-Descriptions.csv')
    atlas = rows('Model-History/Project-Atlas.csv')
    saves = rows('Description-Cycles.csv')
    projects = {p.parent.relative_to(samples).as_posix()
                for group in ('Article2022', 'ModelComparison')
                for p in (samples / group).glob('*/project.ini')}
    require(len(projects) == len(descriptions) == 29, 'project count')
    for records in (atlas, descriptions, saves):
        require({r['project'] for r in records} == projects, 'project coverage')
    signals = {}
    clocks = {}
    for table in ('GUI-Replay/Comparison.csv', 'Article-GUI-Replay.csv',
                  'N02-frequency/GUI-Replay.csv'):
        path = 'Results/' + table
        for r in rows(path):
            name = ('Article2022/' if 'cell' in r else 'ModelComparison/') + r['project']
            require(name in projects, name)
            entry = signals.setdefault(name, (path, {}))
            require(entry[0] == path, name)
            if table.startswith('N02-frequency/'):
                digest = r['clock_sha256']
                require(len(bytes.fromhex(digest)) == 32 and
                        clocks.setdefault(name, digest) == digest, name)
            series = entry[1].setdefault(r.get('cell') or r['signal'], {})
            cycle = int(r['cycle'])
            require(cycle not in series, (name, cycle))
            series[cycle] = (r.get('numeric_sha256') or r['sha256'],
                             int(r.get('steps') or r['samples']), int(r.get('columns', 1)))
    result = []
    total = 0
    for d in descriptions:
        name = d['project']
        file = samples / name / 'README.md'
        data = file.read_text(encoding='utf-8')
        sha = hashlib.sha256(data.encode()).hexdigest()
        require(sha == d['sha256_lf'] and d['source'] in data, file)
        checks = [r for r in saves if r['project'] == name]
        require(sorted(r['cycle'] for r in checks) == ['1','2','3'] and
                all(r['markdown_sha256'] == sha for r in checks) and
                len({r['rendered_text_sha256'] for r in checks}) == 1, name)
        path, series = signals[name]
        count = int(name.startswith('Article2022/'))
        for key, runs in series.items():
            require(sorted(runs) == list(range(4)) and
                    len(set(runs.values())) == 1, (name, key))
            digest, ticks, width = runs[0]
            require(len(bytes.fromhex(digest)) == 32 and min(ticks, width) > 0, name)
            count += 1
        require(all(int(r['plots']) == count for r in checks), name)
        total += count
        for row in atlas:
            if row['project'] == name:
                result.append(dict(**row, title=d['title'], help_source=d['source'],
                                   help_file=file.relative_to(root).as_posix(),
                                   replay=path, first_cycle=0, project_series=count))
    require(total == 155 and len(result) == len(atlas), (total, len(result)))
    with (docs / 'Verified-Map.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=result[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)
    print(len(result), 'configurations,', len(projects), 'projects,', total, 'series')


if __name__ == '__main__':
    build()
