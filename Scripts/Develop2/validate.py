"""Replay release data in a new private directory. Run from the SDK root."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from collections import defaultdict

import numpy as np

sdk = Path(__file__).resolve().parents[2]
assert Path.cwd() == sdk and __debug__, "run without -O from the SDK root"
sys.path.insert(0, str(sdk / 'Scripts/Education/Comparison'))
from table2022_results import (root, batches, cases, record, digest, matlab,
                               sim_case, cpp_case, measure, compare, rows)
from table2022_widths import previous
from table2022_common import selected
from check_descriptions import projects, verify, check_offscreen
from run import execute

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def write(file, columns, records):
    with file.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(columns.split())
        writer.writerows(records)

def matrix(args):
    """Use exactly the original constructors, time origins and event rules."""
    data = matlab()
    binary = sha(args.console)
    results = []
    summary = []
    for hz in (2000, 4000, 8000, 16000, 32000, 64000):
        for batch in batches:
            g = batch['group']
            saved = previous(g, hz)
            old = digest(saved)
            for rep in [1, 2]:
                d = args.work / 'matrix' / f'{g}-{hz}' / str(rep)
                asset = d / 'signals.npz'
                stamp = d / 'run.json'
                if stamp.exists():
                    with np.load(asset) as f:
                        a = dict(f)
                    assert json.loads(stamp.read_bytes()) == [binary, old, digest(a)]
                else:
                    a = record(d, batch, hz, args.console)
                    np.savez_compressed(asset, **a)
                    stamp.write_text(json.dumps([binary, old, digest(a)]))
                assert set(a) == set(saved)
                for k, v in a.items():
                    np.testing.assert_array_equal(v, saved[k], err_msg=str((d, k)))
                assert digest(a) == old, (g, hz, rep)
                summary.append([g, hz, rep, binary, old, digest(a), len(a), len(a['clock'])])
                print(g, hz, rep, 'OK', flush=True)
            current = digest(a)
            for profile, c in cases(batch):
                ref = sim_case(data, g, c, profile)
                values = measure(g, ref)
                for name, signal in cpp_case(a, hz, c, profile):
                    metrics = measure(g, signal)
                    pair = compare(values, metrics, ref, signal, hz)
                    matched = name in selected(c)
                    results.append([profile, g, c['id'], hz, name, matched, c['Gain'],
                                    *metrics[:6], *pair, old, current])
                    if matched and hz == 64000:
                        assert all(pair[-2:]), results[-1]
            write(args.work / 'Matrix-Runs.csv',
                  'group Hz repeat console_sha256 release_sha256 current_sha256 signals ticks', summary)
            write(args.work / 'CSNM-2022-Comparison.csv',
                  'profile group case Hz model aligned gain pre count first_ms frequency_Hz peak_au peak_ms '
                  'pre_match delta_count delta_first_ms frequency_pct delta_peak_au delta_peak_ms maximum_au '
                  'rms_au first_gap_ms response_pass waveform_pass release_sha256 current_sha256', results)
    assert len(summary) == 108 and len(results) == 6 * (74 * 5 - 2 * 2)

def source_group(g, hz):
    if g == 'Pairs':
        return 'linked-edges1/128000/1'
    if g == 'Y2021T200K2':
        return 'profile-long/32000/1'
    if g.startswith('ModGen'):
        return f'dend-fine1/{g}/1'
    cases = {'Electric': 'linked-grid1', 'Multistate': 'coupling1',
             'LargeNeuron': 'n01-corrected', 'SimpleNeuronTest': 'n01-corrected',
             'NeuronSizeActivity': 'n01-corrected', 'PresynapticInhibition': 'n01-corrected',
             'FF50': 'ffcommon1'}
    for prefix, directory in [('N03', 'inertia1'), ('Pace', 'pacebodyall'),
                              ('SizeD', 'sizebody1'), ('Reset_', 'ms-cpp2'),
                              ('FF', 'n02-body-cpp')]:
        if g.startswith(prefix):
            cases.setdefault(g, directory)
    return f'{cases[g]}/{g}/{hz}-1'

def copies(source, dest):
    dest.mkdir(parents=True)
    for p in source.iterdir():
        if p.is_file() and p.suffix.lower() in ['.xml', '.ini', '.md']:
            shutil.copyfile(p, dest / p.name)
    return dest

def bind_inputs(src, dest, create):
    """Relocate archived NFileGenerator inputs only. Keep the saved model intact."""
    import re
    from xml.sax.saxutils import escape
    files = sorted(p.name for p in src.glob('*.ini') if p.name != 'project.ini')
    if not files:
        return files
    allowed = {'ReturnLevel.ini', 'ReturnTimes.ini', 'LongLevel.ini',
               'LongTimes.ini', 'SixLevel.ini', 'SixTimes.ini'}
    assert set(files) <= allowed
    for name in files:
        assert sha(src/name) == sha(dest/name)
    for xml in ('Model_00.xml', 'Parameters_00.xml'):
        raw = (src/xml).read_bytes()
        for name in files:
            pattern = rb'(<FileName\b[^>]*>)[^<]*[/\\]' + re.escape(name.encode()) + rb'(</FileName>)'
            path = escape((dest/name).as_posix()).encode('cp1251')
            raw, count = re.subn(pattern, lambda m: m[1]+path+m[2], raw)
            assert count == 1, (src, xml, name)
        if create:
            (dest/xml).write_bytes(raw)
        assert raw == (dest/xml).read_bytes()
    return files

def check_inputs(before, after, files):
    if not files:
        return
    with before.open('rb') as prior, after.open('rb') as current:
        header = prior.readline()
        assert header == current.readline()
        names = {Path(f).stem+'.Output' for f in files}
        n = len(names)
        assert set(header.decode().strip().split('\t')[-n:]) == names
        for i, (x, y) in enumerate(zip(prior, current, strict=True)):
            assert x.rsplit(b'\t',n)[-n:] == y.rsplit(b'\t',n)[-n:], (before, i)

def series(exe, src, dest):
    """Replay the recorded XML using private copies of the input waveforms."""
    old = src / 'trace.tsv'
    with old.open('rb') as f:
        n = sum(block.count(b'\n') for block in iter(lambda: f.read(1024**2), b'')) - 1
    assert n > 0
    trace = dest / 'trace.tsv'
    log = dest / 'console.log'
    create = not (dest / 'manifest.json').exists()
    if create:
        copies(src, dest)
    files = bind_inputs(src, dest, create)
    if create:
        execute(exe, dest, [], log, dict(os.environ, NMSDK_EDUCATION_STEPS=str(n),
                                        NMSDK_EDUCATION_TRACE=str(trace)))
        (dest / 'manifest.json').write_text(json.dumps([sha(exe), sha(trace)]))
    assert json.loads((dest / 'manifest.json').read_bytes()) == [sha(exe), sha(trace)]
    check_inputs(old, trace, files)
    return trace, n

def verify_trial(src, group, hz, archived):
    # Check the protocol against its own ledger, since several similar copies
    # of each model exist in the working archive.
    result = root / 'Results'
    if group in ('Pairs', 'Y2021T200K2'):
        ledger = ('LinkedCurves/Grid/NativeRuns.csv' if group == 'Pairs'
                  else '2015/Frame/NativeEdges/Profile/Full/Runs.csv')
        row, = [r for r in rows(result/ledger)
                if r['Hz'] == str(hz) and r.get('trial',r.get('repeat')) == '1']
        assert row['model_sha256'] == sha(src/'Model_00.xml')
        assert row['parameters_sha256'] == sha(src/'Parameters_00.xml')
        assert row['trace_sha256'] == archived, group
        return
    stamp = json.loads((src/'done.json').read_bytes())
    if group.startswith('ModGen'):
        assert stamp[0] == group and stamp[1] == hz and stamp[2] == 1
        assert stamp[4].encode() in (result/'N02-dendrites/Fine/Runs.csv').read_bytes()
        return
    directory = {'n01-corrected':'N01-Nonlinear','linked-grid1':'LinkedCurves/Grid/Electric',
                 'coupling1':'Coupling','ffcommon1':'N02-frequency/Grid64/Body/Common',
                 'n02-body-cpp':'N02-frequency/Grid64/Body','sizebody1':'Inertia/Body',
                 'pacebodyall':'BodySeries/Grid64','inertia1':'Inertia','ms-cpp2':'Multistate'}
    ledger = result / directory[src.parent.parent.name] / 'Repeat.csv'
    matches = {r['cell']:r['numeric_sha256'] for r in rows(ledger)
               if r['group']==group and int(r['Hz'])==hz and r['trial']=='1'}
    assert matches and all(stamp[k]==v for k,v in matches.items()), (src,ledger)

def history(args):
    records = rows(root / 'Model-History/Selection.csv')
    groups = defaultdict(list)
    for row in records:
        groups[row['group']].append(row)
    checks = []
    for g, items in groups.items():
        hz, = {int(r['Hz']) for r in items}
        if g.startswith('Fig'):
            runs = [r for r in rows(args.work / 'Matrix-Runs.csv')
                    if r['group'] == g and int(r['Hz']) == hz]
            assert len(runs) == 2 and all(r['console_sha256'] == sha(args.console) for r in runs)
            old = archived = runs[0]['release_sha256']
            new = runs[1]['current_sha256']
            n = runs[0]['ticks']
        else:
            src = args.archive / source_group(g, hz)
            archived = sha(src / 'trace.tsv')
            verify_trial(src, g, hz, archived)
            test, n = series(args.console, src, args.work / 'history' / g)
            new = sha(test)
            old = archived
            if old != new or args.baseline is not None:
                assert args.baseline and args.baseline != args.console, g
                ref, _ = series(args.baseline, src, args.work / 'baseline' / g)
                old = sha(ref)
                if old != new:
                    with test.open('rb') as x, ref.open('rb') as y:
                        for i, (left, right) in enumerate(zip(x,y)):
                            if left != right:
                                raise AssertionError((g, i, left[:120], right[:120]))
        assert new == old, g
        print(g, n, 'exact release match', 'archive', archived == old, flush=True)
        for r in items:
            checks.append([r[k] for k in ('publication', 'group', 'case', 'native', 'reference', 'Hz',
                                          'series', 'protocol', 'count', 'max_event_ms', 'max_curve_au',
                                          'curve_pass')] + [n, archived, old, new, old == new, archived == new])
        write(args.work / 'Historical-Comparison.csv',
              'publication group case native reference Hz series protocol prior_count prior_max_event_ms '
              'prior_max_curve_au prior_curve_pass ticks archive_sha256 release_sha256 current_sha256 '
              'same_as_release same_as_archive', checks)
    assert len(checks) == 120
    assert sum(r[11] == 'True' for r in checks) == 109
    assert sum(int(r[8] or 0) > 0 for r in checks) == 82

def signature(folder):
    from native import read
    m = read(folder / 'Model_00.xml').find('Model')
    edges = sorted((e.findtext('Item'), e.find('Item').get('Name'), v.text, v.get('Name'))
                   for e in m.find('Links') for v in e.findall('Connector'))
    nodes = sorted((n.tag, n.get('Class')) for n in m.find('Components') if n.get('Class'))
    coords = sorted((n.getparent().tag, tuple(map(float, n.text.split()))) for n in m.iter('Coord'))
    curves = sorted(v.text for v in read(folder / 'Interface.xml').iter('SerieName'))
    assert nodes and edges and curves
    return nodes, edges, curves, coords

def samples(args):
    import wiring_replay as wr
    check_offscreen(args.gui)
    check_offscreen(args.regular)
    base = args.work / 'samples'
    binary = sha(args.console)
    template = base / 'template'
    if not template.exists():
        batch = next(b for b in json.loads(wr.freq.description.read_text())['batches'] if b['group']=='FF20')
        wr.freq.prepare(template, batch, 8000)
    atlas = rows(root / 'Verified-Map.csv')
    controls = rows(root / 'Results/Wiring-Replay.csv')
    assert len(controls) == 584 and len(atlas) == 68
    records, checks = [], []
    for project in projects():
        name = project.name
        mappings = [r for r in atlas if Path(r['project']).name == name]
        hz, = {int(r['Hz']) for r in mappings}
        article = project.parent.name == 'Article2022'
        original = signature(project)
        before = project
        counts = set()
        for cycle in range(4):
            path = base / name / str(cycle)
            ref = [r for r in controls if r['project'] == name and r['cycle'] == str(cycle)]
            ticks, = {int(r['samples']) for r in ref}
            args_run = ['-s', '-t', str(ticks / hz)]
            folder = path / 'project'
            if not (path / 'ok.json').exists():
                copies(before, folder)
                env = dict(os.environ, QT_QPA_PLATFORM='offscreen',
                           QT_QPA_FONTDIR=str(args.gui.parent / 'lib/fonts'))
                if cycle == 0:
                    execute(args.regular, copies(folder, path / 'release'), args_run + ['-x'],
                            path / 'regular.log', env)
                else:
                    execute(args.gui, folder, [], path / 'save.log', dict(env,
                            NMSDK_EDUCATION_CAPTURE=str(folder), NMSDK_EDUCATION_SAVE_COPY='1',
                            NMSDK_EDUCATION_DESCRIPTION='1'))
                    verify(project, folder)
                if cycle in [0, 3]:
                    img = copies(folder, path / 'images')
                    execute(args.gui, img, args_run, path / 'images.log',
                            dict(env, NMSDK_EDUCATION_CAPTURE=str(img)))
                    for picture in ('window.png','scheme1.png','watch.png'):
                        assert (img / picture).stat().st_size > 1000, (img,picture)
                run = copies(folder, path / 'replay')
                if not article:
                    wr.prepare(run, template, [r['key'].rsplit('.', 1) for r in ref])
                data = wr.capture(args.console, run, ticks, in_memory=True)
                np.savez_compressed(path / 'raw.npz', **data)
                (path / 'ok.json').write_text(json.dumps([binary,sha(args.gui),sha(args.regular)]))
            if cycle:
                verify(project,folder)
            assert json.loads((path / 'ok.json').read_bytes()) == [binary,sha(args.gui),sha(args.regular)]
            current = signature(folder)
            assert original[:3] == current[:3], (name, cycle, [len(x) for x in original],
                                                [len(x) for x in current])
            with np.load(path / 'raw.npz') as data:
                assert len(data['clock']) == ticks
                for r in ref:
                    x = data[r['key']]
                    if article:
                        x = np.column_stack([data['PGenerator.Output'][:,0],x])
                    assert x.size == int(r['values'])
                    h = hashlib.sha256(x.tobytes()).hexdigest()
                    checks.append([name,cycle,r['key'],ticks,h,r['current_sha256'],h==r['current_sha256']])
                    assert checks[-1][-1], checks[-1]
            counts.add(len(ref))
            before = folder
            print(name, cycle, len(ref), 'OK', flush=True)
        signals, = counts
        for r in mappings:
            records.append([r['project'],r['native'],r['reference'],hz,signals,3,len(original[0]),
                            len(original[1]),len(original[2]),original[3]==current[3],sha(project/'README.md'),
                            sha(before/'description.txt'),binary,sha(args.regular),sha(args.gui)])
        write(args.work / 'Projects-Validation.csv',
              'project native reference Hz checked_series saves nodes links plots coords_unchanged '
              'markdown_sha256 rendered_sha256 console_sha256 regular_gui_sha256 capture_gui_sha256',records)
        write(args.work / 'Signals.csv','project cycle signal ticks current_sha256 release_sha256 equal',checks)
    assert len(records) == 68 and len(checks) == 584

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['samples','matrix','history'])
    parser.add_argument('work', type=Path)
    parser.add_argument('--console', required=True, type=Path)
    parser.add_argument('--gui', type=Path)
    parser.add_argument('--regular', type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    args.work = args.work.resolve()
    assert args.work.is_relative_to((sdk / '.lab').resolve())
    args.work.mkdir(exist_ok=True, parents=True)
    for name in ('console','gui','regular','baseline','archive'):
        if getattr(args, name):
            setattr(args, name, getattr(args, name).resolve(strict=True))
    {'samples':samples, 'matrix':matrix, 'history':history}[args.stage](args)
