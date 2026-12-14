"""Cross-check campaign artifacts by model identity, input, run, and outcome."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import csv
import gzip
import hashlib
import json
import numpy as np
from PIL import Image
from campaign import root
from reconcile_results import alternatives, scalar_summary, simulation
from verify_branch_scope import verify, verify_release


def rows(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def history():
    verify()
    verify_release()
    alternatives()
    scalar_summary()
    base='../Branch-History/'
    control=rows(base+'Live-Control')
    assert len(control)==39 and all(r['pass']=='1' for r in control)
    assert {r['case'] for r in control}==set(
        'single_step both_finished reset_one_step one_finished user_pause resume reset_restart '
        'pause_before_step manual_after_pause pause_all delayed_callback'.split())
    for name,n in [('XML-Results',28),('Editor-Results',9)]:
        selected=[x['result'] for x in rows(base+name) if x['version']=='selected']
        assert selected==['pass']*n
    assert len(rows(base+'Legacy-Interface'))==10
    zone=[r for r in rows(base+'Zone-Setters') if r['version']=='cdbd9a2322']
    assert len(zone)==28 and all(r['pass']=='True' for r in zone)


def lifecycle():
    names={r['name'] for r in rows('Native-PulseLib/Registry') if r['built']=='True'}
    variants=rows('Native-PulseLib/Model-Variants')
    assert len(names)==67 and len(variants)==109
    assert names=={r['registration'] for r in variants if r['evidence']=='Build'}
    tree=rows('Native-PulseLib/Component-Tree')
    assert len(tree)==847
    assert {r['registration']:r['runtime_class'] for r in tree if not r['path']}=={
        r['registration']:r['class'] for r in variants if r['evidence']=='Build'}
    nodes=Counter(r['registration'] for r in tree)
    for name in ['Parameters/Lifecycle-Summary','Parameters/Elements/Projects']:
        data=rows(name)
        assert Counter({r['registration']:int(r['nodes']) for r in data})==nodes
        assert {r['registration'] for r in data if r['stable_cycles']!='3'}=={'NPulseNeuronIaFStdp'}
    with gzip.open(root/'Parameters/Elements/Projects.csv.gz','rt',encoding='utf-8-sig') as f:
        weight={r['stage']:r['value'] for r in csv.DictReader(f)
                if r['component']=='NPulseNeuronIaFStdp.Soma1.ExcSynapse1' and r['property']=='Weight'}
    prev=weight['opened']
    for prefix in ('','cycle1_','cycle2_','cycle3_'):
        assert all(weight[prefix+step]==prev for step in ('ModelXML','Parameters','Build','Reset'))
        assert prev!=weight[prefix+'FirstStep']
        prev=weight[prefix+'FirstStep']
    print('Registry',len(names),len(tree),'STDP weight preserved through reset')


def experiments():
    simulation()
    papers={'N01','N02','N03','2015','2022'}
    assert papers<={r['id'] for r in rows('Publications/Publications')}
    assert papers<={r['publication'] for r in rows('Compatibility')}
    for r in rows('Equations/Equation-Mapping'):
        assert all(r[k].strip() for k in ('mechanism','paper','matlab','native','independent','qualification')),r
    for p in (root/'Experiments').glob('*.json'):
        assert json.loads(p.read_text(encoding='utf-8-sig'))
    a=rows('MATLAB/Direct/Archive-Verified')
    assert len(a)==7 and sum(int(r['runs']) for r in a)==404 and sum(int(r['signal_pairs']) for r in a)==6537
    internal=rows('Results/Internal/Repeat')
    assert len(internal)==53
    for r in internal:
        a=np.loadtxt(root/'Results/Internal'/(r['signal']+'.txt.gz'),ndmin=2)
        assert a.shape==(int(r['samples']),int(r['columns'])+2)
        assert hashlib.sha256(a.tobytes()).hexdigest()==r['sha256']
    controls=rows('Results/ProjectControls/Measurements')
    assert {(f,h,p) for f,h,p in product(['IaF','Bio','Bio2'],['2000','4000','8000'],['C0','C1','C4'])}<={
        (r['family'],r['Hz'],r['profile']) for r in controls}
    cases={(r['group'],r['case']) for r in rows('Model-History/Selection') if r['publication']=='2022'}
    assert Counter(g.split('_')[0] for g,c in cases)=={'Fig5':2,'Fig6':16,'Fig7':10,'Fig8':8}
    rates=['2000','4000','8000','16000','32000']
    repeat=defaultdict(dict)
    for r in rows('Results/Midpoint/Repeat'):
        if r['stage']=='4':
            repeat[r['group'],r['case'],r['Hz']][r['trial']]=r['sha256_numeric']
    assert set(repeat)=={(*k,h) for k,h in product(cases,rates)}
    assert all(set(v)=={'1','2'} and v['1']==v['2'] for v in repeat.values())
    pairs=rows('Results/Table2022/Common64/Summary')
    assert len(pairs)==74 and all(r['response_pass']==r['curve_pass']=='True' for r in pairs)
    for p in ('C2','C3'):
        assert {(r['group'],r['case']) for r in pairs if r['profile']==p}==cases
    for n in ('2015/Stationary/Measurements','Legacy-Networks/Original2022'):
        records=rows('Results/'+n)
        if n.startswith('2015'):
            assert len(records)==726 and all(r['pass']=='True' for r in records)
        else:
            assert len(records)==36 and all(r['time_potential_events_offset']=='identical' for r in records)
    print('2022',len(cases),len(repeat),'common 64 kHz',len(pairs))


def projects():
    base=Path('Bin/Configs/SpikeSamples/NM-Neurons')
    projects=rows('Project-Descriptions')
    assert len(projects)==29 and {r['project'] for r in projects}=={r['project'] for r in rows('Verified-Map')}
    for r in projects:
        desc=(base/r['project']/'README.md').read_text(encoding='utf-8')
        assert hashlib.sha256(desc.encode()).hexdigest()==r['sha256_lf']
        assert r['source'] in desc and r['gui_saves']=='3',r
    views=rows('Screenshots/Reopened/Views')
    for r in views:
        path=root/'Screenshots/Reopened'/(Path(r['project']).name+'-'+r['view']+'.png')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r['png_sha256']
        with Image.open(path) as im:
            assert im.size==(int(r['width']),int(r['height']))
            im.verify()
    print('Project descriptions',len(projects),'reopened images',len(views))


def manifest():
    data=rows('Completion-Evidence')
    assert {int(r['stage']) for r in data}==set(range(1,19))
    assert len({(r['stage'],r['section']) for r in data})==len(data)==39
    paths=set()
    for r in data:
        assert all(r.values())
        for path in r['evidence'].split():
            assert (root/path).is_file() and (root/path).stat().st_size>0,path
            paths.add(path)
    print('18 stages',len(data),'checks',len(paths),'files')


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    history()
    lifecycle()
    experiments()
    projects()
    manifest()
