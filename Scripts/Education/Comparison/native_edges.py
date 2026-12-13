"""Onset/offset transport in real PulseLib synapses. Sequential UNet runs."""
from recurrent_frame import prepare,read,late,protocol,table,json,np,Path,exe,capture,digest,checksum,sys,setp
from native import execute,xml
from coupled_cells import cases,assess,cells,out,label,read_rows
from open_response import stats
from frame_results import signal,write_spikes
folder=out/'NativeEdges'
directory=label+'/NativeEdges'
profiles=['control','forward','both','mean']

def prepare_case(d,b,hz,profile):
    prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components');links=tree.find('Model/Links')
    def connect(source,target,branch,synapse):
        part=comp.find('N'+target+'/Components/'+branch)
        setp(part,SynapseClassName='NPulseSynapseEdges')
        for s in part.find('Components'):
            if s.tag.startswith(('ExcSynapse','InhSynapse')):
                s.set('Class','NPulseSynapseEdges')
                setp(s,UseMeanConductance=profile=='mean')
        if profile=='control' or (target=='Motor' and profile=='forward'):return
        src='N'+source+'.LTZone';dst='N'+target+'.'+branch+'.'+synapse
        outputs=[e for e in links if e.find('Item').text==src]
        def output(which):
            q,=[e for e in outputs if e.find('Item').get('Name')==which]
            return q
        assert any(c.text==dst and c.get('Name')=='Input' for c in output('Output').findall('Connector'))
        xml.SubElement(output('SwitchOffset'),'Connector',Type='ULinkSide',Name='InputSwitchOffset',Index='-1').text=dst
    connect('Motor','Renshaw','Soma1','ExcSynapse1')
    if b['return_ksi']:connect('Renshaw','Motor','Dendrite1_3','InhSynapse1')
    late.midpoint.store_pair(tree,d)

def run(base,previous,quick):
    programs=[];results=[];events=[]
    version=digest(exe)
    for b,name,hz,key,matlab in cases():
        if name not in ['Y2021T350K0','Y2021T200K2','Y2015T200K1']:continue
        if quick and (hz!=8000 or name!='Y2021T200K2'):continue
        n=hz
        for profile in profiles:
            if not b['return_ksi'] and profile=='both':continue
            for rep in [1,2]:
                d=base/name/f'{hz}-{profile}-{rep}'
                marker=d/'done.json'
                if marker.exists():
                    assert json.loads(marker.read_text())==[version,digest(d/'trace.tsv'),digest(d/'signals.npz')]
                    with np.load(d/'signals.npz') as data:raw=dict(data)
                else:
                    if d.exists():raise FileExistsError(d)
                    prepare_case(d,b,hz,profile)
                    raw=capture(exe,d,n,in_memory=True)
                    np.savez_compressed(d/'signals.npz',**raw)
                    marker.write_text(json.dumps([version,digest(d/'trace.tsv'),digest(d/'signals.npz')]))
                with np.load(previous/name/f'{hz}.npz') as prev:
                    assert set(raw)==set(prev)
                    changed=[k for k in raw if not np.array_equal(prev[k][:n],raw[k])]
                    assert not changed if profile=='control' else changed and all(k.startswith(('NMotor.','NRenshaw.')) for k in changed)
                    if not b['return_ksi']:assert not any(k.startswith('NMotor.') for k in changed)
                stamp=[checksum(raw),digest(d/'trace.tsv'),digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')]
                if rep==1:first=stamp
                else:assert first==stamp
                programs.append([name,hz,profile,rep,len(changed),*stamp,version])
                if rep==2:continue
                for cell,port in zip(cells,['Size3 Cell','Simple Cell']):
                    prefix='N'+cell+'.LTZone.'
                    levels=raw[prefix+'Output'][:,0]
                    a,z=raw[prefix+'SwitchOffset'].T
                    assert np.array_equal(np.diff(levels,prepend=0.),(a>=0).astype(int)-(z>=0).astype(int))
                    def timing(x):return np.flatnonzero(x>=0)/hz+x[x>=0]
                    on,off=timing(a),timing(z)
                    assert len(off)<=len(on)<=len(off)+1
                    for i,t in enumerate(on):events.append([name,hz,cell,profile,i+1,t,off[i] if i<len(off) else ''])
                    sim=matlab[port+('1' if b['return_ksi']==1 else '')][0]
                    results.append([name,hz,profile,cell,*assess(sim,on,.15,1.)])
            print(name,hz,profile,len(changed),flush=True)
    if quick:return
    assert len(programs)==44 and len(results)==44
    table(directory+'/Repeat','group Hz mode repeat changed numeric_sha256 trace_sha256 model_sha256 parameters_sha256 exe_sha256',programs)
    table(directory+'/Comparison','group Hz mode cell '+stats,results)
    write_spikes(events,folder/'Spikes.csv.gz')

if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),'--quick' in sys.argv)
