"""Verify the integration-grid generator on unscaled delays and window lengths."""
from campaign import read,root,exe,table,Path,np,sys,csv,setp,json
import n01_nonlinear as n01
from inertia import checksum,run
from midpoint import store_pair

out=n01.out/'GeneratorGrid'

def prepare(d,b,hz):
    n01.prepare(d,b,hz,align=False)
    m=read(d/'Model_00.xml')
    source=m.find('Model/Components/PGenerator')
    stim=b['cases'][0]['stimulus']
    source.set('Class','NPulseGeneratorGrid')
    if stim['pattern_s']:
        assert float(source.findtext('Parameters/PatternDuration'))==stim['pattern_s']
        source=m.find('Model/Components/StartPattern')
        source.set('Class','NPulseGeneratorGrid')
    setp(source,Delay=stim['start'])
    store_pair(m,d)

def compare(archive=False):
    with (out/'Repeat.csv').open(encoding='utf-8-sig') as file:repeats=list(csv.DictReader(file))
    checks=[]
    for b in json.loads(n01.protocol.read_text())['batches']:
        for c in b['cases']:
            for hz in b['hz']:
                key=f"{b['group']}-{c['id']}-{hz}.npz"
                match=[r['numeric_sha256'] for r in repeats if (r['group'],r['cell'],r['Hz'])==(b['group'],c['id'],str(hz))]
                with np.load(n01.out/key) as old:
                    assert match==[checksum(old)]*2
                    columns=set(old)
                # The distributed archive stores one copy of identical traces.
                # A fresh experiment must always read its own captured output.
                with np.load((n01.out if archive else out)/key) as new:
                    assert match==[checksum(new)]*2
                    assert columns==set(new)
                    fronts=np.flatnonzero(np.diff(new['input'],prepend=0)>0)
                    pulse=c['stimulus']
                    checks.append([b['group'],c['id'],hz,pulse['start'],pulse['pattern_s'],
                                   fronts[0]/hz,fronts[-1]/hz,len(fronts),len(new.files),checksum(new)])
    assert len(checks)==24 and len(repeats)==48
    table('Results/N01-Nonlinear/GeneratorGrid/Comparison',
          'group cell Hz delay_s duration_s first_front_s last_front_s pulses arrays aligned_sha256',checks)
    print('Verified repeat hashes' if archive else 'Identical arrays, compared twice',sum(r[-2] for r in checks),flush=True)

def cycles(folder):
    from native import execute
    from hashlib import sha256
    batch,=[b for b in json.loads(n01.protocol.read_text())['batches'] if b['group']=='PresynapticInhibition']
    prepare(folder,batch,32000)
    def inspect(name):
        model=read(folder/name)
        result=[]
        for tag,props in [('StartPattern',{'Delay':.04,'Frequency':.05}),
                          ('PGenerator',{'Delay':0.,'UsePatternOutput':1,'PatternDuration':.5,'PatternFrequency':20.})]:
            node=model.find('Model/Components/'+tag)
            assert node.get('Class')=='NPulseGeneratorGrid',(node.tag,node.get('Class'))
            for field,value in props.items():
                sample=float(node.findtext('Parameters/'+field))
                assert sample==value,(node.tag,field,sample)
                result.append(sample)
        return result
    records=[]
    sha=sha256(exe.read_bytes()).hexdigest()
    for i in range(4):
        if i:execute(exe,folder,['-s','-t','0.001','-S','-x'],folder/f'run{i}.log')
        for file in ['Model_00.xml','Parameters_00.xml']:
            records.append([i,file,*inspect(file),sha])
    table('Results/N01-Nonlinear/GeneratorGrid/SaveCycles',
          'cycle file delay_s trigger_Hz source_delay_s pattern duration_s frequency_Hz console_sha256',records)

if __name__=='__main__':
    if sys.argv[1]=='cycles':
        cycles(Path(sys.argv[2]).resolve())
        sys.exit(0)
    if sys.argv[1]=='verify':
        compare(archive=True)
        sys.exit(0)
    if sys.argv[1]!='compare':
        run(Path(sys.argv[1]).resolve(),n01.protocol,out,prepare,n01.traces)
    compare()
