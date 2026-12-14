"""Compare the sole archived interval conversion with the new implementation (MSVC developer shell)."""
from parallel_parents import lab,git,write,sp
from pathlib import Path
import csv,os,sys

source='Tests/Integration/Libraries/PulseLibIntervalTuner.cpp'
repo=lab/'Nmsdk.git'
oid='fbfc0ed3caa4ff3cca748deebe86e873ce8fcfab'
def main(folder):
    folder=folder.resolve()
    folder.mkdir(parents=True)
    lines=git(repo,'log','--all','--reflog','--raw','-m','--full-history','--no-abbrev','--format=%H','--',source)
    history=[x.split() for x in lines.splitlines() if x.startswith(':')]
    assert {h for x in history for h in x[2:4]}-{'0'*40}=={oid}
    old=git(repo,'cat-file','blob',oid)
    old=old[old.index('std::string ScaleValueInRow'):old.index('bool ApplyScaleToConfig')]
    cpp=folder/'scale.cpp'
    cpp.write_text('#include "IntervalScale.h"\n#include <sstream>\n#include <iostream>\n'+old+r'''
int main() {
    for (const char* text : {"0.01", "0,125", "1.25e-13", "1.2345678901234567", "12tail", "1e308", "nan", "1e309"}) {
        const auto previous=ScaleValueInRow(text,2.);
        QByteArray next="unchanged";
        bool ok=IntervalTuner::scaleMatrix(text,1,1,2.,next);
        std::cout << text << '\t' << previous << '\t' << ok << '\t' << next.constData() << '\n';
    }
}''',encoding='utf-8')
    qt=Path('.lab/qt').resolve()
    exe=folder/'scale.exe'
    sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++20','/MD','/I'+str(Path(source).resolve().parent),
            '/I'+str(qt/'include'),'/I'+str(qt/'include/QtCore'),str(cpp),str(qt/'lib/Qt5Core.lib'),
            '/Fe:'+str(exe)],cwd=folder,check=True)
    data=sp.check_output([str(exe)],cwd=folder,env={**os.environ,'PATH':str(qt/'bin')+os.pathsep+os.environ['PATH']})
    results=[]
    for token,before,ok,after in csv.reader(data.decode().splitlines(),delimiter='\t'):
        valid=token in ('0.01','0,125','1.25e-13','1.2345678901234567')
        assert valid==(ok=='1')
        if valid:
            expected=2*float(token.replace(',','.'))
            assert float(after)==expected
            passed=float(before)==expected
        else:
            assert after=='unchanged'
            passed=before==token
        results.append([oid,token,2,before,passed,ok,after])
    assert len(results)==8
    write('Secondary-Interval-Comparison','blob input scale before preserved_or_correct accepted after',results)
    print([(r[1],r[3],r[-1]) for r in results])
if __name__=='__main__':main(Path(sys.argv[1]))
