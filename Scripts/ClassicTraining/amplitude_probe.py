"""Generate a separate diagnostic target from a configured Release Ninja build.
The ordinary targets and their source files remain unchanged.
Run in the build directory with the source root as argument, then
ninja -f amp-probe.ninja -j 4 runtime/Release/AmplitudeProbe.exe
"""
from pathlib import Path
import re,sys
core=Path(sys.argv[1]).resolve()/'Libraries/Nmsdk-PulseLib/Core'
n=Path('build.ninja').read_text(encoding='utf8')
edges=[e for e in n.split('\n\n') if re.search(r'^build (?:.*NNeuron(?:Trainer|Learner).cpp.obj|lib\\Release\\Nmsdk-PulseLib.core.lib|runtime\\Release\\NeuroModelerConsole.exe): ',e,re.M)]
assert len(edges)==4
e='\n\n'.join('build '+z.split('\nbuild ')[-1].removeprefix('build ') for z in edges)
e=re.sub(r' \|\| [^\n]+','',e)
e=re.sub(r'  POST_BUILD = .*','  POST_BUILD = cd .',e)
e=e.replace('  INCLUDES = ','  INCLUDES = -I"'+str(core)+'" ').replace('Nmsdk-PulseLib.core.lib','AmplitudeProbe.lib').replace('NeuroModelerConsole.exe','AmplitudeProbe.exe')
for name in ['NNeuronTrainer','NNeuronLearner']:
    f=name+'.cpp'
    e=e.replace(f+'.obj','Probe'+f+'.obj').replace(str(core).replace(':','$:')+'\\'+f,'Probe'+f)
    s=(core/f).read_text(encoding='utf-8-sig')
    s='#include <fstream>\n#include <iomanip>\n'+s
    if name=='NNeuronTrainer':
        pos=s.index('PreviousSynapseAmplitudeDifference[i] = error;')
        s=s[:pos]+r'''
            static std::ofstream trace("iterations.csv");
            trace << std::setprecision(17) << Environment->GetTime().GetDoubleTime() << "," << i+1 << ","
                  << SynapseNum[i] << "," << InitialDendritePotential[i] << "," << max_iter_dend_amp[i]
                  << "," << action << std::endl;
            '''+s[pos:]
        pos=s.index('Output = ltzone->Output;',s.index('bool NNeuronTrainer::ACalculate'))+len('Output = ltzone->Output;')
        s=s[:pos]+r'''
     // One Subject per disposable project. Stimulate the trained model
     // through its real pulse sources. Each window lasts 0.6 s at 2 kHz.
     if (!IsNeedToTrain && generators.size()==5) {
         static std::ifstream patterns("patterns.txt");
         static std::ofstream out("response.csv");
         static int tick=0,row=0,rises=0;
         static double peak=0,previous=0,first=-1,segment[5]={};
         static bool done=false;
         if(!done && tick==0) {
             double x[5];
             if(!(patterns>>row>>x[0]>>x[1]>>x[2]>>x[3]>>x[4])) done=true;
             else {
                 neuron->Reset();
                 for(int j=0;j<5;++j) {
                     generators[j]->Delay=0.1+x[j];
                     generators[j]->Reset();
                     segment[j]=0.;
                 }
                 peak=previous=0.; rises=0; first=-1.;
             }
         }
         if(!done && tick>2) {
             if (SomaNeuronAmplitude(0,0)>peak) peak=SomaNeuronAmplitude(0,0);
             for(int j=0;j<5;++j)
                 if(SomaNeuronAmplitude(j+1,0)>segment[j]) segment[j]=SomaNeuronAmplitude(j+1,0);
             if(Output(0,0)>0. && previous<=0.) {
                 if(!rises) first=tick/2000.;
                 ++rises;
             }
             previous=Output(0,0);
         }
         if(!done && ++tick==1200) {
             out << std::setprecision(17) << row << "," << peak << "," << rises << "," << first;
             for(double v:segment) out << "," << v;
             out << std::endl;
             tick=0;
         }
     }
''' +s[pos:]
    else:
        pos=s.index('AmpDifference[num] = dt;',s.index('bool NNeuronLearner::ChangeSynapseStatus'))
        s=s[:pos]+r'''
 static std::ofstream trace("learner.csv");
 trace << std::setprecision(17) << Environment->GetTime().GetDoubleTime()<<","<<num+1<<","
       <<NumSynapse[num]<<","<<InitialSomaPotential[num]<<","<<MaxIterSomaAmp[num]
       <<","<<SynapseStatus[num]<<","<<DendStatus[num]<<","<<AmpDifference[num]<<std::endl;
 '''+s[pos:]
    Path('Probe'+f).write_text(s,encoding='utf8')
Path('amp-probe.ninja').write_text('include CMakeFiles/rules.ninja\n'+e+'\n',encoding='utf8')
