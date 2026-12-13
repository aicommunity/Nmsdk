"""Test the actual Qt completion timer from each revision with controlled channels and saves."""
from history import Path,lab,git,write,sp
import os,hashlib,sys

support=r'''
#include <QCoreApplication>
#include <QDebug>
#include <QTimer>
#include <algorithm>
#include <iostream>
#include <cassert>
namespace RDK {
struct Env {
 bool finished=false; double stop=0;
 void SetMaxCalcTime(double s){stop=s;}
 bool IsCalcFinished() const {return finished;}
} channels[2];
Env* GetEnvironmentLock(int i){assert(i>=0 && i<2); return &channels[i];}
}
QTimer *timer=nullptr;
void poll(){
 bool ok=QMetaObject::invokeMethod(timer,"timeout",Qt::DirectConnection);
 assert(ok);
}
struct App {
 struct Cfg {int NumChannels=2;} cfg;
 bool open=true,failure=false,nested=false,early=false; int saves=0;
 bool GetProjectOpenFlag() const{return open;}
 const Cfg& GetProjectConfig() const{return cfg;}
 bool SaveProject(){
   ++saves;
   if(!open || !RDK::channels[0].finished || !RDK::channels[1].finished)early=true;
   if(nested && saves==1)poll();
   return !failure;
 }
};
int main(int argc,char **argv){
 QCoreApplication app(argc,argv);
 assert(argc==2);
 int mask=std::stoi(argv[1]);
 const bool cliSaveProject=mask&1, cliExitAfterCalc=mask&2,iniExit=mask&4;
 struct Core {App application; double calcTimeIntervalSec=.0125; bool exitAfterCalcFlag=false;} AppCore;
 AppCore.exitAfterCalcFlag=iniExit||cliExitAfterCalc;
 AppCore.application.failure=mask&8;
 AppCore.application.nested=mask&16;
'''
tail=r'''
 for(auto &env:RDK::channels)assert(env.stop==AppCore.calcTimeIntervalSec);
 auto timers=app.findChildren<QTimer*>(QString(),Qt::FindDirectChildrenOnly);
 assert(timers.size()==int(cliSaveProject || AppCore.exitAfterCalcFlag));
 if(!timers.empty())timer=timers.front();
 bool premature=false;
 QTimer::singleShot(0,&app,[&](){
   if(timer){
     RDK::channels[0].finished=true;
     poll();
     premature=!timer->isActive();
     AppCore.application.open=false;
     RDK::channels[1].finished=true;
     poll();
     premature=premature || !timer->isActive();
     AppCore.application.open=true;
     poll();
     // Simulate two already dispatched signals after the first completion.
     poll();poll();
   }
   QTimer::singleShot(0,&app,[](){QCoreApplication::exit(42);});
 });
 const int result=app.exec();
 std::cout<<AppCore.application.saves<<" "<<result<<" "<<int(timer && timer->isActive())
          <<" "<<int(premature || AppCore.application.early)<<"\n";
}
'''

file='App/NeuroModelerConsole/main.cpp'
versions={'base':'939a35b4ad','parallel':'0dbfb27e07','current':'0e5ebcc000','selected':''}
def compile_all(qt):
    for name,sha in versions.items():
        folder=lab/'console-finish'/name
        folder.mkdir(parents=True,exist_ok=True)
        s=git(lab/'Nmsdk.git' if name=='parallel' else '.','show',sha+':'+file) if sha else Path(file).read_text(encoding='utf-8')
        start=s.index('auto configureAutomation = ')
        key='configureAutomation();'
        method=s[start:s.index(key,start)+len(key)]
        (folder/'monitor.cpp').write_text(support+method+tail,encoding='utf-8')
        sp.run(['cl','/nologo','/MD','/EHsc','/utf-8','/std:c++17','/DQT_CORE_LIB','/DQT_NO_DEBUG',
                '/I'+str(qt/'include'),'/I'+str(qt/'include/QtCore'),'monitor.cpp',str(qt/'lib/Qt5Core.lib')],cwd=folder,check=True)

def run(qt):
    results=[]
    for name,sha in versions.items():
        folder=lab/'console-finish'/name
        signature=hashlib.sha256((folder/'monitor.cpp').read_bytes()).hexdigest()
        count=0
        for code in range(32):
            save,cli,ini,failed,nested=[int(bool(code&(1<<i))) for i in range(5)]
            if not save and (failed or nested):continue
            p=sp.run([folder/'monitor.exe',str(code)],capture_output=True,check=True,timeout=10,
                     env=dict(os.environ,PATH=str(qt/'bin')+os.pathsep+os.environ['PATH']))
            saves,exit_code,active,early=map(int,p.stdout.split())
            expected=1 if failed else 0 if cli or ini else 42
            ok=saves==save and exit_code==expected and not active and not early
            results.append([name,sha or 'working',save,cli,ini,failed,nested,expected,exit_code,saves,active,early,ok,signature])
            count+=int(ok)
        print(name,count,'of 20')
        if name in ('selected','parallel'):assert count==20
    write('Console-Finish','version revision save exit_cli exit_ini save_failure nested expected_code observed_code saves active early pass harness_sha256',results)

if __name__=='__main__':
    qt=Path(sys.argv[2]).resolve()
    {'build':compile_all,'test':run}[sys.argv[1]](qt)
