"""Repeat all 36 cases at the finest C++ step with zero-valued SLX ion integrators."""
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,setp,hashlib,json,spec
from buffered import capture
from matlab_results import events
import gzip

dest=root/'Results/ZeroStart'
description=root/'Experiments/ZeroStart.json'
def design():
    batches=[]
    for b in json.loads(spec.read_text())['batches']:
        if not b['group'].startswith('Fig'):continue
        start=.1 if b['group']=='Fig5' else .5
        for c in b['cases']:
            if c['Mode']!=2:c['properties']['ZeroInitialChannels']=True
            c['stimulus']=dict(frequency=1.,start=start,width=.001)
        b.update(frequency_hz=[32000],stop_s=start+.1,profile='C2')
        batches.append(b)
    assert sum(len(b['cases']) for b in batches)==36
    description.write_text(json.dumps(dict(batches=batches,repeat=2,units='Time in seconds, dimensionless potential.',
        source='Paper2022, masks of CSNM Compartment and original IaF block. Values from Parameter-Mapping.csv unless overridden.',
        method='Both ionic contributions start at zero on every compartment. Native sequential Euler and independent reference RK4. IaF unchanged.',
        measurement='First 100 ms after measured edge. Retain all pre-input events. Time tags at end of step.'),indent=2)+'\n',encoding='utf8')
def run(base):
    dest.mkdir(exist_ok=True,parents=True)
    specdata=json.loads(description.read_text())
    repeat=[]
    for b in specdata['batches']:
        group=b['group'];hz,=b['frequency_hz']
        start=b['cases'][0]['stimulus']['start']
        steps=round(hz*b['stop_s'])
        for trial in [1,2]:
            d=base/group/str(trial)
            marker=d/'done.json'
            if not d.exists():
                assemble(d,group,hz,b['cases'],'C2')
                for file in ['Model_00.xml','Parameters_00.xml']:
                    tree=read(d/file)
                    setp(tree.find('Model/Components/PGenerator'),Delay=round(hz*start)*(1000000//hz)*1e-6)
                    save(d/file,tree)
                capture(exe,d,steps)
            stimulus=load(d,'PGenerator.Output')
            t=(stimulus[:,0]+1)/hz
            onset,=events(t,stimulus[:,2])-1/hz
            assert len(t)==steps and abs(onset-start)<1.e-10 and sum(stimulus[:,2])==hz//1000
            info=dict(batch=b,sha256=hashlib.sha256(exe.read_bytes()).hexdigest())
            for c in b['cases']:
                uid=c['id']
                v=load(d,'N'+uid+'.LTZone.OutputPotential')[:,2]
                level=load(d,'N'+uid+'.LTZone.Output')[:,2]
                y=load(d,uid+'.Output')[:,2:5]
                x=np.column_stack([t,(t-onset)*1000,stimulus[:,2],v,level,y])
                assert np.isfinite(x).all()
                info[uid]=hashlib.sha256(x.tobytes()).hexdigest()
                repeat.append([group,uid,hz,trial,info[uid]])
                if trial==2:continue
                with (dest/f'{group}-{uid}-{hz}.csv.gz').open('wb') as fh:
                    with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                        np.savetxt(z,x,fmt='%.17g',delimiter=',',header='end_s,relative_end_ms,input,native_au,level,reference_au,event,offset_s',comments='')
            if marker.exists():assert info==json.loads(marker.read_text())
            else:marker.write_text(json.dumps(info))
            if trial==1:first=info
            else:assert first==info
        print(group,flush=True)
    table('Results/ZeroStart/Repeat','group case Hz trial sha256_numeric',repeat)
if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve())
