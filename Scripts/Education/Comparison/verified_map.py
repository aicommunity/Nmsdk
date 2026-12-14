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


def check_midpoint(data):
    import numpy as np
    folder = 'Results/Midpoint/Sampling/Pair/'
    pair = docs / folder
    for signal in ('Stimulus', 'IaF'):
        copies = [r for r in rows(folder+'Repeat.csv') if r['signal'] == signal]
        sha = hashlib.sha256((pair/(signal+'.csv.gz')).read_bytes()).hexdigest()
        require(sorted(r['trial'] for r in copies) == ['1','2'] and
                all(r['canonical_gzip_sha256'] == sha for r in copies), signal)
    stim = np.loadtxt(pair/'Stimulus.csv.gz', delimiter=',')
    vm = np.loadtxt(pair/'IaF.csv.gz', delimiter=',')
    starts = stim[1:,0][np.diff(stim[:,1]) > .5]
    events = vm[1:,0][np.diff(vm[:,1]) < -.02]
    require(starts.shape == events.shape == (2,), 'MATLAB pulse count')
    matlab = (events-starts)*1000
    with np.load(docs/'Results/Wiring-IaFMidpoint.npz') as z:
        for key, series in data.items():
            a = z[key]
            require(a.shape == (3200,series[0][2]) and
                    hashlib.sha256(a.tobytes()).hexdigest() == series[0][0], key)
        x = np.column_stack([z[k] for k in ('PGenerator.Output','NIaF.LTZone.OutputPotential',
                                            'NIaF.LTZone.Output','IaF.Output')])
    require(np.array_equal(x, np.loadtxt(pair/'8000.csv.gz', delimiter=',')), 'paired waveform')
    onset = np.flatnonzero(np.diff(x[:,0], prepend=0) > .5)
    native = np.flatnonzero(x[:,2])
    ref = np.flatnonzero(x[:,4])
    require(onset.size == native.size == ref.size == 2 and
            np.array_equal(onset/8000, starts), 'IaF pulse count or input clock')
    for impl, delays in [('PulseLib',(native+1-onset)/8),
                         ('NArticleNeuron',(ref-onset)/8+x[ref,5]*1000)]:
        measured = [r for r in rows(folder+'Comparison.csv')
                    if r['model']==impl and r['Hz']=='8000']
        require([r['pulse'] for r in measured]==['1','2'], impl)
        for i,r in enumerate(measured):
            require(abs(float(r['matlab_ms'])-matlab[i])<1e-10 and
                    abs(float(r['cpp_ms'])-delays[i])<1e-10 and
                    abs(matlab[i]-delays[i])<=.25, (impl,i))


def current_replay(signals):
    table = 'Results/Wiring-Replay.csv'
    archive = rows(table)
    controls = rows('Results/Wiring-Control.csv')
    disabled = {(r['signal'],int(r['cycle'])):r for r in controls}
    require(len(disabled)==len(controls)==24, 'IaF controls')
    lookup = {(r['project'],r['key'],int(r['cycle'])):r for r in archive}
    require(len(lookup)==len(archive)==584 and len({r['console_sha256'] for r in archive})==1,
            'console replay')
    for name,(path,series) in list(signals.items()):
        d = samples/name
        files = ['Model_00.xml','Parameters_00.xml','Interface.xml','README.md','project.ini']
        signature = hashlib.sha256(b''.join(hashlib.sha256((d/f).read_bytes()).digest()
                                            for f in files)).hexdigest()
        for key,cycles in series.items():
            for i,(old,n,width) in cycles.items():
                k = key+'.Output' if name.startswith('Article2022/') else key
                r = lookup.pop((d.name,k,i))
                current = r['current_sha256']
                require(old==r['prior_sha256'] and current==r['reference_sha256'] and
                        int(r['samples'])==n and int(r['values'])==n*(4 if k!=key else width)
                        and (i or signature==r['source_sha256']), (name,k,i))
                if d.name=='IaFMidpoint':
                    ctrl = disabled.pop((key,i))
                    require(ctrl['disabled_sha256']==old and ctrl['enabled_sha256']==current and
                            (current!=old)==key.startswith('NIaF.LTZone.'), (name,k,i))
                else:
                    require(old==current, (name,k,i))
                cycles[i]=(current,n,width)
        if d.name=='IaFMidpoint':
            check_midpoint(series)
        signals[name]=(table,series)
    require(not lookup and not disabled, 'unmatched traces')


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
    current_replay(signals)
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
