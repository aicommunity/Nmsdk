"""Build a C17R-only observer in a private directory. No edits to the release binary."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_c17r_history as history

OBSERVER = r'''
    const QByteArray mode=qgetenv("TL_PROBE");
    std::ofstream observation;
    std::vector<std::pair<int,UEPtr<NPulseSynapseCommon>>> observedContacts;
    void observe(double input,double output) {
        if(tick>=1600)return;
        if(!observation.is_open()){
            Require(trace && (mode=="shift" || mode=="free" || mode=="observe"),"timing_mode");
            observation.open(trace->fileName().toStdString()+".csv");
            observation << std::setprecision(17)
              << "index,tick,source,receiver,neural,potential,threshold,zone";
            if(paths.empty()){
                const auto n=fitted["request"].toObject()["length"].toInt();
                for(int j=1;j<=n;++j){
                    auto part=neuron->GetComponentL<NPulseMembrane>("Dendrite1_"+std::to_string(j),true);
                    if(!part)continue;
                    for(int i=1;i<=part->NumExcitatorySynapses.GetData();++i){
                        auto syn=part->GetComponentL<NPulseSynapseCommon>("ExcSynapse"+std::to_string(i),true);
                        if(!syn || syn->Input.GetDataSources().empty())continue;
                        observedContacts.emplace_back(j,syn);
                        observation << ",in" << j << "_" << i << ",pre" << j << "_" << i
                                    << ",out" << j << "_" << i << ",section" << j << "_" << i;
                    }
                }
                Require(!observedContacts.empty(),"timing_contacts");
            }else{
                observation << ",stem";
                int i=0;
                for(const auto& line:paths) {
                    ++i;
                    observation << ",a" << i << ",b" << i << ",in" << i
                                << ",pre" << i << ",out" << i << ",soma" << i;
                }
            }
            observation << '\n';
        }
        observation << index << ',' << tick << ',' << input << ',' << output << ','
                    << zone->GetNeuralPotential() << ',' << zone->Potential.GetData() << ','
                    << zone->Threshold.GetData() << ',' << Scalar(zone->Output.GetData());
        auto sample=[&](auto syn,auto section) {
            observation << ',' << Scalar(syn->Input.GetData()) << ',' << syn->GetPreOutputForAudit()
                        << ',' << Scalar(syn->Output.GetData()) << ',' << Scalar(section->SumPotential.GetData());
        };
        if(!paths.empty()) {
            observation << ',' << Scalar(stem->Output.GetData());
            for(const auto& line:paths) {
                observation << ',' << Scalar(line.delay1->Output.GetData()) << ','
                            << Scalar(line.delay2->Output.GetData());
                sample(line.contact,line.soma);
            }
        }
        for(const auto& item:observedContacts)
            sample(item.second,neuron->GetComponentL<NPulseMembrane>("Dendrite1_"+std::to_string(item.first),true));
        observation << '\n';
        if(tick==1599)observation.flush();
        Require(bool(observation),"timing_write");
    }
'''


def instrument(s):
    s = history.instrument(s)

    def edit(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError('unexpected version: '+old)
        s = s.replace(old, new)
    edit('#include <iomanip>', '#include <iomanip>\n#include <fstream>')
    edit('    ~Session(){', OBSERVER+'\n    ~Session(){\n        observedContacts.clear();')
    edit('if(!tick)begin(pattern,pass?r.threshold:.99);',
         'if(!tick)begin(pattern,mode=="free" ? .99 : r.threshold);')
    edit('if(out>0 && !high)events.append(tick);',
         'observe(r.stimulus,out);\n        if(out>0 && !high)events.append(tick);')
    # Matched shift-only control. Preserve the four-pulse spacing and add no fifth input.
    edit('const int offset=index>=2;\n        if(offset', 'const int offset=index>=2 && mode!="shift";\n        if(offset')
    edit('(!i && offset ? 100 : ticks[i]-(i?ticks[i-1]:0))/20000.',
         '(!i && index>=2 ? (offset ? 100 : ticks[0]+100) : ticks[i]-(i?ticks[i-1]:0))/20000.')
    edit('const int offset=index>=2;\n            Require', 'const int offset=index>=2 && mode!="shift";\n            Require')
    edit('pattern[onsets-offset]+100*offset', 'pattern[onsets-offset]+100*int(index>=2)')
    if 'bool physicalFormat=' in s:
        edit('data.GetRows()==4+int(index>=2)', 'data.GetRows()==4+int(index>=2 && mode!="shift")')
    edit('onsets==4+int(index>=2)', 'onsets==4+int(index>=2 && mode!="shift")')
    edit('{"history_ticks",100}', '{"history_ticks",mode=="shift" ? 0 : 100},{"timing_probe",QString::fromUtf8(mode)}')
    return s


if __name__ == '__main__':
    history.build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),
                  str(Path(sys.argv[3]).resolve()), transform=instrument)
