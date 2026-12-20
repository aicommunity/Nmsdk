# D375. Record the rejected state immediately before the existing check.
# The compiled diagnostic uses the same tolerance and throws the same exception.
from pathlib import Path
import shutil
import sys
import subprocess
import tempfile

base=Path('C26')
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)
    for f in (base/'fit').glob('*.h'):shutil.copyfile(f,dest/f.name)
    h=dest/'PacketStability.h'
    code=h.read_text()
    anchor='    full.observe(response(q,transmitter(probe,Samples)),12);'
    assert code.count(anchor)==1
    trace=r'''
    const auto extra=response(q,transmitter(probe,Samples));
    std::cout<<"proposed "<<q.sharedResistance<<" "<<q.distal<<" "<<full.high<<" "<<full.low
             <<" "<<full.worst<<" "<<Stability::margin(full)<<" "<<extra[peak(extra)]<<"\n";
'''
    h.write_text('#include <iostream>\n'+code.replace(anchor,anchor+trace))
    exe=dest/'trace'
    subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-I',td,
                    base/'development/recovered_guard.cpp','-o',exe],check=True)
    data=subprocess.check_output([sys.executable,'-B',base/'development/recovered_guard.py'])
    result=subprocess.check_output([exe],input=data,timeout=240)
    check=[row for row in result.splitlines() if not row.startswith(b'proposed ')]
    assert check==(base/'development/recovered.txt').read_bytes().splitlines()
    sys.stdout.buffer.write(result)
