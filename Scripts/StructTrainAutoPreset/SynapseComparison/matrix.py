"""Materialize paired native configurations. Run at repository root."""
from pathlib import Path
import sys,shutil,csv,json,xml.etree.ElementTree as ET
sys.path.insert(1,str(Path(__file__).resolve().parents[1]/'Validation'))
from run_matrix import work,dest,keys,run,ThreadPoolExecutor,sha
from metrics import graphs,shape,identical,peaks,trace
out=Path('Reports/StructTrainAutoPreset/SynapseComparison')
base=dest.parent/'SynapseComparison'
old=out.parent/'Validation/III'
unit=json.loads((old/'results.json').read_text())[0]['unit_amp']
with (out/'recommendations.csv').open(encoding='utf-8-sig') as f: rec=list(csv.DictReader(f))
labels={'Equal':86000000,'Mixed':1000000000}
def parameters(l,k,m):
    r=[a for a in rec if a['scheme']==l and a['key']==k]
    assert len(r)==5
    return [[int(a[field]) for a in r] if m!='A' else [1]*5 for field in ['D','S']]
def generate():
    for l,res in labels.items():
        for k in keys:
            for m in 'ABC':
                p=base/l/k/m
                p.mkdir(parents=True,exist_ok=True)
                src=dest/k/('B' if m=='B' else 'A')
                for file in ('Interface.xml','project.ini'):shutil.copyfile(src/file,p/file)
                d,s=parameters(l,k,m)
                for file in ('Parameters_00.xml','Model_00.xml'):
                    xml=ET.parse(src/file)
                    t=xml.find('.//Subject/Parameters')
                    t.find('UseAutoPreset').text='0'
                    t.find('SynapseResistanceStep').text=str(res)
                    if m!='A':
                        t.find('DendriteLength').text=' '.join(map(str,d))
                        t.find('NumSynapse').text=' '.join(map(str,s))
                        t.find('InitialSomaPotential').text=' '.join(map(str,[unit]*4+[0]))
                    xml.write(p/file,encoding='utf-8')
                if m=='A' and l=='Mixed':
                    for f in p.iterdir():
                        if f.suffix in ('.xml','.ini'):assert sha(f)==sha(src/f.name)
    runtime=work/'III/runtime'
    for l in labels:
        folder=work/('Syn'+l)/'runtime'
        if not folder.exists():shutil.copytree(runtime,folder)
        for exe in ['NeuroModelerConsole.exe','APValidation.exe']:
            assert sha(folder/exe)==json.loads((old/'version.json').read_text())['files'][exe]
def folder(l,k,m,r):
    return work/('Syn'+l)/f'{k}-{m}-{r}'
def check(l,k,m,r):
    p=folder(l,k,m,r)
    g=graphs(p)
    d,s=parameters(l,k,m)
    assert shape(g[0])==dict(D=d,S=s),(p,shape(g[0]),s)
    for graph in g.values():
        for x in graph:
            assert x[5:7]==[1e7,1e-9]
            if x[1]==x[2]:
                assert x[9::2]==[86e6]+[labels[l]]*(int(x[3])-1),(p,x[:15])
                assert all(w==1 for w in x[10::2])
    if m=='B':assert g[0]==g[1]==g[2] and not trace(p)
    if 2 in g:assert g[1]==g[2]
    return g
def job(args):
    l,k,m,r=args
    src=base/l/k/m
    record=run('Syn'+l,k,m,r,source=src)
    g=check(l,k,m,r)
    if r==1:
        stop=record['events'][1].split(',')
        end=round(float(stop[1])+.668,5) if stop[0]=='stop' else 100
        native=run('Syn'+l,k,m,r,True,end,source=src)
        assert identical(native['graph'],g[1]) and (native['need']=='0')==(2 in g),(l,k,m)
if __name__=='__main__':
    generate()
    jobs=[(l,k,m,r) for r in range(1,4) for k in keys for l,m in [('Equal','A'),('Equal','B'),('Equal','C'),('Mixed','B'),('Mixed','C')]]
    if sys.argv[1]=='pilot':jobs=jobs[:5]
    with ThreadPoolExecutor(int(sys.argv[2])) as pool:
        for _ in pool.map(job,jobs):pass
