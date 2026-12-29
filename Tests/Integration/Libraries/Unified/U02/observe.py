"""Instrument a separate copy of the test for the three cold Iris 51 cases."""
import csv
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

assert sys.platform=='linux' and not sys.flags.optimize
root = Path.cwd()
work = root/'work'
u01 = root.parent/'U01'
out = work/sys.argv[1]
out.mkdir()
base = work/'src'/'Tests/Integration'
src = out/'src'
lib = src/'Tests/Integration/Libraries'
lib.mkdir(parents=True)
for path in ['Libraries','Rdk','Tests/Integration/Data','Tests/Integration/Support']:
    (src/path).symlink_to(work/'src'/path,target_is_directory=True)
name = 'Test_PulseLib_LearnerModes.cpp'
original = base/'Libraries'/name
assert original.read_bytes()==(root/'frozen'/name).read_bytes()
code = original.read_text()
before = '        const auto last = done + limit;'
after = '            if (!environment->Calculate()) return false;'
assert code.count(before)==code.count(after)==1
code = '#include "../../../Libraries/Nmsdk-PulseLib/Core/NPulseSynapse.h"\n'+code
code = code.replace(before,before+r'''
        std::ofstream observed(std::getenv("U02_TRACE"));
        if (!observed) return false;
        observed << "step,usec,line,level,D,S,contacts,port_errors,read_errors\n";
        int step=0;
        std::vector<UEPtr<NPulseGeneratorTransit>> sources;
        for (int j=1;j<=5;++j) {
            auto g=learner->GetComponentL<NPulseGeneratorTransit>("Source"+std::to_string(j),true);
            if (!g) return false;
            sources.push_back(g);
        }
''').replace(after,after+r'''
            const auto usec=environment->GetTime().GetTime();
            auto neuron=learner->GetComponentL<NPulseNeuron>("Neuron",true);
            if (!neuron) return false;
            const auto& d=learner->DendriteLength.GetData();
            const auto& s=learner->NumSynapse.GetData();
            for (int j=0;j<5;++j) {
                const double level=sources[j]->Output(0,0);
                int seen=0,port=0,read=0;
                // The window includes every pulse plus silence on both sides.
                if (level || (step%1333>=360 && step%1333<=630)) {
                    const auto path="Dendrite"+std::to_string(j+1)+"_"+std::to_string(d[j])+".ExcSynapse";
                    for(int k=1;k<=s[j];++k) {
                        auto receptor=neuron->GetComponentL<NPulseSynapse>(path+std::to_string(k),true);
                        if (!receptor || !receptor->Input.IsConnected() ||
                            !receptor->OutInCopy.GetRows() || !receptor->OutInCopy.GetCols()) return false;
                        ++seen;
                        port+=int(receptor->Input(0,0)!=level);
                        read+=int(receptor->OutInCopy(0,0)!=level);
                    }
                }
                observed << step << ',' << usec << ',' << j+1 << ',' << level << ',' << d[j] << ','
                         << s[j] << ',' << seen << ',' << port << ',' << read << '\n';
            }
            ++step;
''')
(lib/name).write_text(code)
commands = json.loads((u01/'build/compile_commands.json').read_text())
rec, = [r for r in commands if Path(r['file']).name==name]
cmd = shlex.split(rec['command'])
assert not {'-MD','-MF','-MMD'}.intersection(cmd)
cmd[cmd.index('-o')+1] = str(out/'observe.o')
cmd[cmd.index(rec['file'])] = str(lib/name)
subprocess.run(cmd,check=True,cwd=rec['directory'])
cwd = u01/'build/Tests/Integration/Libraries'
link = shlex.split((cwd/'CMakeFiles/Uni01.dir/link.txt').read_text())
j, = [i for i,p in enumerate(link) if p.endswith('/probe.cpp.o')]
link[j:j+1] = [str(work/'native/Main.o'),str(out/'observe.o')]
runtime = out/'runtime'
runtime.mkdir()
exe = runtime/'Observer'
link[link.index('-o')+1] = str(exe)
subprocess.run(link,cwd=cwd,check=True)
shutil.copy2(work/'native/runtime/NeuroModelerConsole.ini',runtime)
print('binary',hashlib.sha256(exe.read_bytes()).hexdigest())
with (root/'frozen/expected.csv').open() as f:
    data = list(csv.DictReader(f))
for mode in range(3):
    i, = [j for j,r in enumerate(data) if r['key']=='51' and r['set']=='cold'+str(mode)]
    sub = out/('mode%02d'%mode)
    sub.mkdir()
    env = dict(os.environ,NMSDK_LEARNER_FULL='1',QT_QPA_PLATFORM='offscreen',
               TIMELEARNER_EXECUTION_OUTPUT=str(sub/'capture'),U02_TRACE=str(sub/'trace.csv'))
    print('start',mode,time.time())
    with (sub/'test.log').open('xb') as f:
        subprocess.run([exe,'--gtest_filter=*StructureAndIterations/'+str(i),'--gtest_color=no',
                        '--gtest_output=xml:'+str(sub/'tests.xml')],check=True,cwd=sub,env=env,
                       stdout=f,stderr=subprocess.STDOUT,timeout=900)
    assert '[  PASSED  ] 1 test.' in (sub/'test.log').read_text()
    print('done',mode,time.time())
