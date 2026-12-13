"""Compile original branch tests with one header under study at a time."""
from pathlib import Path
import subprocess as sp
import sys
from history import lab

base=Path('.lab/vec-audit')
file='Core/Math/MUIOStream.h'
revisions={'before':'0a1c1d05a1b12de20feabf54a25712e210865791',
           'parallel':'b34223ef113ca60a817589995205de06af77543a',
           'current':'35c7ff975396cc925d923d143cd24843ac4db84b'}
nmsdk='a654b81d106e73f509a36689d20ec186c455552a'
def get(repo,ref):
    return sp.check_output(['git','--no-lazy-fetch','-C',str(repo),'show',ref])
def test(name):
    data=get(lab/'Nmsdk.git',nmsdk+':Tests/Unit/Math/Test_'+name+'.cpp')
    return data.decode().replace('"../../../Rdk/Deploy/Include/rdk.h"','<rdk.h>')
def prepare(candidate):
    base.mkdir(exist_ok=True,parents=True)
    (base/'matrix.cpp').write_bytes(test('MDMatrixResize').encode())
    extra=Path(__file__).with_name('VectorStreamTest.cpp').read_text(encoding='utf-8')
    for key in [*revisions,'final']:
        if key=='final':
            data=(base/'candidate.h' if candidate else Path('Rdk')/file).read_bytes()
        else:
            data=get('Rdk' if key=='current' else lab/'Rdk.git',revisions[key]+':'+file)
        (base/(key+'.h')).write_bytes(data)
        # Rdk is linked normally. Replace only this header for this translation unit.
        prefix='#define MUIOStreamH\n#include <rdk.h>\n#undef MUIOStreamH\n#include "'+key+'.h"\n'
        if key=='final' and not candidate:prefix=''
        if key!='final':prefix+='#define VECTOR_THREE_ONLY\n'
        text=prefix+test('MVectorStream')+'\n'+extra
        (base/(key+'.cpp')).write_bytes(text.encode())

if __name__=='__main__':prepare('--candidate' in sys.argv)
