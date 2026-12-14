"""Replay two model clocks on actual console monitors. Qt Core only."""
from console_finish import support, versions, file, Path, lab, git, write, sp, sys, os, hashlib

prefix = '#include <cmath>\n#include <vector>\ndouble clocks_[2]; double MModel_GetDoubleTime(int i){return clocks_[i];}\n'
prefix += support.replace('NumChannels=2;', 'NumChannels=2,ProjectAutoSaveModelTimeInterval=0;')
prefix += '''
 AppCore.calcTimeIntervalSec=3;
 AppCore.application.cfg.ProjectAutoSaveModelTimeInterval=(mask&32)?1:0;
'''
suffix = r'''
 auto timers=app.findChildren<QTimer*>(QString(),Qt::FindDirectChildrenOnly);
 assert(timers.size()<=1);
 if(!timers.empty())timer=timers.front();
 QTimer::singleShot(0,&app,[&](){
   auto step=[&](double a,double b){
     clocks_[0]=a; clocks_[1]=b;
     if(timer)poll();
     std::cout<<AppCore.application.saves<<" ";
   };
   step(0,0);
   step(.99,.4);
   step(1,.5);
   step(1.1,1);
   step(.1,.1);
   step(1.1,1.1);
   RDK::channels[0].finished=true;
   step(3,1.2);
   RDK::channels[1].finished=true;
   step(3,3);
   step(3,3);
   QTimer::singleShot(0,&app,[](){QCoreApplication::exit(42);});
 });
 const int result=app.exec();
 std::cout<<result<<" "<<int(timer && timer->isActive())<<" "<<AppCore.application.early<<"\n";
}
'''

def main(qt):
    rows=[]
    for name,sha in dict(versions,parallel='3bae74719e',selected='45d18a9dcf').items():
        folder=lab/'console-interval'/name
        folder.mkdir(parents=True,exist_ok=True)
        s=git(lab/'Nmsdk.git' if name=='parallel' else '.','show',sha+':'+file)
        start=s.index('auto configureAutomation = ')
        key='configureAutomation();'
        source=prefix+s[start:s.index(key,start)+len(key)]+suffix
        (folder/'monitor.cpp').write_bytes(source.encode())
        sp.run(['cl','/nologo','/MD','/EHsc','/utf-8','/std:c++17','/DQT_CORE_LIB','/DQT_NO_DEBUG',
                '/I'+str(qt/'include'),'/I'+str(qt/'include/QtCore'),'monitor.cpp',str(qt/'lib/Qt5Core.lib')],cwd=folder,check=True)
        for mask in range(64):
            save,cli,ini,failed,nested,interval=[int(bool(mask&(1<<i))) for i in range(6)]
            if not save and (failed or nested):continue
            def replay():
                return sp.run([folder/'monitor.exe',str(mask)],capture_output=True,check=True,timeout=10,
                    env=dict(os.environ,PATH=str(qt/'bin')+os.pathsep+os.environ['PATH'])).stdout
            data=replay()
            assert replay()==data
            *counts,code,active,early=map(int,data.split())
            assert len(counts)==9
            expected=1 if failed else 0 if cli or ini else 42
            ok=counts==[0]*7+[save]*2 and code==expected and not active and not early
            if name=='selected' or (name=='parallel' and not interval):assert ok
            rows.append([name,sha,save,cli,ini,failed,nested,interval,*counts,code,active,early,ok,hashlib.sha256(source.encode()).hexdigest()])
    write('Console-Interval','version revision save exit_cli exit_ini save_failure nested interval start below first second rollback both one_done done repeat code active early pass harness_sha256',rows)

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
