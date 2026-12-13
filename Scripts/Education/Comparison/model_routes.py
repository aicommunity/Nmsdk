"""Join individual matched trials, serialized projects and MATLAB archive records."""
from comparison_index import root, read
from pathlib import Path
from collections import defaultdict, Counter
import csv, hashlib, json, sys, zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from projects import read as xml_read

folders={"N01-Nonlinear":"n01-corrected","Inertia":"inertia1","Midpoint":"midpoint1/S4","N02-dendrites":"n02d1","Multistate":"ms-cpp2","Multistate/Retention":"retention64","Coupling":"coupling1","Pacemaker":"pace3","Oscillation":"osc1"}
out=root/'Model-History'
full='Results/2015/Frame/NativeEdges/Profile/Full/'
mat='MATLAB/Direct/'
def digest(data):
    return hashlib.sha256(data).hexdigest()

def save(name,rows):
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def load(path):
    return json.loads((root/path).read_text(encoding='utf-8-sig'))

def select(items,key,value):
    row,=[r for r in items if r[key]==value]
    return row

def put(z,path,data):
    if path in z.namelist():
        assert z.read(path)==data,path
    else:
        z.writestr(zipfile.ZipInfo(path),data,compress_type=zipfile.ZIP_DEFLATED)

def store_project(z,key,pair,network=False):
    for name in ['Model_00.xml','Parameters_00.xml','Interface.xml','project.ini']+(['ReturnLevel.ini','ReturnTimes.ini'] if network else []):
        copies=[]
        for d in pair:
            data=(d/name).read_bytes()
            if network and name in ('Model_00.xml','Parameters_00.xml'):
                home=(d.resolve().as_posix()+'/').encode()
                assert data.count(home)==2
                data=data.replace(home,b'')
            assert b'C:/' not in data and b'C:\\' not in data
            copies.append(data)
        assert copies[0]==copies[1],(key,name)
        put(z,key+'/'+name,copies[0])
    return xml_read(pair[0]/'Model_00.xml').find('Model/Components')

def identify(comp,uid):
    cell=comp.find('N'+uid)
    ref=comp.find(uid)
    assert cell is not None and ref is not None,uid
    kinds=Counter(x.get('Class') for x in cell.iter() if x.get('Class'))
    def param(name):
        return ref.findtext('Parameters/'+name,'')
    return dict(native=cell.get('Class'),reference=ref.get('Class'),Ns=param('Ns'),Nd=param('Nd'),
                Nsyn=param('Nsyn'),Mode=param('Mode'),ModelVariant=param('ModelVariant'),
                native_classes=' '.join(k+'*'+str(v) for k,v in sorted(kinds.items())))

def cases(z):
    index={}
    for family,folder in folders.items():
        proto={'Multistate/Retention':'Results/Multistate/Retention/Grid.json',
               'Midpoint':'Experiments/ZeroStart.json'}.get(family,'Experiments/'+family+'.json')
        batches=load(proto)['batches']
        repeat='Results/'+family+'/Repeat.csv'
        records=read(repeat)
        for directory in sorted((Path('.lab')/folder).glob('*/*-1')):
            dirs=[directory,directory.with_name(directory.name[:-1]+'2')]
            group=directory.parent.name
            hz=directory.name.split('-')[0]
            key=f'{family}/{group}/{hz}'
            runs=[json.loads((d/'done.json').read_text()) for d in dirs]
            assert runs[0]==runs[1],key
            run=runs[0]
            batch=select(batches,'group',group)
            comp=store_project(z,key,dirs)
            for c in batch['cases']:
                uid=c['id']
                check=select(run['batch']['cases'],'id',uid)
                assert check==c,(key,uid)
                lines=[(i,r) for i,r in enumerate(records,2) if r.get('stage','4')=='4' and
                       r.get('group',group)==group and r.get('cell',r.get('case'))==uid and r['Hz']==hz and
                       (family!='N02-dendrites' or r['series'].startswith(batch['source']+'-'))]
                assert sorted(r['trial'] for i,r in lines)==['1','2'],key
                for _,r in lines:
                    assert r.get('numeric_sha256',r.get('sha256_numeric'))==run[uid]
                    if 'console_sha256' in r:assert r['console_sha256']==run['sha256']
                data=identify(comp,uid)
                cell=c.get('matlab_cell',c.get('cell',uid))
                index[family,group,hz,uid]=dict(project=key,protocol=proto,group=group,case=uid,
                    matlab_cell=cell,Hz=hz,**data,repeats=repeat,repeat_rows=' '.join(str(i) for i,r in lines),
                    numeric_sha256=run[uid],console_sha256=run.get('sha256',run.get('exe')))
    return index

