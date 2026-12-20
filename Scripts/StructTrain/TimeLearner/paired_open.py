"""Print the number of construction steps without changing the branch routine."""
import json
import subprocess
import tempfile
import shutil
from pathlib import Path
lines=[]
for name in ('C20','C26'):
    j=json.loads(Path(name+'/D-S/D-S-train.json').read_bytes())
    assert j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16
    lines.append(name)
    for row in [j['target'],*j['calibration']]:
        lines.append(' '.join(map(str,row)))
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    root=Path('C27')
    for f in (root/'fit').glob('*.h'):shutil.copyfile(f,dest/f.name)
    h=dest/'AutonomousShortPacket.h'
    code=h.read_text()
    i=code.index('inline Branch balanceInnerContacts(')
    k=code.index('        auto b=make(x);',i)
    h.write_text(code[:k]+'        std::cout<<"pass "<<pass+1<<"\\n";\n'+code[k:])
    exe=dest/'paired'
    subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-I',td,
                    root/'development/paired_open.cpp','-o',exe],check=True)
    subprocess.run([exe],input='\n'.join(lines)+'\n',text=True,timeout=390,check=True)
