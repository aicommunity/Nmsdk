"""Derive a separate observer target from the Release graph. Run from build dir."""
from pathlib import Path
import re, sys
core = Path(sys.argv[1]).resolve()/'Libraries/Nmsdk-PulseLib/Core'
here = Path(__file__).parent
n = Path('build.ninja').read_text(encoding='utf8')
edges = [e for e in n.split('\n\n') if re.search(r'^build (?:.*NNeuronLearner.cpp.obj|lib\\Release\\Nmsdk-PulseLib.core.lib|runtime\\Release\\NeuroModelerConsole.exe): ', e,re.M)]
assert len(edges)==3
e = '\n\n'.join('build '+z.split('\nbuild ')[-1].removeprefix('build ') for z in edges)
e = re.sub(r' \|\| [^\n]+','',e)
e = re.sub(r'  POST_BUILD = .*','  POST_BUILD = cd .',e)
e = e.replace('  INCLUDES = ','  INCLUDES = -I"'+str(core)+'" ').replace('Nmsdk-PulseLib.core.lib','APValidation.lib').replace('NeuroModelerConsole.exe','APValidation.exe')
f = 'NNeuronLearner.cpp'
e = e.replace(f+'.obj','Observed'+f+'.obj').replace(str(core).replace(':','$:')+'\\'+f,'Observed'+f)
assert ' Observed'+f in e
s = (core/f).read_text(encoding='utf-8-sig')
def inject(marker, snippet, after=True):
    global s
    assert s.count(marker)==1, marker
    s = s.replace(marker, (marker+'\n'+snippet if after else snippet+'\n'+marker))
s = '#include <fstream>\n#include <chrono>\n#include <iomanip>\n#include <cstdlib>\n' + s
inject('namespace NMSDK {', r'''
namespace {
std::ofstream auditFile(const char* name) {
    std::ofstream out(std::string(std::getenv("AP_RUN")) + "/" + name);
    out << std::setprecision(17);
    return out;
}
static double apMicroseconds=0;
static int apBuilds=0;
}
''')
inject('ComputeInitialStructureByAutoPreset();',r'''
auto apStart = std::chrono::steady_clock::now();
''',False)
inject('ComputeInitialStructureByAutoPreset();',r'''
apMicroseconds += std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-apStart).count();
++apBuilds;
''')
inject('NormOutput norm = normalize(np, rec);',r'''
{
 auto q = auditFile("recommend.csv");
 for(int i=0;i<n;++i) {
  const auto &v=norm.details[i];
  q<<i+1<<","<<pattern[i]<<","<<tau<<","<<E<<","<<base_R<<","<<base_C<<","<<base_gw
   <<","<<rec.recomDendriteLength[i]<<","<<rec.recom_T[i]<<","<<v.n<<","<<v.R_m<<","<<v.C_m
   <<","<<v.ampRef<<","<<v.ampAchieved<<","<<v.tPeak<<","<<v.ok<<","<<v.clamped<<"\n";
 }
}
''')
# Exclude diagnostic file I/O from the measured interval.
s=s.replace('auto q = auditFile', 'auto ioStart=std::chrono::steady_clock::now(); auto q = auditFile').replace('<<v.clamped<<"\\n";\n }','<<v.clamped<<"\\n";\n }\n q.close(); apMicroseconds-=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-ioStart).count();')
inject('CountIteration++;',r'''
  static auto it = auditFile("iterations.csv");
  it<<CountIteration<<","<<Environment->GetTime().GetDoubleTime();
  for(int j=0;j<NumInputDendrite;++j)
   it<<","<<DendriteLength[j]<<","<<NumSynapse[j]<<","<<TimeOfMaxIterSomaAmp[j]<<","<<MaxIterSomaAmp[j]
     <<","<<InitialSomaPotential[j]<<","<<DendStatus[j]<<","<<SynapseStatus[j];
  it<<std::endl;
''')
inject('SomaNeuronAmplitude(0, 0) += soma->SumPotential(0, 0);\n  }',(here/'observe.inc').read_text(encoding='utf8'))
Path('Observed'+f).write_text(s,encoding='utf8')
Path('ap.ninja').write_text('include CMakeFiles/rules.ninja\n'+e+'\n',encoding='utf8')

