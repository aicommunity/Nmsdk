"""Build a test-only historical traversal of the real PulseLib graph, with per-iteration traces."""

from check import getexe
from variant import compile_units, source

order = r"""
 if (std::getenv("IRIS_SOMA_FIRST") && StructureBuildMode==2)
 {
  for(int i=0;i<num_soma;++i)
   SetComponentPosition(std::string("Soma")+sntoa(i+1),position++);
  for(int i=0;i<num_soma && static_cast<size_t>(i)<NumDendriteMembranePartsVec.size();++i)
   for(int j=1;j<=NumDendriteMembranePartsVec[i];++j)
    SetComponentPosition(std::string("Dendrite")+sntoa(i+1)+"_"+sntoa(j),position++);
  if(!LTMembraneClassName->empty()) SetComponentPosition("LTMembrane",position++);
  if(GetLTZone()) SetComponentPosition(GetLTZone()->GetName(),position++);
  refreshIndex();
  return;
 }
"""

trace = r"""
  if(const char *file=std::getenv("IRIS_TRAIN_TRACE")){
   static std::ofstream out(file);
   out<<std::setprecision(17)<<EpochCur<<","<<CountIteration+1<<","<<StartIterTime<<","<<Environment->GetTime().GetDoubleTime()<<","<<CanChangeDendLength;
   for(int i=0;i<5;++i){
    const auto terminal=Neuron->GetComponentL<NPulseMembrane>("Dendrite"+sntoa(i+1)+"_"+sntoa(DendriteLength[i]),true);
    int active=0,actual=0;
    for(int k=0;k<terminal->GetNumComponents();++k) {
     auto sy=dynamic_pointer_cast<NPulseSynapseCommon>(terminal->GetComponentByIndex(k));
     if(sy && sy->GetName().find("ExcSynapse")==0){
      ++actual;
      if(sy->IsInit() && sy->GetActivity() && sy->Input.IsConnected()) ++active;
     }
    }
    out<<","<<InputPattern[i]<<","<<DendriteLength[i]<<","<<NumSynapse[i]<<","<<InitialSomaPotential[i]<<","<<MaxIterSomaAmp[i]
       <<","<<TimeOfMaxIterSomaAmp[i]<<","<<Dissynchronization[i]<<","<<DendStatus[i]<<","<<SynapseStatus[i]<<","<<actual<<","<<active;
   }
   out<<",";
   for(int j=0;j<Neuron->GetNumComponents();++j)out<<Neuron->GetComponentByIndex(j)->GetName()<<" ";
   out<<std::endl;
  }
"""


def patch(text, marker, replacement):
    assert text.count(marker) == 1, marker
    return text.replace(marker, replacement)


def units():
    neuron = source("NPulseNeuron")
    start = neuron.index("void NPulseNeuron::UpdateComputationOrder")
    neuron = neuron[:start] + patch(
        neuron[start:], " int position = 0;\n", " int position = 0;\n" + order
    )
    learner = source("NNeuronLearner")
    learner = patch(
        learner,
        "  CountIteration++;\n  ++completedPresentations_;",
        trace + "\n  CountIteration++;\n  ++completedPresentations_;",
    )
    learner = patch(
        learner,
        " return raw_length;",
        """ if(std::getenv("IRIS_WINDOW_1333") && time_step==2000 && spikes_frequency==1.5)
  return 1331.5 / 2000.0; // 1332 elapsed intervals plus the first sample
 return raw_length;""",
    )
    return {
        "NPulseNeuron": "#include <cstdlib>\n" + neuron,
        "NNeuronLearner": "#include <cstdlib>\n#include <fstream>\n#include <iomanip>\n"
        + learner,
    }


if __name__ == "__main__":
    getexe("head")
    compile_units("training", units())
