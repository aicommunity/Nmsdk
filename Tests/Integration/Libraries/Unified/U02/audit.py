"""U02. Run on a server after the selected role finishes. Python without -O."""
from pathlib import Path
from collections import Counter, defaultdict
from xml.etree import ElementTree
import csv
import hashlib
import json
import math
import re
import subprocess
import sys

assert sys.platform=='linux' and not sys.flags.optimize
base = Path.cwd()
frozen, work, logs = (base/d for d in ('frozen','work','logs'))
role, label, *extra = sys.argv[1:]
assert re.fullmatch('[a-z]+[0-9]{2}',label)
out = base/'summary'/label
out.mkdir()
subprocess.run(['sha256sum','--quiet','-c','frozen.sha256'],check=True)
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
summary = dict(frozen=sha(base/'frozen.sha256'),audit=sha(Path(__file__)))
deviations = []

def completed(name):
    folder = logs/name
    assert (folder/'exit').read_text().strip()=='0', name
    summary[name+'_log'] = sha(folder/'run.txt')

def rows(p,sep=','):
    with p.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream,delimiter=sep))

def write(name,items):
    with (out/name).open('x',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)

def keyed(items,keys):
    index = {tuple(r[k] for k in keys.split()):r for r in items}
    assert len(index)==len(items)
    return index

def compare(name,items,keys,size,sep=',',floats=''):
    p = frozen/name
    ref = keyed(rows(p,sep),keys)
    actual = keyed(items,keys)
    assert len(ref)==size and ref.keys()==actual.keys()
    count,err = 0,0.
    for k,a in ref.items():
        b = actual[k]
        assert a.keys()==b.keys()
        mismatch = False
        for field,v in a.items():
            if field in floats.split() and v and b[field]:
                d = abs(float(v)-float(b[field]))
                assert math.isfinite(d)
                err = max(err,d)
                if d<=1.e-10:
                    continue
            if v!=b[field]:
                deviations.append(dict(file=name,key=k,field=field,old=v,new=b[field]))
                mismatch = True
        count += not mismatch
    summary[name] = dict(rows=size,matched=count,max_delta=err,original=sha(p),
                         repeat=sha(work/name) if (work/name).exists() else None)

dev = {22,37,45,51,60,61,64,84,90,111,129,134}

def duplicates(items):
    g = defaultdict(list)
    for i,item in enumerate(items,1):
        g[tuple(item)].append(i)
    return [v for v in g.values() if len(v)>1]

def iris():
    completed('iris')
    panel = rows(work/'panel.csv')
    compare('panel.csv',panel,'kind key rule start order',5114)
    compare('sequence.csv',rows(work/'sequence.csv'),'variant stage',42)
    data = [list(map(float,x.split())) for x in (work/'iris_delays.txt').read_text().splitlines()]
    assert len(data)==150 and all(len(v)==5 and v[4]==.2 for v in data)
    summary['duplicate_vectors'] = duplicates(data)
    summary['outside_distinct'] = len({tuple(v) for i,v in enumerate(data,1) if i not in dev})
    subsets = defaultdict(list)
    for r in panel:
        group = r['kind']
        if group=='iris':
            group = 'dev' if int(r['key']) in dev else 'outside'
        subsets[group].append(r)
    summary['panel'] = {k:dict(n=len(v),done=sum(int(r['done']) for r in v),
                            presentations=sum(int(r['iterations']) for r in v)) for k,v in subsets.items()}
    text = (logs/'iris/run.txt').read_text()
    m = keyed(rows(frozen/'ref/measured.csv'),'set key')
    n = Counter(kind for kind,_ in m if kind not in ('order150','all150'))
    seq = rows(work/'sequence.csv')
    summary['stages_vs_measured'] = {}
    for kind,offset in [('order150',14),('all150',28)]:
        for i,r in enumerate(seq[offset:offset+14],1):
            ref = m[kind,str(i)]
            assert r['stage']==str(i) and ref['N']==r['errors']
            for field in ('D','S'):
                assert ref[field]==' '.join([r[field+str(j)] for j in range(1,5)]+['1'])
        summary['stages_vs_measured'][kind] = 14
    assert len(m)==171
    assert len(n)==11 and all(f'{key} 13 из 13' in text and v==13 for key,v in n.items())
    assert 'расхождения []' in text
    summary['previous'] = n
    summary['sequence'] = re.findall(r'(.+?) структур (\d+) из 14; ответов (\d+) из 2100',text)
    assert len(summary['sequence'])==3 and summary['sequence'][-1][1:]==('14','2100')

