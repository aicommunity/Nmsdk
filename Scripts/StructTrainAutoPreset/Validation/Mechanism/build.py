"""Run in the existing III Release directory after generating ap.ninja."""
from pathlib import Path
import re, subprocess, sys
here=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(here.parent/'probe.py'),'../..'],check=True)
graph=Path('ap.ninja').read_text('utf8').replace('APValidation','Mechanism')
core=Path('../../Libraries/Nmsdk-PulseLib/Core').resolve()
s=Path('ObservedNNeuronLearner.cpp').read_text('utf8')
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
replace('static int apBuilds=0;', '''static int apBuilds=0;
static const std::string mechanismMode=std::getenv("AP_VARIANT")?std::getenv("AP_VARIANT"):"native";''')
replace('if(reuse) return true;', 'if(reuse && mechanismMode=="native") return true;')
replace('  DendriteLength.SetDataDirect(lengths);',r'''
  // One intervention before graph construction. Keep analytical estimates intact.
  if(mechanismMode=="D" || mechanismMode=="DS" || mechanismMode=="DT" || mechanismMode=="DSstrong" || mechanismMode=="partial"){
   for(int i=0;i<n;++i){
    if(mechanismMode!="partial") lengths[i]=int(rec.recomDendriteLength[i]);
    synapses[i]=(mechanismMode=="DS" || mechanismMode=="DSstrong")?std::max(1,norm.details[i].n):1;
    target_r[i]=target_c[i]=0;
    ref_amp[i]=lengths[i]==1 ? 0.0 : (mechanismMode=="DT"?norm.details[i].ampRef:0.01578144118389202);
   }
  }
  DendriteLength.SetDataDirect(lengths);''')
replace('AutoPresetContacts.SetDataDirect(synapses);','AutoPresetContacts.SetDataDirect(mechanismMode=="DS"?std::vector<int>(n,1):synapses);')
replace('namespace NMSDK {','''namespace NMSDK {
NPulseChannel* trackedChannel=nullptr;
int exposure=0;
bool square=false;''')
replace('static auto wave = auditFile("wave.csv");','''static auto wave = auditFile("wave.csv");
   static auto segment = auditFile("segment.csv");''')
replace('LTZThreshold=phase==1',r'''      if(mechanismMode=="unit" || mechanismMode=="square"){
       trackedChannel=Neuron->GetComponentL<NPulseMembrane>(MakeLearnerDendriteName(1,1),true)->GetComponentL<NPulseChannel>("ExcChannel",true).operator->();
       square=mechanismMode=="square";exposure=0;
      }
      LTZThreshold=phase==1''')
replace('wave<<phase',r'''     if(phase==1 && trackedChannel) {
      auto seg=Neuron->GetComponentL<NPulseMembrane>(MakeLearnerDendriteName(1,1),true);
      segment<<tick<<","<<Generators[0]->Output(0,0)<<","<<seg->SumPotential(0,0)<<","<<SomaNeuronAmplitude(1,0)<<std::endl;
     }
     wave<<phase''')
Path('MechanismLearner.cpp').write_text(s,'utf8')
graph=graph.replace('ObservedNNeuronLearner.cpp','MechanismLearner.cpp')
f='NPulseChannel.cpp'
source=(core/f).read_text('utf-8-sig')
source='#include <fstream>\n#include <iomanip>\n#include <cstdlib>\n'+source
source=source.replace('bool NPulseChannel::ACalculate2(void)',r'''extern NPulseChannel *trackedChannel;
extern int exposure;
extern bool square;
bool NPulseChannel::ACalculate2(void)''')
source=source.replace(' double Ti(0.0),sum_u(0.0);',r''' double Ti(0.0),sum_u(0.0);
 const double gActual=G;
 const double before=*out;
 if(this==trackedChannel) {
  ++exposure;
  if(square) G=(exposure==289 || exposure==290)?1./86e6:0.;
 }''')
source=source.replace(' *out+=(channel_input-(*out)*sum_u)/(Ti*TimeStep);',r''' *out+=(channel_input-(*out)*sum_u)/(Ti*TimeStep);
 if(this==trackedChannel) {
  static std::ofstream outFile(std::string(std::getenv("AP_RUN"))+"/channel.csv");
  outFile<<std::setprecision(17)<<exposure<<","<<gActual<<","<<G<<","<<channel_input<<","<<before<<","<<*out<<","<<Ti<<","<<sum_u<<std::endl;
 }''')
assert 'outFile<<' in source and '++exposure;' in source
Path('MechanismChannel.cpp').write_text(source,'utf8')
edge,=[e for e in Path('build.ninja').read_text('utf8').split('\n\n') if re.search('^build .*'+re.escape(f)+r'\.obj: ',e,re.M)]
edge='build '+edge.split('\nbuild ')[-1].removeprefix('build ')
edge=re.sub(r' \|\| [^\n]+','',edge).replace('  INCLUDES = ','  INCLUDES = -I"'+str(core)+'" ')
graph+='\n'+edge.replace(str(core).replace(':','$:')+'\\'+f,'MechanismChannel.cpp')+'\n'
Path('mechanism.ninja').write_text(graph.replace(f+'.obj','MechanismChannel.cpp.obj'),'utf8')
