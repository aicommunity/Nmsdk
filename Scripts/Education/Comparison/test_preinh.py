"""Test the parameter path separately from the numerical outcome of full UNet projects."""
from preinh_response import keys,rows,out,np,hashlib,write
from collections import Counter


def registration():
    raw=rows('Preinh-Registration')
    lookup={(r['version'],r['phase'],r['property']):float(r['value']) for r in raw}
    assert len(lookup)==len(raw)==380
    versions=['02c89326bd','8c04814f74','current','selected']
    for version,stage,field in lookup:
        value=lookup[version,stage,field]
        override=stage!='first' and version in ['8c04814f74','selected']
        assert lookup['8c04814f74',stage,field]==lookup['selected',stage,field]
        assert lookup['02c89326bd',stage,field]==lookup['current',stage,field]
        if field.endswith('.Capacity'):assert value==(2.5e-10 if override else 1e-9)
        elif field.endswith('.DissociationTC'):assert value==(.002 if override else .005)
        else:assert value==lookup['current','first',field]
    assert {r['builds'] for r in raw if r['version'] in versions[:2]}=={'2'}
    assert len({r['events_sha256'] for r in rows('Preinh-Runs')})==1


def xml():
    raw=rows('Preinh-XML')
    seen=set()
    for r in raw:
        k=r['cell']
        kind=r['input']
        pair=(k,kind,r['console'],r['file'],r['cycle'],r['node'],r['property'])
        assert pair not in seen
        seen.add(pair)
        full=kind=='full' and k in ['Applied','Selected']
        expected={'Threshold':.0117 if kind in ['threshold','full'] else .00001,
                  'Capacity':2.5e-10 if full or k in ['Explicit','Capacity'] else 1e-9,
                  'DissociationTC':.002 if full or k in ['Explicit','Decay'] else .005,
                  'InhibitionCoeff':2.5,'UsePresynapticInhibition':1}
        assert float(r['value'])==expected[r['property']],r
    assert len(raw)==2376 and Counter(r['cycle'] for r in raw)=={'1':792,'2':792,'3':792}


def replay():
    results=[]
    for suffix,prefix in [('Repeats',''),('Explicit','explicit-')]:
        logs=rows('Preinh-'+suffix)
        assert len(logs)==12
        for hz in [8000,16000,32000]:
            a=dict(np.load(out/f'Preinh/{prefix}{hz}.npz'))
            assert np.array_equal(a['clock'],(np.arange(hz//5)+1)/hz)
            idx=np.flatnonzero(a['pulse'])
            assert np.array_equal(idx,np.concatenate([np.arange(t,t+hz//1000) for t in range(hz//10,hz//5,hz//50)]))
            for exe in ['Bio2SeriesConsole','PreinhTrialConsole']:
                h=hashlib.sha256()
                for k,v in sorted(a.items()):
                    if exe=='Bio2SeriesConsole' and k in ['Base','Applied','Selected']:continue
                    h.update(k.encode()+b'\0'+v.tobytes())
                observed=[r for r in logs if r['console']==exe and int(r['Hz'])==hz]
                assert [r['trial'] for r in observed]==['1','2']
                assert all(r['signals_sha256']==h.hexdigest() for r in observed)
            for k in keys:
                z=a[k]
                assert z.shape==(hz//5,5) and np.isfinite(z).all()
                eq='Explicit' if prefix and k in ['Applied','Selected'] else 'Current'
                if k in keys[:4]:assert np.array_equal(z,a[eq])
                g,e,i,u,y=z.T
                spikes=np.flatnonzero(np.diff(np.r_[0,y])>0)
                changes=np.flatnonzero(np.any(z!=a['Explicit'],axis=1))
                results.append([prefix[:-1] or 'sparse',hz,k,max(g),max(u),len(spikes),
                                (spikes[0]+1)/hz if len(spikes) else '',changes[0] if len(changes) else '',
                                max(abs(u-a['Explicit'][:,3])),int(np.array_equal(z,a['Explicit']))])
    return results


def type_control():
    from preinh_type import audit
    props=rows('Preinh-Type')
    assert [list(r.values()) for r in props]==[['' if v is None else v for v in x] for x in audit()]
    assert Counter(r['comparison'] for r in props)=={'equal':593,'different':10,'missing':8}
    seen=rows('Preinh-Type-Readback')
    assert len(seen)==60 and all(float(r['Type'])==1 for r in seen)
    replayed=rows('Preinh-Type-Replay')
    assert len(replayed)==16
    for family in ['Bio','Bio2','NewSyn']:
        for hz in ([8000,32000] if family=='NewSyn' else [2000,4000,8000]):
            data=out.parent/'Neuron-Models-Comparison/Results'
            h=hashlib.sha256()
            if family=='NewSyn':
                with np.load(data/f'NewSyn/pulse-{hz}.npz') as raw:
                    for k,v in raw.items():h.update(k.encode()+b'\0'+v.tobytes())
            else:
                with np.load(data/f'ProjectControls/{family}-{hz}.npz') as raw:
                    for k,v in [('pulse',raw['pulse'][:,2]),('potential',raw['C0'][:,0]),('level',raw['C0'][:,1])]:
                        h.update(k.encode()+b'\0'+v.tobytes())
            observed=[r for r in replayed if r['family']==family and int(r['Hz'])==hz]
            assert [r['trial'] for r in observed]==['1','2']
            assert all(r['sha256']==h.hexdigest() for r in observed)


def test_preinh():
    type_control()
    registration()
    xml()
    result=replay()
    assert [[str(x) for x in row] for row in result]==[list(r.values()) for r in rows('Preinh-Signals')]


if __name__=='__main__':
    write('Preinh-Signals','input Hz cell peak_g peak_au spikes first_s first_diff_tick max_diff_au identical',replay())
    test_preinh()
    print('Preinh registration and project tests passed')
