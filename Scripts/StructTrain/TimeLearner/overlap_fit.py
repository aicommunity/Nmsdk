"""D381. Only the isolated contact measurement changes, never the training panel."""
from pathlib import Path
import tempfile
import shutil
import subprocess
import sys
import json

root=Path(sys.argv[1])
j=json.loads((root/'D-RC/D-RC-train.json').read_bytes())
assert j['train'] and not j['inputs'] and not j['model']
data=' '.join(map(str,j['target']))+'\n'
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    for f in (root/'fit').glob('*.h'):shutil.copyfile(f,dest/f.name)
    h=dest/'AutonomousShortPacket.h'
    code=h.read_text()
    i=code.index('    auto single=response(b,src,true);',code.index('inline Design initial('))
    k=code.index('    b.length=b.site+1;',i)
    # While measuring the middle contact, never add a fourth source term.
    code=code[:i]+'''    auto prefix=t;
    prefix[3]=int(src.size())+1;
    const auto isolatedInput=transmitter(prefix,int(src.size()));
'''+code[i:k].replace('b,src,','b,isolatedInput,')+code[k:]
    # Initial reference, distal response and the fitting panel retain the full input.
    old='    Design base=initial(t,src,recover);'
    assert code.count(old)==1
    code=code.replace('    const auto src=transmitter(t,1400);\n'+old,
        '''    Design base=initial(t,transmitter(t,1400),recover);
    auto prefix=t;
    prefix[3]=1401;
    const auto src=transmitter(prefix,1400);''')
    assert old not in code and 'const auto drive=response(b,src,false,true);' in code
    h.write_text(code)
    exe=dest/'check'
    subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-I',td,
                    root/'development/overlap_fit.cpp','-o',exe],check=True)
    subprocess.run([exe],input=data,check=True,timeout=300,text=True)
