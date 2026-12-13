"""Compare complete Calculate bodies against deterministic events and callback failures."""
from history import lab,git,write,Path,sp
import pause

# Keep the real calculation, completion wait and controller pause methods.
# Replace time, profiler, model, event and UI services with observable doubles.
support=r'''
#include <stdexcept>
// The synchronous test caller corresponds to an explicit StepChannel.
// LiveControl exercises Calculate from both real thread identities.
namespace boost { namespace this_thread { int get_id(){return 0;} } }
struct Identity {int get_id() const {return 1;}};
struct Event {
 bool state=true; int sets=0,waits=0;
 void set(){state=true;++sets;}
 void reset(){state=false;}
 bool wait(int){++waits;return state;}
};
using UGenericEvent=Event;
Event *active;
int failAt=0,samples=0,slept=0,ticks=0;
void point(int i) {
 assert(!active->state);
 if(i==failAt) throw std::runtime_error("controlled callback");
}
struct Clock {int GetTime(){return ticks;}};
struct Env {
 bool finished=false;bool IsCalcFinished(){return finished;}
 Clock GetTime(){return {};}
 bool CalculateModelStep(){point(2);++ticks;return true;}
} env;
using UEnvironment=Env;
template<class T> using UEPtr=T*;
struct UContainer{};
template<class T> using UELockPtr=T*;
UContainer model;
UContainer *GetModelLock(int){return &model;}
Env *GetEnvironment(int){return &env;}
struct Prof {void CalculateCore(){assert(active->state);}} profiler;
namespace RDK {
 double GetVariantLocalTime(){return 10.;}
 struct UIControllerStorage {
    static void BeforeCalculate(int){point(1);}
    static void AfterCalculate(int){point(4);++samples;}
 };
}
using RDK::GetVariantLocalTime;
void Sleep(int){assert(active->state);++slept;}
void MModel_SetDoubleSourceTime(int,double){}
int MModel_GetFullStepDuration(int,int){return 1;}
void MEnv_Calculate(int,int){point(2);++ticks;}
void MEnv_RTCalculate(int){point(2);++ticks;}
void MEnv_FastCalculate(int,double){point(2);++ticks;}
struct UEngineControl;
'''
fields=r'''
 Identity Thread;
 UEngineControl *EngineControl=nullptr;
 int CalculateMode=0,CalculationTimeSource=0,MinInterstepsInterval=1;
 double RealLastCalculationTime=0,CalculationTime=0,LastCalculationServerTimeStamp=0,ServerTimeStamp=0;
 Event gate;Event *CalcEnable=&gate;
 Prof *Profiler=&profiler;
 void Calculate();bool calculate(bool);bool CalculateModelStep();
 void BeforeCalculate(){}
'''
main=r'''
int main(){
 UEngineControlThread a{0},b{1};
 control.EngineControlThreads={&a,&b};
 a.EngineControl=&control; b.EngineControl=&control; active=&a.done;
 for(int thread=0;thread<=1;++thread) for(int mode=0;mode<4;++mode){
    control.ThreadMode=thread;
    a.CalculateMode=mode; a.gate.set();a.on.set();a.run.set();
    env.finished=true; a.RealLastCalculationTime=0;
    int first=samples,prior=warned,signals=a.done.sets;
    a.Calculate();
    assert(samples==first+1 && b.on.state && a.done.state && a.done.sets==signals+1);
    std::cout<<"thread"<<thread<<"-mode"<<mode<<" "<<(warned-prior)<<" "<<a.on.state<<" "<<samples-first<<"\n";
 }
 a.CalculateMode=0;
 int count=a.done.sets;
 a.Calculate();assert(slept==1 && a.done.state && a.done.sets==count+1);
 a.done.reset();a.RealLastCalculationTime=0;
 a.Calculate();assert(!a.done.state && a.done.sets==count+1);
 control.ThreadMode=1;int prior=warned;control.PauseChannel(0);
 assert(warned==prior+1 && !a.done.state);
 a.done.set();
 std::cout<<"busy "<<warned-prior<<" "<<a.on.state<<" 0\n";
 env.finished=false;
 for(int i=1;i<=4;++i){
    failAt=i;
    a.RealLastCalculationTime=0;
    a.on.set();a.run.set();a.done.set();
    int signals=a.done.sets;
    bool caught=false;
    try{a.Calculate();}catch(const std::runtime_error &){caught=true;}
    assert(caught);
    bool released=a.WaitForCalculationComplete(0);
    assert(a.done.sets==signals+int(released));
    std::cout<<"exception"<<i<<" 0 "<<!released<<" 0\n";
 }
}
'''
def run():
    output=[]
    for label,revision in [('base','f0d6078d0a'),('local','d27ba4c565'),('scope','29a574885d'),
                           ('stepping','460e2f3ce9'),('previous','09bfdca2b9'),('selected','')]:
        def fetch(s):
            name='Core/Application/UEngineControl'+s+'.cpp'
            if not revision:return (Path('Rdk')/name).read_text(encoding='utf8')
            return git(lab/'Rdk.git','show',revision+':'+name)
        thread=fetch('Thread');controller=fetch('')
        src=pause.src[:pause.src.index('struct Event')]+support+pause.src[pause.src.index('Env *GetEnvironmentLock'):]
        src=src.replace('void Pause();',fields+'void Pause();').replace('AAfterCalculate(){}','AAfterCalculate(){point(3);}')
        src=src.replace('int ThreadMode=1','int GetUseControllersMode(){return 1;}\n int ThreadMode=1')
        if 'struct FinishScope' in thread:
            src+=thread[thread.index('thread_local const UEngine'):thread.index('\n};',thread.index('struct FinishScope'))+3]+'\n'
        keys=['void UEngineControlThread::AfterCalculate','void UEngineControlThread::Pause(',
              'bool UEngineControlThread::WaitForCalculationComplete','void UEngineControlThread::Calculate(']
        if label=='stepping':keys+=['bool UEngineControlThread::CalculateModelStep','bool UEngineControlThread::calculate(']
        for k in keys:src+=pause.body(thread,k)+'\n'
        src+=pause.body(controller,'void UEngineControl::PauseChannel(')+'\n'+main
        d=lab/'completion'/label
        d.mkdir(exist_ok=True,parents=True)
        (d/'check.cpp').write_text(src,encoding='utf8')
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++20','check.cpp'],cwd=d,check=True)
        data=sp.check_output([d/'check.exe'],timeout=60).decode().splitlines()
        assert len(data)==13
        for line in data:
            case,warn,problem,samples=line.split()
            ok=int(warn)==int(case=='busy') and problem=='0'
            if label in ('stepping','selected'):assert ok,(label,line)
            output.append([label,revision or 'work/nm-education',case,warn,problem,samples,ok])
        print(label,sum(r[-1] for r in output[-13:]),flush=True)
    write('Calculation-Completion','version revision case warnings still_running_or_unreleased samples pass',output)
if __name__=='__main__':run()
