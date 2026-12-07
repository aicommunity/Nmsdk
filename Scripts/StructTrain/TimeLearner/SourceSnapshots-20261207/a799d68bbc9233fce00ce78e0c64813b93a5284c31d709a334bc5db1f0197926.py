from pathlib import Path
import json,subprocess
base=Path('C:/Projects/TimeLearnerWorker')
out={'jobs':{},'sources':[]}
for name in ('windows-elder-native-baseline8-a1','windows-elder-fixed-threshold8-a1','windows-elder-frozen-heldout4-a1'):
    folder=base/'jobs'/name
    if folder.exists():
        out['jobs'][name]={'entries':[p.name for p in folder.iterdir()],
            'native_files':[{'name':p.name,'bytes':p.stat().st_size} for p in (folder/'native').iterdir() if p.is_file()] if (folder/'native').is_dir() else []}
        for leaf in ('result.json','terminal.json','metrics.json'):
            p=folder/leaf
            if p.is_file() and p.stat().st_size<10000:out['jobs'][name][leaf]=json.loads(p.read_bytes())
for p in base.glob('source*'):
    if p.is_dir() and (p/'.git').exists():
        out['sources'].append({'name':p.name,'head':subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()})
print(json.dumps(out))
