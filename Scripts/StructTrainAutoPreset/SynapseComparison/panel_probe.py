"""Run after Validation/probe.py in the Release build directory."""
from pathlib import Path
src=Path('ObservedNNeuronLearner.cpp').read_text(encoding='utf8')
start=src.index('     Neuron->Reset();',src.index('static auto wave = auditFile'))
stop=src.index('     for(auto& g:Generators)',start)
src=src[:start]+'''     static std::ifstream samples(std::string(std::getenv("AP_RUN")) + "/panel.ini");
     if(phase%2) {
      for(int i=0;i<count;++i) {
       double t;
       if(!(samples>>t)) std::_Exit(55);
       Generators[i]->Delay = Delay + t;
      }
     }
     Neuron->Reset();
'''+src[stop:]
src=src.replace('LTZThreshold=phase==1 ?', 'LTZThreshold=phase%2 ?').replace('if(phase==2) {','if(phase==2*std::atoi(std::getenv("AP_TEST"))) {')
src=src.replace('if(std::getenv("AP_TEST")) {','if(false) {')
assert 'phase==2*std' in src
Path('PanelNNeuronLearner.cpp').write_text(src,encoding='utf8')
Path('panel.ninja').write_text(Path('ap.ninja').read_text().replace('ObservedNNeuronLearner','PanelNNeuronLearner').replace('APValidation','PanelValidation'),encoding='utf8')
