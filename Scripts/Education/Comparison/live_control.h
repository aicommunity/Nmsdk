#pragma once
#include <atomic>
#include <chrono>
#include <fstream>
#include <thread>
#include <iomanip>

// The production thread, environment, controller, event and timer code are linked
// unchanged. This test observes the last callback and can hold one sample.
namespace live {
using namespace std::chrono;
using Worker=RDK::UEngineControlThread;
template<class F> bool until(F condition,int ms=5000){
    auto end=steady_clock::now()+milliseconds(ms);
    while(!condition()){
        if(steady_clock::now()>=end)return false;
        std::this_thread::sleep_for(milliseconds(1));
    }
    return true;
}
class Thread final: public Worker {
public:
    using Worker::Worker;
    std::atomic<int> samples{0};
    std::atomic<bool> hold{false},entered{false},expired{false};
    mutable std::atomic<int> timeouts{0};
    std::atomic<double> last{0};
    std::atomic<bool> deferStep{false},ready{false},returned{false};
    void Calculate() override {
        const bool deferred=deferStep.load();
        if(deferred){
            ready=true;
            if(!until([this]{return !deferStep.load();},6000))expired=true;
        }
        Worker::Calculate();
        if(deferred)returned=true;
    }
    void AAfterCalculate() override {
        last=RDK::GetEnvironmentLock(EngineIndex)->GetTime().GetDoubleTime();
        ++samples;
        if(hold){
            entered=true;
            if(!until([this]{return !hold.load();},6000))expired=true;
        }
    }
    bool WaitForCalculationComplete(int ms=-1) const override {
        bool ok=Worker::WaitForCalculationComplete(ms);
        if(!ok && ms<0)++timeouts;
        return ok;
    }
};
class Control final:public RDK::UEngineControl {
public:
    Worker* CreateEngineThread(RDK::UEngineControl* owner,int index) override {
        return new Thread(owner,index);
    }
};
inline int run(Control& c){
    auto& a=*static_cast<Thread*>(c.GetEngineThread(0));
    auto& b=*static_cast<Thread*>(c.GetEngineThread(1));
    const bool fractional=RDK::GetEnvironmentLock(0)->GetTime().GetFractionalModelTime();
    if(fractional!=RDK::GetEnvironmentLock(1)->GetTime().GetFractionalModelTime())return 22;
    const int hz0=fractional?16000:2000, hz1=fractional?32000:4000;
    std::ofstream out("live.csv");
    out<<"case,mode,samples0,samples1,last0,last1,running0,running1,timeouts0,timeouts1,pass\n";
    out<<std::setprecision(17);
    bool passed=true;
    auto check=[&](const char* name,bool ok){
        ok=ok&&!a.expired&&!b.expired;
        out<<name<<','<<c.GetThreadMode()<<','<<a.samples<<','<<b.samples<<','<<a.last.load()<<','<<b.last.load()
           <<','<<a.IsCalcStarted()<<','<<b.IsCalcStarted()<<','<<a.timeouts<<','<<b.timeouts<<','<<ok<<std::endl;
        passed=ok&&passed;
    };
    auto prepare=[&](int steps0,int steps1){
        c.PauseChannel(-1);
        c.ResetChannel(-1);
        a.samples=0;b.samples=0;a.last=0;b.last=0;
        a.SetCalculateMode(0);b.SetCalculateMode(0);
        RDK::GetEnvironmentLock(0)->SetMaxCalcTime((steps0-.25)/hz0);
        RDK::GetEnvironmentLock(1)->SetMaxCalcTime((steps1-.25)/hz1);
    };
    auto ended=[](Thread& t){
        return until([&]{return !t.IsCalcStarted();})&&t.WaitForCalculationComplete(2000);
    };
    auto exact=[](Thread& t,int n,int hz){
        return t.samples==n && std::abs(t.last.load()-double(n)/hz)<1.e-10;
    };
    if(c.GetThreadMode()==0){
        prepare(3,3);
        c.StartChannel(-1);
        for(int i=1;i<=3;++i){
            std::this_thread::sleep_for(milliseconds(4));
            c.StepChannel(-1);
            check("single_step",exact(a,i,hz0)&&exact(b,i,hz1)&&ended(a)&&ended(b));
        }
        check("both_finished",RDK::GetEnvironmentLock(0)->IsCalcFinished()&&RDK::GetEnvironmentLock(1)->IsCalcFinished());
        c.PauseChannel(-1);
        prepare(1,1);
        c.StepChannel(0);
        check("reset_one_step",exact(a,1,hz0)&&b.samples==0&&ended(a));
    }else{
        prepare(5,9);
        b.SetCalculateMode(2);
        c.StartChannel(-1);
        bool first=ended(a);
        check("one_finished",first&&exact(a,5,hz0)&&b.IsCalcStarted()&&b.samples==0);
        b.EnableCalculation();
        bool observed=until([&]{return b.samples==1;})&&b.WaitForCalculationComplete(2000);
        c.PauseChannel(1);
        check("user_pause",observed&&ended(b)&&exact(b,1,hz1));
        b.SetCalculateMode(0);
        c.StartChannel(1);
        bool second=ended(b);
        check("resume",second&&exact(a,5,hz0)&&exact(b,9,hz1));
        if(fractional){
            // The first step leaves a half or quarter microsecond in each clock.
            prepare(8,12);
            a.SetCalculateMode(2);
            b.SetCalculateMode(2);
            c.StartChannel(-1);
            a.EnableCalculation();
            b.EnableCalculation();
            bool tick=until([&]{return a.samples==1&&b.samples==1;});
            c.PauseChannel(-1);
            check("fractional_pause",tick&&ended(a)&&ended(b)&&exact(a,1,hz0)&&exact(b,1,hz1));
            a.SetCalculateMode(0);
            b.SetCalculateMode(0);
            c.StartChannel(-1);
            bool resumed=ended(a)&&ended(b);
            check("fractional_resume",resumed&&exact(a,8,hz0)&&exact(b,12,hz1));
        }
        prepare(4,7);
        c.StartChannel(-1);
        bool both=ended(a)&&ended(b);
        check("reset_restart",both&&exact(a,4,hz0)&&exact(b,7,hz1)&&!a.timeouts&&!b.timeouts);
        prepare(4,4);
        a.deferStep=true;
        c.StartChannel(0);
        bool awake=until([&]{return a.ready.load();});
        c.PauseChannel(0);
        bool stillEmpty=a.samples==0;
        a.deferStep=false;
        bool drained=until([&]{return a.returned.load();});
        check("pause_before_step",awake&&stillEmpty&&drained&&ended(a)&&a.samples==0&&b.samples==0);
        c.StepChannel(0);
        check("manual_after_pause",exact(a,1,hz0)&&ended(a)&&b.samples==0);
        prepare(100000,100000);
        c.StartChannel(-1);
        bool active=until([&]{return a.samples>=2&&b.samples>=2;});
        c.PauseChannel(-1);
        int n=a.samples,m=b.samples;
        std::this_thread::sleep_for(milliseconds(50));
        check("pause_all",active&&ended(a)&&ended(b)&&a.samples==n&&b.samples==m&&!a.timeouts&&!b.timeouts);
        prepare(1,1);
        a.hold=true;
        c.StartChannel(0);
        bool inside=until([&]{return a.entered.load();});
        bool pending=!a.WaitForCalculationComplete(10);
        c.PauseChannel(0);
        bool delayed=a.timeouts==1&&!a.WaitForCalculationComplete(0);
        a.hold=false;
        bool published=ended(a);
        check("delayed_callback",inside&&pending&&delayed&&published&&exact(a,1,hz0)&&b.samples==0);
    }
    c.PauseChannel(-1);
    return passed?0:21;
}
}
