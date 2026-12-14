"""Build the same four-coordinate stream probe against four pinned Rdk headers."""
from pathlib import Path
import subprocess as sp
import csv
import hashlib
import sys
import os
import re

base = Path(sys.argv[1]).resolve()
base.mkdir()
docs = Path('Docs/Audit/Branch-History')
with (docs/'Alternative-Sources.csv').open(encoding='utf-8-sig') as f:
    record, = [r for r in csv.DictReader(f) if r['commit']=='b34223ef11']
probe = r'''
#define MUIOStreamH
#include <rdk.h>
#undef MUIOStreamH
#include "candidate.h"
#include <sstream>
#include <iomanip>
#include <limits>
#include <locale>
struct Comma : std::numpunct<char> {
    char do_decimal_point() const override { return ','; }
};
int main(){
    using V=RDK::MVector<double,4>;
    V source, out(-9.);
    source(0)=1./3.; source(1)=1e-9; source(2)=-.07; source(3)=1e120;
    std::stringstream s;
    const std::locale locale(std::locale::classic(),new Comma);
    s.imbue(locale);
    s<<std::setprecision(std::numeric_limits<double>::max_digits10)<<source<<" tail";
    s>>out;
    if(s.fail() || s.peek()!=' ' || s.getloc()!=locale) return 1;
    for(int i=0;i<4;i++) if(out(i)!=source(i)) return 2;
    for(auto text: {"{1,2,3,4e999}", "{1,2,3,4x}", "{1,2,3}", "{1,2,3,4,5}"}) {
        V old(-9.);
        std::istringstream input(text);
        input.imbue(locale);
        input.exceptions(std::ios_base::failbit);
        try { input>>old; return 3; } catch(const std::ios_base::failure&) {}
        if(input.getloc()!=locale) return 4;
        for(int i=0;i<4;i++) if(old(i)!=-9.) return 5;
    }
    return 0;
}
'''
includes = next(line.split(' = ',1)[1] for line in Path('.lab/b/build.ninja').read_text(encoding='utf8').splitlines()
                if line.startswith('  INCLUDES = ') and 'rdk.static.qt_autogen' in line)
opts = '/nologo /EHsc /std:c++20 /utf-8 /bigobj /MD /DNOMINMAX /DRDK_USE_GLOG /DGLOG_USE_GLOG_EXPORT /DGLOG_USE_GFLAGS /DGFLAGS_IS_A_DLL=1 /DGLOG_NO_ABBREVIATED_SEVERITIES /DRDK_QT /DRDK_LIB_TYPE= /DRDK_CALL= /DQT_NO_DEBUG '
opts += includes + ' /I"'+str(Path('Rdk/Core/Math').resolve())+'"'
ninja = Path('.lab/b/build.ninja').read_text(encoding='utf8').splitlines()
libraries = min((l for l in ninja if l.startswith('  LINK_LIBRARIES = ') and 'rdk.static.qt.lib' in l),key=len)
deps = [p for p in libraries.split('rdk.static.qt.lib',1)[1].split() if not p.startswith('lib\\')]
opts += ' ' + ' '.join(deps)
runtime = [str(Path(p).parent.parent / 'bin') for p in deps if Path(p).is_absolute()]
os.environ['PATH'] = os.pathsep.join(dict.fromkeys(runtime)) + os.pathsep + os.environ['PATH']
rows = []
for state in ('before','alternative','first_fix','reviewed'):
    d = base/state
    d.mkdir()
    blob = record[state+'_blob']
    repo = '.lab/history/Rdk.git' if state=='alternative' else 'Rdk'
    header = sp.check_output(['git','-C',repo,'cat-file','blob',blob])
    (d/'candidate.h').write_bytes(header)
    (d/'probe.cpp').write_bytes(probe.encode())
    (d/'compile.rsp').write_text(opts+' "'+str(Path('.lab/b/lib/Release/rdk.static.qt.lib').resolve())+'" probe.cpp /Fe:probe.exe', encoding='utf8')
    result = sp.run(['cl','@compile.rsp'],cwd=d,stdout=sp.PIPE,stderr=sp.STDOUT)
    (d/'build.log').write_bytes(result.stdout)
    errors = sorted(set(re.findall(r'\b(?:C|LNK)\d{4}\b',result.stdout.decode('ascii','ignore'))))
    code = sp.run([str(d/'probe.exe')],cwd=d).returncode if not result.returncode else None
    if state == 'reviewed':
        assert code == 0
    else:
        assert errors == ['C2039'] and b'Data1D' in result.stdout and b'MVector<double,4>' in result.stdout
    rows.append([state,blob,hashlib.sha256(probe.encode()).hexdigest(),result.returncode,' '.join(errors),code])
    print(state,result.returncode,errors,code,flush=True)

with (docs/'Vector-Four.csv').open('w',encoding='utf8',newline='') as f:
    writer = csv.writer(f,lineterminator='\n')
    writer.writerow('state header_blob probe_sha256 compiler_exit errors test_exit'.split())
    writer.writerows(rows)