def network(z,index):
    source=full+'Protocol.json'
    protocol=load(source)
    group=protocol['group']
    ledger=full+'Runs.csv'
    rows=read(ledger)
    for hz in map(str,protocol['rates_Hz']):
        logs=[(i,r) for i,r in enumerate(rows,2) if r['Hz']==hz]
        assert [r['repeat'] for i,r in logs]==['1','2']
        pair=[Path('.lab/profile-long')/hz/s for s in '12']
        for d,(_,r) in zip(pair,logs):
            for file,col in [('Model_00.xml','model_sha256'),('Parameters_00.xml','parameters_sha256')]:
                assert digest((d/file).read_bytes())==r[col]
            for k in ('trace_sha256','exe_sha256','arrays_sha256'):
                assert r[k]==logs[0][1][k]
            assert r['input_sha256']==r['output_sha256'] and r['changed']=='0'
        key=f'N05/{group}/{hz}'
        comp=store_project(z,key,pair,True)
        for uid in ('Motor','Renshaw'):
            data=identify(comp,uid)
            data['reference']='CoupledCells cuts (Article2022)'
            index['N05',group,hz,uid]=dict(project=key,protocol=source,group=group,case=uid,
                matlab_cell=uid,Hz=hz,**data,repeats=ledger,repeat_rows=' '.join(str(i) for i,r in logs),
                numeric_sha256=r['arrays_sha256'],console_sha256=r['exe_sha256'])

def join(index):
    archives={}
    for name in ['Index','Supplement','NEU12']:
        for row in read(mat+'Archive-'+name+'.csv'):
            assert row['series'] not in archives
            archives[row['series']]=row
    schemes={r['series'].split('-')[0]:r['file'] for r in read(mat+'Series.csv')}
    pairs=defaultdict(dict)
    def add(key,series,src,line,metric,impl,passed):
        assert key in index,key
        k=key,series,src,metric
        assert impl in ('PulseLib','NArticleNeuron') and impl not in pairs[k],k
        assert passed in ('True','False')
        pairs[k][impl]=line,passed=='True'
    for family,metric in [('N01-Nonlinear','timing_pass'),('Inertia','pass_events'),('Midpoint','response_pass'),
                          ('N02-dendrites','peak_only'),('Coupling','pass'),('Pacemaker','timing_pass'),('Oscillation','pass')]:
        for stem in (['Comparison','Comparison-Tight'] if family=='N01-Nonlinear' else ['Comparison']):
            src=f'Results/{family}/{stem}.csv'
            for i,r in enumerate(read(src),2):
                if r.get('stage','4')!='4':continue
                g=r.get('group','ModGenSyn' if r['series'].startswith('009-') else 'ModGen')
                uid=r.get('cell',r.get('case'))
                if family in ('Coupling','Pacemaker','Oscillation'):
                    uid,=[k[3] for k,v in index.items() if k[:3]==(family,g,r['cpp_Hz']) and v['matlab_cell']==uid]
                passed=r[metric] if metric!='peak_only' else str(abs(float(r['delta_peak_au']))<=.0005)
                add((family,g,r['cpp_Hz'],uid),r['series'],src,i,metric,r['implementation'],passed)
    src='Results/Multistate/Retention/Spikes.csv'
    for i,r in enumerate(read(src),2):
        passed=r['matlab_count']==r['cpp_count'] and abs(float(r['worst_ms']))<=.25 and abs(float(r['freq_pct']))<=1 and abs(float(r['peak_error']))<=.0005
        family='Multistate/Retention' if r['hz']=='64000' else 'Multistate'
        add((family,r['case'],r['hz'],'Multi'),'014-'+r['case']+'_tol-0',src,i,'all_spikes_and_peak',r['model'],str(passed))
    src='Results/N03-Source/Resolution/Comparison.csv'
    for i,r in enumerate(read(src),2):
        add(('Inertia','N03T300',r['Hz'],r['cell']),'015-'+r['mode']+'-0',src,i,
            'standard_and_all_events',r['method'],str(r['standard']==r['all_events']=='True'))
    protocol=load(full+'Protocol.json')
    src=full+'Comparison.csv'
    for i,r in enumerate(read(src),2):
        if r['first'] not in protocol['series'] or r['second'] not in ('PulseLib','cuts') or r['window']!='full':continue
        add(('N05',protocol['group'],r['Hz'],r['cell']),protocol['series'][r['first']],src,i,
            'all_edges','PulseLib' if r['second']=='PulseLib' else 'NArticleNeuron',r['all_edges'])
    results=[]
    for (key,series,src,metric),v in sorted(pairs.items()):
        data=index[key]
        a=archives[series]
        paper={'N01-Nonlinear':'N01','Midpoint':'2022','N05':'2015'}.get(key[0],'N03' if key[1].startswith('N03') else 'N02')
        p,q=v['PulseLib'],v['NArticleNeuron']
        results.append(dict(publication=paper,series=series,source_model=schemes[series.split('-')[0]],**data,
            criterion=metric,both=p[1] and q[1],native_pass=p[1],reference_pass=q[1],table=src,native_row=p[0],reference_row=q[0],
            archive=a['archive'],matlab_first=a['run1'],matlab_second=a['run2']))
    assert set(index)=={k[0] for k in pairs}
    return results

