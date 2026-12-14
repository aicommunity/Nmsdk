"""Both relay edges in the 2022 protocols, as an extension to existing raw records."""
from table2022 import (dest,result,batches,cases,setup,settings,digest,read,store_pair,xml,
                       capture,np,Path,hashlib,sys,table)
from table2022_results import rows,matlab,sim_case,cpp_case
from itertools import combinations

target=result+'/Widths'
folder=dest/'Widths'
rates=(32000,64000)


def previous(g,hz):
    high=hz==64000
    path=dest/('Common64/'+g+'.npz' if high else f'Cpp/{g}-{hz}.npz')
    log=rows(dest/('Common64/Runs.csv' if high else 'CppRuns.csv'))
    with np.load(path) as src:
        data=dict(src)
    expected=[r for r in log if r['group']==g and int(r['Hz'])==hz]
    assert [r['trial'] for r in expected]==['1','2']
    assert [r['sha256'] for r in expected]==[digest(data)]*2
    return data


def prepare(d,b,hz):
    setup(d,b,hz)
    tree=read(d/'Model_00.xml')
    links=tree.find('Model/Links')
    for c in settings(b):
        if c['Mode']==2:
            continue
        for port in ['Signal','SwitchOffset']:
            edge=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(edge,'Item',Type='ULinkSide',Name=port,Index='-1').text=c['id']
            xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    store_pair(tree,d)


def run(work,exe):
    folder.mkdir(exist_ok=True)
    records=[]
    version=hashlib.sha256(exe.read_bytes()).hexdigest()
    for hz in rates:
        for b in batches:
            g=b['group']
            old=previous(g,hz)
            expected={c['id']+'.'+p for c in settings(b) if c['Mode']!=2
                      for p in ['SwitchOffset','Signal']}
            for trial in (1,2):
                d=work/f'{g}-{hz}'/str(trial)
                prepare(d,b,hz)
                raw=capture(exe,d,round(hz*b['stop_s']),in_memory=True)
                assert not (d/'console.log').read_bytes().strip(),d
                assert set(raw)==set(old)|expected
                for key in old:
                    np.testing.assert_array_equal(raw[key],old[key],err_msg=key)
                extra={k:raw[k] for k in expected}
                record=[g,hz,trial,version,digest(old),len(old),digest(extra),len(extra)]
                if trial==1:
                    np.savez_compressed(folder/f'{g}-{hz}.npz',**extra)
                else:
                    assert record[3:]==records[-1][3:]
                records.append(record)
                print(g,hz,trial,flush=True)
    table(target+'/Repeat','group Hz trial console_sha256 original_sha256 original added_sha256 added',records)


def decode(offset,level,hz):
    assert offset.shape==(len(level),2)
    assert np.all(np.isfinite(offset)) and np.all(np.isin(level,[0,1]))
    mark=offset>=0
    assert np.all(offset[mark]<=1/hz+1e-12)
    assert np.array_equal(mark[:,0].astype(int)-mark[:,1].astype(int),np.diff(level,prepend=0))
    return tuple(np.flatnonzero(mark[:,i])/hz+offset[mark[:,i],i] for i in [0,1])


def paired(on,off):
    assert len(on)==len(off) and np.all(on<off) and np.all(off[:-1]<=on[1:])
    return np.column_stack((on,off,off-on))


def measurements(archive,g,c,profile,hz,data,extra):
    from table2022 import cfg
    label=('Zone1' if c['Gain']==.3 else 'Zone2') if g=='Fig5' else g.split('_')[0]+'_'+c['id']+'/CSNM LTZone'
    t,y=archive['on' if profile.startswith('C3') else 'off',label,3]
    assert np.all(np.isin(y,[0.,2.]))
    switch=np.diff(y,prepend=0.)
    results={'MATLAB':(t[switch>0],t[switch<0])}
    tag=profile+'_'+c['id']
    results['Article']=decode(extra[tag+'.SwitchOffset'],extra[tag+'.Signal'][:,0],hz)
    for k,name in [('M','BioMidpoint'),('T','Bio2Midpoint')]:
        zone=k+tag+'.LTZone.'
        results[name]=decode(data[zone+'SwitchOffset'],data[zone+'Output'][:,0],hz)
    baseline={'MATLAB':sim_case(archive,g,c,profile),**dict(cpp_case(data,hz,c,profile))}
    edge=c['stimulus']['start']
    front,=np.flatnonzero(np.diff(data['PGenerator.Output'][:,0],prepend=0)>0)
    assert abs(edge-front/hz)<1.e-10
    windows={}
    for name,(on,off) in results.items():
        a=paired((on-edge)*1000,(off-edge)*1000)
        np.testing.assert_allclose(a[:,0],baseline[name][2],atol=1.e-7,rtol=0)
        windows[name]={'pre':a[a[:,0]<-1.e-8],
                       'response':a[(a[:,0]>=-1.e-8)&(a[:,0]<=cfg['criteria']['window_ms']+1.e-8)]}
        assert sum(map(len,windows[name].values()))==len(a)
    return windows


def analyze():
    archive=matlab()
    log=rows(folder/'Repeat.csv')
    assert len(log)==36 and len({r['console_sha256'] for r in log})==1
    signals,pairs,summary=[],[],[]
    for hz in rates:
        for b in batches:
            g=b['group']
            data=previous(g,hz)
            with np.load(folder/f'{g}-{hz}.npz') as raw:
                extra=dict(raw)
            checks=[r for r in log if r['group']==g and int(r['Hz'])==hz]
            assert [r['trial'] for r in checks]==['1','2']
            original,added=digest(data),digest(extra)
            assert all((r['original_sha256'],r['added_sha256'])==(original,added) and
                       (int(r['original']),int(r['added']))==(len(data),len(extra)) for r in checks)
            for profile,c in cases(b):
                key=[g,c['id'],profile,hz]
                if c['Mode']==2:
                    summary.append(key+['reset',None,None,None,None,None])
                    continue
                windows=measurements(archive,g,c,profile,hz,data,extra)
                for section in ('pre','response'):
                    counts={name:len(v[section]) for name,v in windows.items()}
                    for name,v in windows.items():
                        signals.extend(key+[section,name,j,*row] for j,row in enumerate(v[section],1))
                    maxima=[]
                    for left,right in combinations(windows,2):
                        a,both=windows[left][section],windows[right][section]
                        match=len(a)==len(both)
                        errors=[None]*4
                        if match and len(a):
                            diff=np.abs(a-both)
                            maxima.append(diff.max(axis=0))
                            errors=[*maxima[-1],float(np.sqrt(np.mean(diff[:,2]**2)))]
                        pairs.append(key+[section,left,right,len(a),len(both),match,*errors])
                    same=len(set(counts.values()))==1
                    errors=np.max(maxima,axis=0) if maxima and same else [None]*3
                    summary.append(key+[section,min(counts.values()),max(counts.values()),*errors])
    key='group case profile Hz window '
    return [('Signals',key+'model index on_ms off_ms width_ms',signals),
            ('Pairs',key+'left right n_left n_right equal_count max_on_ms max_off_ms max_width_ms rms_width_ms',pairs),
            ('Summary',key+'min_count max_count max_on_ms max_off_ms max_width_ms',summary)]


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    if len(sys.argv)>1:
        run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
    for name,fields,data in analyze():
        table(target+'/'+name,fields,data)
        print(name,len(data))
