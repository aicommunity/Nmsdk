"""One input pair per soma. Publish both counters and verify all prior numerical outputs."""
from pack_projects import (setup,read,xml,store_pair,capture,profiles,ports,folder,rows,write,np,digest,
                           Path,sys,hashlib,registration,json,special,added)


def record(exe,d,hz,kind):
    setup(d,hz,kind)
    doc=read(d/'Model_00.xml')
    links=doc.find('Model/Links')
    counters=['ActivePosInputs','ActiveNegInputs']
    for i,name in enumerate(profiles()):
        for slot in counters:
            entry=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(entry,'Item',Type='ULinkSide',Name=slot,Index='-1').text=f'NP{i:02d}'
            xml.SubElement(entry,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    store_pair(doc,d)
    raw=capture(exe,d,hz*2//25,in_memory=True)
    signals={}
    with np.load(folder/f'{kind}-{hz}.npz') as original:
        for i,k in enumerate(profiles()):
            def collect(fields):return np.column_stack([raw[f'NP{i:02d}.'+p] for p in fields])
            assert np.array_equal(collect(ports),original[k]),(hz,k)
            signals[k]=collect(counters)
        for k,slot in [('clock','clock'),('early','PGenerator.Output'),('late','Late.Output')]:
            assert np.array_equal(raw[slot][:,0],original[k])
    return signals


def run(before,updated,d):
    d.mkdir()
    records=[]
    for hz in [8000,16000,32000]:
        for kind in ['paired','negative','quiet']:
            for version,exe in [('before',before),('updated',updated)]:
                for i in [1,2]:
                    data=record(exe,d/str(hz)/kind/version/str(i),hz,kind)
                    if i==1:
                        h=digest(data)
                        np.savez_compressed(folder/f'{kind}-{hz}-{version}.npz',**data)
                    else:assert h==digest(data)
                    records.append([hz,kind,version,i,h,hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(hz,kind,version,flush=True)
    write('Pack-Counter-Runs','Hz input version trial sha256 console_sha256',records)


def check():
    activity=[]
    response=[]
    logs=rows('Pack-Counter-Runs')
    originals=rows('Pack-Repeats')
    for hz in [8000,16000,32000]:
        x={}
        for kind in ['paired','negative','quiet']:
            a=x[kind]=dict(np.load(folder/f'{kind}-{hz}.npz'))
            prior=[r for r in originals if int(r['Hz'])==hz and r['input']==kind]
            assert len(prior)==2+int(hz==32000) and all(digest(a)==r['sha256'] for r in prior)
            assert np.array_equal(a['clock'],(np.arange(len(a['clock']))+1)/hz)
            for k,delay in [('early',.02),('late',.025)]:
                y=np.zeros_like(a[k])
                if k=='early' or kind!='quiet':
                    for pulse in range(3):
                        ix=round((delay+pulse*.02)*hz)
                        y[ix:ix+hz//1000]=1
                assert np.array_equal(a[k],y),(hz,k)
            ref=np.column_stack([a['early'],a['late']])
            if kind=='negative':ref=np.column_stack([ref.sum(axis=1),0*a['late']])
            for version in ['before','updated']:
                observed=dict(np.load(folder/f'{kind}-{hz}-{version}.npz'))
                found=[r for r in logs if int(r['Hz'])==hz and r['input']==kind and r['version']==version]
                assert len(found)==2 and all(r['sha256']==digest(observed) for r in found)
                for k,actual in observed.items():
                    mismatch=np.flatnonzero(np.any(ref!=actual,axis=1))
                    if version=='updated':assert not mismatch.size,(hz,k,kind,mismatch[:5])
                    activity.append([hz,kind,version,k,*ref.sum(axis=0),*actual.sum(axis=0),
                                     mismatch.size,mismatch[0] if mismatch.size else ''])
        for k in profiles():
            a=x['paired'][k]
            b=x['quiet'][k]
            assert np.array_equal(a,x['negative'][k])
            assert a[:,1].max()>0 and not b[:,1].any()
            assert np.flatnonzero(a[:,3]!=b[:,3])[0]==hz//40
            def events(v):return np.flatnonzero(np.diff(np.r_[0,v[:,5]])>0)
            response.append([hz,k,len(events(a)),len(events(b)),max(abs(a[:,4]-b[:,4])),
                             max(abs(a[:,4]-x['paired'][special][:,4])),a[:,0].max(),a[:,1].max()])
        assert np.array_equal(x['paired'][special],x['paired']['NSPNeuronGenD005C5e10'])
        assert not np.array_equal(x['paired'][special],x['paired']['Sensitivity250pF'])
    return {'Pack-Counters':('Hz input version profile expected_pos expected_neg observed_pos observed_neg mismatched_samples first_tick',activity),
            'Pack-Response':('Hz profile spikes_with_inh spikes_without_inh max_effect_au versus_D005C25e11_au max_exc_g max_inh_g',response)}


if __name__=='__main__':
    if sys.argv[1:]:run(*[Path(p).resolve() for p in sys.argv[1:]])
    for stem,(head,data) in check().items():write(stem,head,data)