def validate_matlab(results):
    names={(r['group'],r['case']):r['block'] for r in read(mat+'Measurements2022.csv') if r['series']=='101-B_matrix-0' and r['variant']=='paper'}
    archives={r['series']:r for name in ('Index','Supplement','NEU12') for r in read(mat+'Archive-'+name+'.csv')}
    ledgers={}
    signals={}
    summary=[]
    for series in sorted({r['series'] for r in results}):
        a=archives[series]
        paths=[]
        for k in ('run1','run2'):
            p=Path('.lab/mw')/a[k].replace('n03resolution/','n03resolution2/')
            assert digest(p.read_bytes())==a[k+'_sha256'],p
            paths.append(p.parent)
        assert paths[0]!=paths[1] and paths[0].parent==paths[1].parent
        with (paths[0].parent/'ports.csv').open(encoding='utf-8-sig') as f:
            ports=list(csv.DictReader(f))
        ledger=a['ledger']
        if ledger not in ledgers:ledgers[ledger]=read(ledger if '/' in ledger else mat+ledger)
        expected={}
        for r in ledgers[ledger]:
            if 'mode' in r and 'sha256_both' in r:
                if series=='014-'+r['mode']+'-0':expected[r['file']]=r['sha256_both']
            elif r['series']==series:
                assert r['first_sha256']==r['second_sha256']
                expected[r['signal']+'.csv']=r['first_sha256']
        assert len(expected)==int(a['pairs']) and {p['key']+'.csv' for p in ports}==set(expected),series
        for file,h in expected.items():
            for d in paths:assert digest((d/file).read_bytes())==h,(d,file)
        signals[series]=ports
        summary.append(a)
    for r in results:
        label=r['matlab_cell']
        if r['publication']=='2022':label=names[r['group'],r['case']]
        if r['publication']=='2015':label={'Motor':'Size3 Cell','Renshaw':'Simple Cell'}[label]
        rows=[p for p in signals[r['series']] if p['block'].split('/',1)[1].rstrip()==label.rstrip()]
        block,={p['block'] for p in rows}
        r['matlab_cell']=block
        r['logged_ports']=' '.join(p['key'] for p in rows)
    return summary

