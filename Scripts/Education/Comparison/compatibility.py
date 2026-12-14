"""Replay the unmodified nine project families in private folders and the typed C5 series."""
from campaign import *
import shutil
def legacy(base):
    records=[]
    for group,cs in groups.items():
        d=base/'legacy-final'/group
        if not (d/'verified').exists():
            d.mkdir(exist_ok=True,parents=True)
            for f in (samples/'Article2022'/group).iterdir():
                if f.name in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:shutil.copyfile(f,d/f.name)
            import re
            hz=int(re.search(rb'<GlobalTimeStep>([0-9]+)</GlobalTimeStep>',(d/'project.ini').read_bytes())[1])
            assert hz==8000
            execute(exe,d,['-s','-t','0.4' if group=='Fig5' else '0.2','-x'],d/'run.log')
        for c in cs:
            actual=load(d,c[0]+'.Output')
            grid=load(base/group/'8000-1',c[0]+'.Output')
            assert len(actual)==len(grid)
            records.append([group,c[0],len(grid),np.max(abs(actual[:,2]-grid[:,2])),np.count_nonzero(actual[:,3]!=grid[:,3]),np.array_equal(actual,grid)])
        (d/'verified').write_text('complete')
        print(group,records[-1],flush=True)
    table('Results/Legacy','family id rows max_potential_error_au event_mismatches identical',records)
def extra(base):
    run(base,['Factory','FactoryBio2','N02Mask','N03Mask'])
def grid(base):
    selected=['Grid_'+name for name in groups]
    run(base,selected)
def verify_grid(base):
    dest=[]
    for b in json.loads(spec.read_text())['batches']:
        if b['profile']!='C5-grid':continue
        for hz in b['frequency_hz']:
            d=base/b['group']/f'{hz}-1'
            actual=read(d/'Model_00.xml')
            nodes=actual.findall('.//ExcChannel')
            assert nodes and all(n.get('Class') in ('NPulseChannelGrid','NPulseChannelIaFGrid') for n in nodes)
            for c in b['cases']:
                key=c['id']
                for which,tag in [('N'+key,'native'),(key,'reference')]:
                    obj=actual.find('Model/Components/'+which)
                    for e in obj.iter():
                        if e.tag in {'IntegrationMethod','LocateEvents','InitialContribution','UpstreamSegment','RestContribution','Threshold','ThresholdOff','PulseAmplitude','Resistance','Capacity','FeedbackGain','SecretionTC','DissociationTC','SpikeThreshold','IaFCm','Cm','TauM','IaFTauM','UseAveragePotential','Mode','Ns','Nd','Nsyn'}:
                            dest.append([b['group'],key,hz,tag,actual.getroottree().getpath(e),e.text])
    table('Parameters/Applied-Grid','group case Hz source path saved',dest)
    print(len(dest))
if __name__=='__main__':globals()[sys.argv[1]](Path(sys.argv[2]).resolve())
