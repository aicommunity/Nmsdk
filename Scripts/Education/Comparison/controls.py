"""Replay extracted C++ methods with checked strides and real worker/observer threads.
Run in a VS developer shell after history.py, from the SDK root.
"""
from history import *
from pathlib import Path
import sys
import pause  # Exports the four method bodies in separate directories.

matrix=r'''
#include <cassert>
#include <cstring>
#include <iostream>
#include <vector>
#define RDK_MMATRIX_RESIZE_ROW_LINEAR_CONSTANT 30
#define RDK_MMATRIX_RESIZE_AMORTIZED_CONSTANT 1.5
template<class T> struct MDMatrix {
    int Rows=160,Cols=27,Capacity=6480;
    // Extra storage keeps even an invalid source address inside the test array.
    // The logical allocation ends at Capacity. Log and skip any excess read.
    std::vector<T> arena=std::vector<T>(20000,-2.);
    T *Data=arena.data();
    int stale=0,excess=0;
    void copy(T *dst, const T *src, size_t count) {
        const auto end=src-Data+count/sizeof(T);
        if(end>size_t(Capacity)) ++excess;
        if(end>size_t(Rows*Cols)) { ++stale; return; }
        std::memmove(dst,src,count);
    }
    void Resize(int,int,T);
};
'''
check=r'''
int main(){
    MDMatrix<double> m;
    for(int i=0;i<160*27;i++) m.Data[i]=i;
    m.Resize(637,4,-1.);
    for(int i=0;i<637;i++) for(int j=0;j<4;j++)
        assert(m.Data[4*i+j]==(i<160?27*i+j:-1.));
    std::cout<<m.stale<<" "<<m.excess<<std::endl;
}
'''
threads=r'''
#include <mutex>
#include <atomic>
#include <condition_variable>
#include <thread>
#include <chrono>
struct Event {
    std::mutex lock;
    std::condition_variable cv;
    std::atomic<bool> state{true};
    void set(){ {std::lock_guard g(lock);state=true;} cv.notify_all(); }
    void reset(){std::lock_guard g(lock);state=false;}
    bool wait(int ms){
        std::unique_lock g(lock);
        return cv.wait_for(g,std::chrono::milliseconds(ms),[&]{return state.load();});
    }
};
'''
exercise=r'''
int main(){
 UEngineControlThread a{0},b{1};
 control.EngineControlThreads={&a,&b};
 a.ThreadTimeout=100;b.ThreadTimeout=100;
 for(int k=0;k<3;++k) {
    a.done.reset();a.on.set();a.run.set();
    env.finished=false;a.AfterCalculate();assert(a.on.state);
    env.finished=true;
    std::atomic<int> samples=0;
    Event release;release.reset();
    std::thread worker([&]{
        assert(release.wait(5000));
        a.AfterCalculate();
        samples=100;
        a.done.set();
    });
    assert(!a.WaitForCalculationComplete(0));
    release.set();
    assert(a.WaitForCalculationComplete(5000) && samples==100);
    worker.join();
    assert(!a.on.state && !a.run.state && b.on.state);
 }
 const int self=warned;
 // A user pause waits for an in-flight computation that signals after Pause.
 b.done.reset(); b.ThreadTimeout=5000;
 std::thread inflight([&]{
    while (b.on.state.load()) std::this_thread::yield();
    b.done.set();
 });
 control.PauseChannel(1);
 inflight.join();
 assert(warned==self && !b.on.state && b.done.state);
 // The stalled worker cannot signal until after the external timeout.
 b.ThreadTimeout=100;b.on.set();b.done.reset();
 Event unblock;unblock.reset();
 std::thread stalled([&]{assert(unblock.wait(5000));b.done.set();});
 control.PauseChannel(1);
 assert(warned==self+1 && !b.done.state);
 unblock.set();stalled.join();
 a.on.set();b.on.set();control.PauseChannel(-1);
 assert(!a.on.state && !b.on.state);
 control.ThreadMode=0;a.on.set();a.AfterCalculate();
 std::cout<<self<<" "<<warned-self<<" "<<a.on.state<<" "<<control.last<<std::endl;
}
'''
def compile_run(d,stem,text):
    (d/(stem+'.cpp')).write_text(text,encoding='utf8')
    sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++20',stem+'.cpp'],cwd=d,check=True)
    return list(map(int,sp.check_output([d/(stem+'.exe')]).decode().split()))
def run():
    size=[];cases=[]
    for label,rev in [('base','f0d6078d0a'),('parallel','1699d365b9'),('current','29a574885d'),('selected','')]:
        d=lab/label
        file='Core/Math/MDMatrix.h'
        text=git(lab/'Rdk.git','show',rev+':'+file) if rev else Path('Rdk',file).read_text(encoding='utf8')
        method=pause.body(text,'void MDMatrix<T>::Resize(int rows, int cols, T defvalue)')
        stale,excess=compile_run(d,'grid_size',matrix+'template<class T>\n'+method.replace('memmove(','copy(')+check)
        size.append([label,'160x27 to 637x4','pass' if stale==excess==0 else 'fail',f'outside logical rows {stale}, outside capacity {excess}'])
        code=(d/'pause.cpp').read_text(encoding='utf8').split('int main()')[0]
        code=code[:code.index('struct Event')]+threads+code[code.index('struct Env'):]
        result=compile_run(d,'worker',code+exercise)
        for key,v,expected in zip(['self timeouts for three runs','blocked caller warning','still active single mode','last sample callbacks'],result,[0,1,0,7]):
            cases.append([label,key,'pass' if v==expected else 'difference',v])
        cases.append([label,'user pause, all channels, observer, restart','pass','assertions in worker.cpp'])
        print(label,stale,excess,result,flush=True)
    for name,rows in [('Resize-Control',size),('Thread-Control',cases)]:
        write(name,'version scenario result observation',rows)
        assert all(r[2]=='pass' for r in rows if r[0]=='selected')
if __name__=='__main__':run()
