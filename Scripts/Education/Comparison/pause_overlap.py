"""Observe external PauseChannel calls between the last callback and completion."""
import ast
import csv
import hashlib
from pathlib import Path
import subprocess as sp
import sys


def fixture(script, name):
    # Read the shared C++ fixtures without running their build drivers.
    source = Path(__file__).with_name(script).read_text(encoding='utf8')
    return next(ast.literal_eval(n.value) for n in ast.parse(source).body
                if isinstance(n, ast.Assign) and n.targets[0].id == name)


def method(text, signature):
    start = text.index(signature)
    return text[start:text.index('\n}', start)+2] + '\n'


support = fixture('pause.py', 'src')
events = fixture('controls.py', 'threads').replace('    bool wait(int ms){', '''
    std::atomic<int> entries{0};
    bool wait(int ms){
        ++entries;''')
support = support[:support.index('struct Event')] + events + support[support.index('struct Env'):]
support += '\n#define MLog_LogMessage(group,level,text) if(level==1) ++warned\n'
support += """
int clears=0;
#define RDK_GLOB_MESSAGE 0
struct LogService {
    LogService* GetLogger(int){return this;}
    void Clear(){++clears;}
} logger;
LogService* GetCore(){return &logger;}
"""
trial = r'''
int main(){
 for(int repeat=1;repeat<=3;++repeat)
 for(int all : {0,1})
 for(int stalled : {0,1}) {
    UEngineControlThread a{0},b{1};
    control.EngineControlThreads={&a,&b};
    control.last=0; warned=0; clears=0;
    a.done.reset();
    a.ThreadTimeout=50;
    env.finished=true;
    Event callback,release;
    callback.reset(); release.reset();
    std::atomic<int> samples=0;
    std::thread worker([&]{
        a.AfterCalculate();
        callback.set();
        assert(release.wait(10000));
        samples=1;
        a.done.set();
    });
    assert(callback.wait(5000));
    assert(!a.on.state && !a.run.state && b.on.state && !a.done.state);
    const int self=warned, prior=a.done.entries;
    a.ThreadTimeout=stalled?50:5000;
    std::atomic<bool> returned=false;
    int observed=-1;
    std::thread caller([&]{
        control.PauseChannel(all?-1:0);
        observed=samples.load();
        returned=true;
    });
    const auto limit=std::chrono::steady_clock::now()+std::chrono::seconds(3);
    while(a.done.entries==prior && !returned && std::chrono::steady_clock::now()<limit)
        std::this_thread::yield();
    assert(a.done.entries==prior+1);
    if(stalled) caller.join();
    assert(returned.load()==bool(stalled) && !a.done.state && samples==0);
    release.set();
    if(!stalled) caller.join();

    worker.join();
    assert(observed==1-stalled);
    assert(a.done.state && samples==1 && control.last==1);
    assert(warned-self==stalled && b.on.state==!all);
    std::cout<<repeat<<","<<all<<","<<stalled<<","<<prior<<","<<self<<","
             <<a.done.entries-prior<<","<<warned-self<<","<<samples<<","<<b.on.state<<","<<observed<<","<<clears<<"\n";
 }
}
'''
dest = Path(sys.argv[1]).resolve()
dest.mkdir()
rows = []
for rev in ('f0d6078d0a','c7f296cd06','d27ba4c565','29a574885d','f78abae3af49'):
    folder = dest/rev
    folder.mkdir()
    repo = 'Rdk' if rev=='f78abae3af49' else '.lab/history/Rdk.git'
    def read(suffix):
        path = 'Core/Application/UEngineControl'+suffix+'.cpp'
        return sp.check_output(['git','-C',repo,'show',rev+':'+path]).decode('utf8','replace')
    thread, controller = read('Thread'), read('')
    code = support
    if 'struct FinishScope' in thread:
        code += thread[thread.index('thread_local const UEngine'):thread.index('\n};',thread.index('struct FinishScope'))+3]+'\n'
    for signature in ('void UEngineControlThread::AfterCalculate(', 'void UEngineControlThread::Pause(',
                      'bool UEngineControlThread::WaitForCalculationComplete('):
        code += method(thread,signature)
    code += method(controller,'void UEngineControl::PauseChannel(') + trial
    (folder/'trial.cpp').write_bytes(code.encode())
    sp.run(['cl','/nologo','/std:c++20','/EHsc','/utf-8','trial.cpp'],cwd=folder,check=True)
    data = sp.check_output([folder/'trial.exe'],cwd=folder).decode().splitlines()
    assert len(data)==12
    for line in data:
        values = list(map(int,line.split(',')))
        assert values[3:5] == ([1,1] if rev in ('f0d6078d0a','c7f296cd06') else [0,0])
        rows.append([rev,hashlib.sha256(code.encode()).hexdigest(),*values])
    print(rev,len(data),flush=True)
with Path('Docs/Audit/Branch-History/Pause-Overlap.csv').open('w',encoding='utf8',newline='') as f:
    writer = csv.writer(f,lineterminator='\n')
    writer.writerow('revision source_sha256 repeat all stalled self_waits self_warnings external_waits external_warnings last_sample other_running samples_at_return log_clears'.split())
    writer.writerows(rows)
