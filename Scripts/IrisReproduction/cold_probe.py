"""Add observations only, leaving the production compatibility switch in charge."""

from check import getexe
from training_build import patch, trace
from variant import compile_units, source


def instrument():
    code = source("NNeuronLearner")
    marker = "  CountIteration++;\n  ++completedPresentations_;"
    code = patch(code, marker, trace + "\n" + marker)
    marker = "    Neuron->TrainingPattern = InputPattern;"
    code = patch(
        code,
        marker,
        r"""
  if(const char *file=std::getenv("IRIS_STOP_TRACE")){
   std::ofstream out(file);
   out << std::setprecision(17) << Environment->GetTime().GetDoubleTime()
       << "," << CountIteration << "," << HistoricalCompatibility.GetData()
       << "," << TimeStep << "," << SpikesFrequency.GetData();
   for(int i=0;i<5;++i)out<<","<<Generators[i]->Delay.GetData();
   out<<std::endl;
  }
"""
        + marker,
    )
    return "#include <cstdlib>\n#include <fstream>\n#include <iomanip>\n" + code


if __name__ == "__main__":
    getexe("head")
    compile_units("panel", {"NNeuronLearner": instrument()})
