"""Read pinned local snapshots. Do not fetch historical objects implicitly."""
from pathlib import Path
import json,subprocess,re,collections
output=Path('Reports/StructTrainAutoPreset/SynapseComparison/history.json')
def git(repo,*args):
    return subprocess.check_output(['git','-C',repo,'--no-lazy-fetch',*args]).decode('utf-8-sig',errors='replace')
pulse='Libraries/Nmsdk-PulseLib'
fr='b18793c016d2ac53e9f13a4024d312506810598c'
root='d48c9f9f85395aad2ee3dbcb97230d92c23d8e49'
report='Reports/StructTrainClassic/TrainingReproducibility-20261123/training-assessment.json'
records=json.loads(git('.','show',root+':'+report))['records']
evidence=dict(root=root,report=report,pulse=fr,
    FR=[{k:a[k] for k in ('case','repeat','iterations','synapses','dendrites','directory')}
        for a in records if a['variant']['pulselib_sha']==fr],
    code=git(pulse,'grep','-n','-E',r'2e7\*4.3|Resistance = SynapseResistanceStep|SynapseResistanceStep = 1.0e9|Resistance=100000000;',fr,'--',
        'Core/NPulseLibrary.cpp','Core/NNeuronLearner.cpp','Core/NPulseSynapse.cpp').splitlines())
paths=['Configs/'+s+'/*Parameters*.xml' for s in ['StructTrainClassic','StructTrainAutoPreset','SpikeSamples/StructTrain']]
evidence.update(paths=paths,Bin={})
for rev in ['12b0e54c860685704357523480cff88535bc48e1','b8210b72c9b882bfa57754bc0dce3425273b2b7c','ac993d24943ea53ac5e652c2530428e362c93e95']:
    s=git('Bin','grep','-I','-h','-E','<SynapseResistanceStep ',rev,'--',*paths)
    counts=collections.Counter(re.findall(r'<SynapseResistanceStep [^>]*>([^<]*)<',s))
    assert sum(counts.values())==s.count('<SynapseResistanceStep ')
    evidence['Bin'][rev]=counts
# The previous C arm unintentionally changed the synaptic step too.
import sys,zipfile,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Validation'))
from metrics import keys
evidence['previous']={}
for label in ['I','II','III']:
    with zipfile.ZipFile(output.parent.parent/'Validation'/label/'observations.zip') as z:
        idx=json.loads(z.read('index.json'))
        for m in 'AC':
            observed=[]
            for key in keys:
                name=f'{key}-{m}-1/graph.csv'
                data=z.read(idx['duplicates'].get(name,name))
                assert hashlib.sha256(data).hexdigest()==idx['sha256'][name]
                for line in data.decode().splitlines():
                    row=list(map(float,line.split(',')))
                    if row[0]==1 and row[2]==row[3]:observed.append(row[10::2])
            assert len(observed)==65 and all(a and a[0]==86e6 for a in observed)
            evidence['previous'][label+m]=dict(
                resistance_ohm=sorted({x for a in observed for x in a}),
                multiple=sum(len(a)>1 for a in observed),
                all86_multiple=sum(len(a)>1 and all(x==86e6 for x in a) for a in observed))
print(evidence['previous'])
print(len(evidence['FR']),evidence['Bin'])
output.write_text(json.dumps(evidence,indent=2,ensure_ascii=False),encoding='utf8')
