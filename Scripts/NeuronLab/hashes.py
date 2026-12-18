from pathlib import Path
import hashlib
root=Path(__file__).resolve().parents[2]
docs=root/'Docs/GUI/NeuronLab'
items=[]
for folder in [docs,root/'Bin/Configs/NeuronLab',root/'Bin/Configs/SpikeSamples/NM-Neurons']:
    for f in folder.rglob('*'):
        if f.is_file() and f.name!='SHA256SUMS' and f.suffix.lower() in ('.md','.csv','.json','.zip','.png','.dat','.ini','.xml','.rtf'):
            items.append(f)
with (docs/'SHA256SUMS').open('w',encoding='utf-8',newline='\n') as out:
    for f in sorted(items):
        out.write(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(root).as_posix()+'\n')
print(len(items))