def packet():
    completed('packet')
    completed('known')
    completed(extra[0])
    data = rows(work/'check.csv',';')
    diffs = 'dscore dlow dhigh dtheta dgap'
    compare('check.csv',data,'source',96,';',diffs+' margin')
    assert all(r['same_path']==r['same_purpose']==r['selected']=='True' and
               r['state']==r['ours'] and r['map_same'] in ('','True') for r in data)
    summary['gap'] = [r['source'] for r in data if r['ours']=='gap']
    summary['maps'] = Counter(r['source'][0] for r in data if r['map_same'])
    summary['search_probes'] = sum(int(r['passes']) for r in data)
    summary['numerical'] = {k:max(abs(float(r[k])) for r in data if r[k]) for k in diffs.split()}
    assert max(summary['numerical'].values())<=1.e-10
    assert len(summary['gap'])==7 and sum(summary['maps'].values())==36
    known = [r for i in range(32) for r in rows(work/f'gh-{i:02d}.csv',';')]
    known.sort(key=lambda r:(r['task'],r['method']))
    write('known.csv',known)
    compare('final_GH.csv',known,'task method',96,';','Up Um train mapUp mapUm map margin')
    summary['known'] = {}
    for kind in sorted({r['method'] for r in known}):
        rr = [r for r in known if r['method']==kind]
        summary['known'][kind] = dict(ready=sum(int(r['ready']) for r in rr),
                control=sum(int(r['control']) for r in rr),
                full=sum(int(r['ready']) and int(r['miss'])==int(r['false'])==0 for r in rr))
    controls = out.parent/extra[0]
    split = rows(controls/'splits.csv')
    assert len(split)==32
    summary['splits'] = {k:sum(int(r[k]) for r in split) for k in split[0] if k!='task'}
    summary['overlap'] = [r for r in rows(controls/'known-overlap.csv') if r['overlap']!='[]']
    timed = rows(controls/'timing.csv')
    assert len(keyed(timed,'source case'))==3738 and all(r['same']=='1' for r in timed)
    summary['observed'] = Counter('inactive' if not r['observed'] else 'first' for r in timed)
    summary['errors'] = Counter(r['group'] for r in timed if r['correct']=='0')
    write('errors.csv',[r for r in timed if r['correct']=='0'])

def native():
    completed('native')
    path = work/'native'
    subprocess.run(['sha256sum','--quiet','-c',path/'build.sha256'],check=True)
    data = rows(frozen/'expected.csv')
    assert len(data)==449
    assert sha(work/'measured.csv')=='0b40e62a74f94a47e6c695d4f86e223c55888577abf64f27597d1dc995c46b70'
    measured = keyed([r for r in rows(work/'measured.csv')
                      if r['set'] not in ('order150','all150')],'set key')
    assert len(measured)==143 and measured.keys()==keyed(data[:143],'set key').keys()
    for r in data[:143]:
        assert all(r[k]==v for k,v in measured[r['set'],r['key']].items())
    covered = {}
    totals = 0
    for i in range(1,10):
        sub = path/f'shard{i:02d}'
        assert (sub/'exit').read_text()=='0'
        tree = ElementTree.parse(sub/'tests.xml')
        for case in tree.iter('testcase'):
            assert case.get('status')=='run' and case.get('result')=='completed' and not list(case)
            if case.get('name')=='ReferenceTotals':
                totals += 1
                continue
            idx = int(re.fullmatch('StructureAndIterations/([0-9]+)',case.get('name'))[1])
            assert idx not in covered
            covered[idx] = i
    assert totals==1 and sorted(covered)==list(range(449))
    write('cases.csv',[dict(index=i,shard=covered[i],reference='measured' if i<143 else 'predicted',
                             mode=r['set'],key=r['key'],step=r['step'],order=r['order'],
                             expected_N=r['N'],passed=1) for i,r in enumerate(data)])
    summary['binary'] = sha(path/'runtime/Uni02')
    summary['reference_totals'] = totals
    summary['cases'] = Counter(r['set'] for r in data)
    summary['matched_presentations'] = [sum(int(r['N']) for r in group) for group in (data[:143],data[143:])]

def fronts():
    completed(extra[0])
    folder = work/extra[0]
    reports = [json.loads(l) for l in (folder/'results.jsonl').read_text().splitlines()]
    results = {r['case']:r for r in reports}
    assert len(results)==len(reports)==938 and results.keys()==json.loads((folder/'cases.json').read_text()).keys()
    assert all(r['levels_changed_vs_nominal']==0 and r['input_events']==r['measured_edges'] for r in reports)
    packet = [r for r in reports if not r['case'].startswith('I')]
    assert len(packet)==32 and all(r['states']==[[0,2],[r['samples']*1600,0]] for r in packet)
    summary['groups'] = sha(folder/'groups.json')
    summary['packets'] = sum(r['samples'] for r in packet)
    summary['packet_events'] = sum(r['measured_edges'] for r in packet)
    summary['receptor_values'] = sum(r['observed_synapse_values'] for r in reports)
    summary['residual'] = max(r.get('max_residual',0) for r in reports)
    pairs = []
    for mode in ('00','02'):
        diff = Counter()
        actual = []
        for i in [*range(1,151),'mean']:
            tag = 'I'+str(i).zfill(3)+'_'+mode
            src,grid,raw = (results[tag+'_'+p]['measured'] for p in ('source','grid','raw'))
            assert src==grid
            s = [v[0][0] for v in src]
            actual.append(s)
            for j,(a,b) in enumerate(zip(src,raw,strict=True),1):
                delta = b[0][0]-a[0][0]
                if delta:
                    diff[str(j)+'/'+str(delta)] += 1
                pairs.append(dict(mode=mode,key=i,line=j,source=a[0][0],grid=grid[j-1][0][0],raw=b[0][0],delta=delta))
        summary[mode] = dict(raw_minus_source=diff,duplicates=duplicates(actual[:-1]),
                             outside_distinct=len({tuple(v) for i,v in enumerate(actual[:-1],1) if i not in dev}))
    write('fronts.csv',pairs)

{'iris':iris,'packet':packet,'fronts':fronts,'native':native}[role]()
summary['deviations'] = len(deviations)
if deviations:
    write('differences.csv',deviations)
text = json.dumps(summary,indent=2,ensure_ascii=False)
(out/'report.json').write_text(text+'\n')
print(text)
assert not deviations
