"""Verify the two Bio2 repeats against the 2022 S4 and Simulink archives."""
from bio2_matrix import batches, prepare, root, output, folder, rates, read, np, hashlib, Path, table, sys
from project_controls import flatten
from midpoint_results import readrows
from matrix_pairs import Dense, process, assess, out


def structure(base):
    rows=[]
    for b in batches:
        group=b['group']
        src=[]
        for use in [False,True]:
            d=base/group/str(int(use))
            prepare(d,b,8000,use)
            doc=read(d/'Model_00.xml')
            params=read(d/'Parameters_00.xml')
            comp=doc.find('Model/Components')
            assert flatten(comp.find('PGenerator'))==flatten(params.find('Model/Components/PGenerator'))
            for c in b['cases']:
                name='N'+c['id']
                assert flatten(comp.find(name))==flatten(params.find('Model/Components/'+name))
            src.append(doc)
        def links(doc):
            return [(e.findtext('Item'),e.find('Item').get('Name'),t.text,t.get('Name'))
                    for e in doc.find('Model/Links') for t in e.findall('Connector')]
        assert links(src[0])==links(src[1])
        for c in b['cases']:
            name='N'+c['id']
            a,b2=[flatten(doc.find('Model/Components/'+name)) for doc in src]
            assert a.keys()==b2.keys()
            changes={k for k in a if a[k]!=b2[k]}
            if c['Mode']==2:assert not changes
            else:
                expected={'Class','MembraneClassName'}|{'Soma%d.Class'%(i+1) for i in range(c['Ns'])}
                expected|={'Dendrite1_%d.Class'%(i+1) for i in range(c['Nd'])}
                assert changes==expected and all(b2[k]==a[k]+'2' for k in changes)
                assert a['Class']=='NSPNeuronBio' and a['MembraneClassName']=='NPMembraneBio'
            inputs=[t for s,port,t,dst in links(src[0]) if s=='PGenerator' and t.startswith(name+'.')]
            assert len(inputs)==c['Nsyn']
            rows.append([group,c['id'],c['Ns'],c['Nd'],len(inputs),a['Class'],b2['Class'],
                         len(a)-len(changes),' '.join(sorted(changes))])
    assert len(rows)==36
    table(folder+'/Structure','group case Ns Nd Nsyn first second equal_fields class_changes',rows)


def compare():
    dense=Dense()
    repeats=readrows(output/'Repeat.csv')
    records={(r['group'],r['case'],int(r['Hz']),int(r['trial'])):r for r in repeats}
    assert len(records)==len(repeats)==360
    baseline={(r['group'],r['cell'],int(r['Hz']),int(r['trial'])):r for r in readrows(out/'Replay2022.csv')}
    original={(r['group'],r['cell'],int(r['Hz']),r['pair']):r for r in readrows(out/'Dense/Pairs.csv')}
    rows=[]
    summary=[]
    for hz in rates:
        pairs=[]
        process(dense,[],pairs,[],'Midpoint/S4',hz)
        assert len(pairs)==72
        results=[]
        for p,a in zip(pairs[::2],pairs[1::2]):
            assert p[:4]==a[:4] and p[4]=='PulseLib' and a[4]=='NArticleNeuron'
            group,case=p[1:3]
            x=np.loadtxt(out/f'S4/{group}-{case}-{hz}.csv.gz',delimiter=',',skiprows=1)
            key=group,case,hz
            for i in (1,2):
                r=records.pop((*key,i))
                b=baseline.pop((*key,i))
                assert r['source']==f'{group}-{case}-{hz}.csv.gz'
                assert int(r['samples'])==len(x)
                assert hashlib.sha256(x[:,2:].tobytes()).hexdigest()==r['data_sha256']
                assert hashlib.sha256(x.tobytes()).hexdigest()==b['current_sha256']==b['archive_sha256']
            m=(p[7],p[9],p[17],p[11],p[14])
            def cpp(z):return z[8],z[10],z[18],z[12],z[15]
            interval=(x[:,1]>1e-8)&(x[:,1]<=100+1e-8)
            diff=x[interval,3]-x[interval,5]
            passed=[]
            for tag,left,right,err,rms in [('MP',m,cpp(p),p[21],p[22]),('MA',m,cpp(a),a[21],a[22]),
                    ('PA',cpp(p),cpp(a),abs(diff).max(),np.sqrt(np.mean(diff**2)))]:
                score=assess(left,right)
                old=original.pop((*key,tag))
                assert old['response_pass']==str(score[-1])
                assert old['waveform_pass']==str(err<=.0005)
                assert float(old['waveform_max_au'])==err
                rows.append([*key,r['family'],tag,*score,err,rms,err<=.0005])
                passed.append((score[-1],err<=.0005,err))
            if case!='IaF':
                results.append([all(z[0] for z in passed),all(z[1] for z in passed),max(z[2] for z in passed)])
        assert len(results)==35
        summary.append([hz,35,sum(z[0] for z in results),sum(z[1] for z in results),
                        sum(z[0] and z[1] for z in results),max(z[2] for z in results)])
    assert not records and not baseline and not original
    table(folder+'/Comparison','group case Hz family pair pre1 pre2 count1 count2 peak_abs_au latency_abs_ms frequency_abs_pct response_pass waveform_max_au rms_au waveform_pass',rows)
    table(folder+'/Summary','Hz csnm response waveform both max_au',summary)
    print(summary)


if __name__=='__main__':
    structure(Path(sys.argv[1]).resolve())
    compare()
