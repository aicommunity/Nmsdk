"""Compare the time argument handlers as written, independently of opening a project."""
from parallel_parents import read, write, blobs, git, lab, zero, sp, Counter
from pathlib import Path
import os, re, hashlib, sys

path = 'App/NeuroModelerConsole/main.cpp'
versions = {'base':'939a35b4ad','parallel':'c7d2b19b26','current':'ce6b28feb2','selected':''}


def history():
    records = [r for r in read('File-History') if r['repository']=='Nmsdk' and r['path']==path]
    objects = blobs(lab/'Nmsdk.git',[r[k] for r in records for k in ('old_blob','new_blob')])
    output = []
    for h,lines in objects.items():
        if h==zero: continue
        active = re.sub(rb'/\*.*?\*/|//[^\n]*',b'',b'\n'.join(lines),flags=re.S)
        if b'parser.value(calcTimeOption).toDouble(&ok)' in active:
            assert b'if(ok && parsed > 0.0)' in active
            kind='Qt'
        elif b'std::stod(ctime_value.value())' in active:
            kind='stod'
        else:
            assert not re.search(rb'ctime|calc-time|[Cc]alc[Tt]ime',active)
            kind='absent'
        output.append([h,kind,*[' '.join(sorted({r['sha'] for r in records if r[k]==h})) for k in ('old_blob','new_blob')]])
    assert Counter(r[1] for r in output)=={'Qt':36,'stod':2,'absent':5}
    write('Console-Duration-History','blob handler before_commits after_commits',output)


head = r'''
#include <QCommandLineParser>
#include <QCoreApplication>
#include <optional>
#include <iostream>
#include <iomanip>
#include <string>
#include "Rdk/Core/Utilities/USupport.h"
int main(int argc, char **argv){
 QCoreApplication app(argc,argv);
 if(argc!=2) return 3;
'''
modern = r'''
 QCommandLineParser parser;
 QCommandLineOption calcTimeOption(QStringList()<<"t"<<"calc-time","interval","seconds");
 parser.addOption(calcTimeOption);
 if(!parser.parse(QStringList()<<"app"<<"-t"<<QString::fromUtf8(argv[1])))return 3;
'''
legacy = r'''
 struct Parser {
  std::string input;
  std::optional<std::string> GetValue(const char*) const {return input;}
 } parser{argv[1]};
'''


def compare(qt):
    data = [('dot','0.01'),('comma','0,01'),('exponent','1e-2'),('positive','+1,0e-2'),
            ('space',' 0.01 '), ('negative','-1'),('zero','0'),('empty',''),('unit','0.01s'),
            ('nan','nan'),('inf','inf'),('overflow','1e999'),('underflow','1e-999'),
            ('mix','0,0.1'),('two','1 2'),('sign','++1'),('incomplete','0.01e')]
    results=[]
    for label,revision in versions.items():
        folder = lab/'duration-four'/label
        folder.mkdir(parents=True,exist_ok=True)
        s = git(lab/'Nmsdk.git' if label=='parallel' else '.', 'show',revision+':'+path) if revision else Path(path).read_text(encoding='utf-8')
        if label=='parallel':
            start=s.index('double calc_time_interval = 0.0;')
            source=head+legacy+s[start:s.index('// Loading configuration',start)]
            field='calc_time_interval'
        else:
            start=s.index('double cliCalcTimeSec = 0.0;')
            source=head+modern+s[start:s.index('RDK::UAppCore<',start)]
            field='cliCalcTimeSec'
        source+='std::cout << std::setprecision(17) << '+field+';return 0;}\n'
        (folder/'test.cpp').write_bytes(source.encode())
        sp.run(['cl','/nologo','/MD','/EHsc','/utf-8','/std:c++17','/DQT_CORE_LIB','/DQT_NO_DEBUG',
                '/I'+str(Path.cwd()),'/I'+str(qt/'include'),'/I'+str(qt/'include/QtCore'),'test.cpp',str(qt/'lib/Qt5Core.lib')],cwd=folder,check=True)
        for i,(name,token) in enumerate(data):
            proc=sp.run([folder/'test.exe',token],capture_output=True,timeout=10,
                        env=dict(os.environ,PATH=str(qt/'bin')+os.pathsep+os.environ['PATH']))
            assert proc.returncode in (0,2,9000004), (name,proc.returncode)
            val=proc.stdout.decode().strip()
            ok=(proc.returncode==0 and float(val)==.01) if i<5 else proc.returncode!=0
            results.append([label,revision or 'working',name,token,proc.returncode,val,ok,hashlib.sha256(source.encode()).hexdigest()])
            if label=='selected':assert ok,name
    write('Console-Duration-Four','version revision case token code value pass harness_sha256',results)
    print(Counter(r[0] for r in results if r[6]))


if __name__=='__main__':
    history()
    compare(Path(sys.argv[1]).resolve())