def extra_trains():
    import gzip, numpy as np
    trains=defaultdict(list)
    with gzip.open(root/full/'Spikes.csv.gz','rt',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if .15<=float(r['on_s'])<=14.5:
                trains[r['cell'],r['Hz'],r['implementation']].append(float(r['on_s'])*1000)
    for r in read('Results/N03-Source/Resolution/Events.csv'):
        trains[r['mode'],r['cell']].append(float(r['start_s'])*1000)
    for r in read('Results/Multistate/Events.csv'):
        if r['implementation']=='Simulink':trains[r['mode']].append(float(r['time_s'])*1000)
    lookup={(r['group'],r['case']):r for r in read(mat+'Measurements2022.csv') if r['series']=='101-B_matrix-0' and r['variant']=='paper'}
    def get(row,a,b):
        g,c,hz,series=row['group'],row['case'],row['Hz'],row['series']
        rate=int(hz)
        if row['publication']=='2015':
            key='newlong' if series.endswith('-0') else 'n05precision'
            v=[trains[c,hz,k] for k in (key,'PulseLib','cuts')]
            expected=[a['count1'],a['count2'],b['count2']]
        elif row['publication']=='2022':
            m=lookup[g,c]
            data=np.loadtxt(root/f'Results/Midpoint/S4/{g}-{c}-{hz}.csv.gz',delimiter=',',skiprows=1)
            t=data[:,1]
            if c=='IaF':
                pulse=data[:,4]>.5
                y=t[pulse & np.r_[True,~pulse[:-1]]]
            else:
                on=data[:,8]>=0
                y=t[on]+1000*(data[on,8]-1/rate)
            fire=data[:,6]>0
            x=t[fire]+1000*(data[fire,7]-1/rate)
            v=[[float(k) for k in m['events_ms'].split(';') if k]]
            v.extend([list(z[(z>=-1e-8)&(z<=100+1e-8)]) for z in [y,x]])
            expected=[a['matlab_count'],a['cpp_count'],b['cpp_count']]
        elif row['criterion'] in ('all_spikes_and_peak','standard_and_all_events'):
            multi=row['criterion']=='all_spikes_and_peak'
            mode=series.split('-')[1]
            v=[trains[mode] if multi else trains[mode,c]]
            sub=('Multistate/Retention' if hz=='64000' else 'Multistate') if multi else 'Inertia'
            with np.load(root/f'Results/{sub}/{g}-{c}-{hz}.npz') as data:
                sha=hashlib.sha256()
                for name in sorted(data):
                    sha.update(name.encode())
                    sha.update(data[name].tobytes())
                assert sha.hexdigest()==row['numeric_sha256']
                for mask,offset in [(data['on_s']>=0,'on_s'),(data['ref_event']>0,'ref_offset_s')]:
                    v.append(list(1000*(data['end_s'][mask]-1/rate+data[offset][mask])))
            expected=[a['matlab_count'],a['cpp_count'],b['cpp_count']] if multi else [a['ref_count'],a['count'],b['count']]
        else:
            assert row['criterion']=='peak_only'
            return None
        assert list(map(len,v))==list(map(int,expected)),(g,c,hz,series,list(map(len,v)),expected)
        return v
    return get


def timing(result):
    extra=extra_trains()
    tables={}
    for row in result:
        for key in ('matlab_n','native_n','reference_n','matlab_native_ms','matlab_reference_ms','native_reference_ms','all_three_025ms'):
            row[key]=''
        path=row['table']
        if path not in tables:tables[path]=read(path)
        v=tables[path]
        a,b=[v[int(row[k])-2] for k in ('native_row','reference_row')]
        if row['criterion']=='response_pass':
            assert all(x['pre_matlab']==x['pre_cpp'] for x in (a,b))
        if 'matlab_events_ms' not in a:
            trains=extra(row,a,b)
            if trains is None:continue
            for key,values in zip(('matlab_n','native_n','reference_n'),trains):
                row[key]=len(values)
        else:
            assert a['matlab_events_ms']==b['matlab_events_ms']
            trains=[]
            for r,prefix,key in [(a,'matlab','matlab_n'),(a,'cpp','native_n'),(b,'cpp','reference_n')]:
                stamps=[float(x) for x in r[prefix+'_events_ms'].split(';') if x]
                assert len(stamps)==int(r[prefix+'_count']) and all(y>x for x,y in zip(stamps,stamps[1:]))
                trains.append(stamps)
                row[key]=len(stamps)
        passed=True
        for i,j,key in [(0,1,'matlab_native_ms'),(0,2,'matlab_reference_ms'),(1,2,'native_reference_ms')]:
            if len(trains[i])!=len(trains[j]):
                passed=False
            elif trains[i]:
                delta=max(abs(x-y) for x,y in zip(trains[i],trains[j]))
                row[key]=delta
                passed=passed and delta<=.25
        row['all_three_025ms']=passed if any(trains) else ''

def build():
    import io
    mem=io.BytesIO()
    with zipfile.ZipFile(mem,'w') as z:
        records=cases(z)
        network(z,records)
        result=join(records)
        archives=validate_matlab(result)
        timing(result)
    with zipfile.ZipFile(mem) as z:
        assert z.testzip() is None
        manifest=[dict(path=name,bytes=len(z.read(name)),sha256=digest(z.read(name))) for name in sorted(z.namelist())]
    assert Counter(str(r['all_three_025ms']) for r in result)=={'True':322,'False':156,'':162}
    assert sum(r['both'] and str(r['all_three_025ms'])=='False' for r in result)==58
    assert sum(not r['both'] and str(r['all_three_025ms'])=='True' for r in result)==4
    assert len(result)==640 and len(records)==396 and len(manifest)==482
    assert len(archives)==48 and sum(int(r['pairs']) for r in archives)==1002
    save('Matched-Cases',result)
    save('Matched-Simulink',archives)
    save('Matched-Inputs',manifest)
    (out/'Matched-Inputs.zip').write_bytes(mem.getvalue())
    print('pairs',Counter((r['publication'],r['both']) for r in result))
    print('events',Counter((r['publication'],r['all_three_025ms']) for r in result))

if __name__=='__main__':build()
