"""Compile original method bodies with controlled event doubles. Run in a VS developer shell."""
from history import *
import sys
src=r'''#include <cassert>
#include <iostream>
#include <string>
#include <fstream>
#include <vector>
int warned=0;
#define RLOG(level,code,name,text) if(level==1) ++warned
#define RDK_EX_WARNING 1
#define RDK_EX_INFO 0
struct Event {bool state=true; int waits=0;
 void reset(){state=false;} bool wait(int){++waits;return state;}};
struct Env {bool finished=false;bool IsCalcFinished(){return finished;}} env;
Env *GetEnvironmentLock(int){return &env;}
int Core_GetNumChannels(){return 2;}
struct UEngineControlThread {
 int EngineIndex, LastFullStepDuration=1, ThreadTimeout=1000;
 Event on,run,done;
 Event *CalcStarted=&on,*CalcState=&run,*CalculationNotInProgress=&done;
 void Pause(); void AfterCalculate(); void AAfterCalculate(){}
 bool IsCalcStarted(){return on.state;} bool WaitForCalculationComplete(int timeout=-1) const;
 int GetLastCalculationServerTimeStamp(){return 1;}
};
struct UEngineControl {
 int ThreadMode=1, last=0;
 std::vector<UEngineControlThread*> EngineControlThreads;
 int GetNumChannels(){return 2;}
 void PauseChannel(int);
 UEngineControlThread* GetEngineThread(int i){return EngineControlThreads[i];}
 void AddMetadata(int,int){++last;}
} control;
UEngineControl *GetEngineControl(){return &control;}
'''
main=r'''
int main(){
 UEngineControlThread a{0},b{1};
 control.EngineControlThreads={&a,&b};
 a.done.reset(); a.AfterCalculate(); assert(a.on.state);
 env.finished=true; a.AfterCalculate();
 assert(!a.on.state && b.on.state);
 int self=warned;
 assert(!a.WaitForCalculationComplete(0)); // observer before last sample
 a.done.state=true;
 assert(a.WaitForCalculationComplete(1));
 control.PauseChannel(-1);assert(!b.on.state);
 b.on.state=true;b.done.state=false;control.PauseChannel(1);
 assert(!b.on.state && warned==self+1);
 b.done.state=true; b.on.state=true; b.AfterCalculate();
 assert(!b.on.state && warned==self+1);
 control.ThreadMode=0;
 a.on.state=true;a.AfterCalculate();
 std::cout<<self<<","<<(warned-self)<<","<<a.on.state<<","<<control.last<<std::endl;
}
'''
def body(s,key):
 i=s.index(key);return s[i:s.index('\n}',i)+2]
for label,rev in [('base','f0d6078d0a'),('parallel','d27ba4c565'),('current','29a574885d'),('selected','')]:
 def load(s):
    f='Core/Application/UEngineControl'+s+'.cpp'
    return git(lab/'Rdk.git','show',rev+':'+f) if rev else Path('Rdk',f).read_text(encoding='utf8',errors='replace')
 thr=load('Thread');ctl=load('')
 text=src
 if 'struct FinishScope' in thr:text+=thr[thr.index('thread_local const UEngine'):thr.index('\n};',thr.index('struct FinishScope'))+3]+'\n'
 for k in ['void UEngineControlThread::AfterCalculate','void UEngineControlThread::Pause(','bool UEngineControlThread::WaitForCalculationComplete']:
    text+=body(thr,k)+'\n'
 text+=body(ctl,'void UEngineControl::PauseChannel(')+'\n'+main
 d=lab/label
 d.mkdir(parents=True,exist_ok=True)
 (d/'pause.cpp').write_text(text,encoding='utf8')
 if 'build' in sys.argv:sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++20','pause.cpp'],cwd=d,check=True)
 if 'run' in sys.argv:print(label,sp.check_output([d/'pause.exe']).decode().strip())
