// Sketch of the observed graph: two synapses expose copies of their inputs.
// One channel receives those levels; the other test uses only SynapticInputs.
inline int channelTiming(std::ostream &out,const std::string &mode) {
    using namespace NMSDK;
    auto visit=[&](auto action) {
        auto model=GetModelLock(0);
        auto channel=[&](const char *name) -> UContainer* {
            auto n=model->GetComponent(name);
            if(!n)return nullptr;
            auto m=n->GetComponent("Dendrite1_1");
            if(!m)return nullptr;
            return m->GetComponent("ExcChannel");
        };
        auto p=dynamic_cast<NPulseSynChannel*>(channel("Sequential"));
        auto c=dynamic_cast<NContinuesSynChannel*>(channel("Midpoint"));
        return p && c && action(*p,"P") && action(*c,"C");
    };
    if(mode=="limits") {
        out<<"type\tproperty\tvalue\trejected\tunchanged\tready\n";
        return visit([&](auto &s,const char *name) {
            for(auto key:{"SecretionTC","DissociationTC","PulseAmplitude","SynapseResistance"}) {
                for(std::string kind:{"zero","negative","nan","infinity"}) {
                    const double v=kind=="zero"?0.:kind=="negative"?-.001:kind=="nan"?
                        std::numeric_limits<double>::quiet_NaN():std::numeric_limits<double>::infinity();
                    const std::string k=key;
                    auto &p=k=="SecretionTC"?s.SecretionTC:k=="DissociationTC"?s.DissociationTC:
                            k=="PulseAmplitude"?s.PulseAmplitude:s.SynapseResistance;
                    const double saved=p.GetData();
                    bool rejected=false;
                    try {p=v;} catch(const UIProperty::EPropertySetterFail&){rejected=true;}
                    out<<name<<'\t'<<key<<'\t'<<kind<<'\t'<<rejected<<'\t'<<(saved==p.GetData())
                       <<'\t'<<s.IsReady()<<'\n';
                    if(saved!=p.GetData())p=saved;
                    s.Build();
                }
            }
            return out.good();
        })?0:88;
    }
    out<<"cycle\thz\ttick\ttype\tready\titems\tports\tcount\tinput1\tinput2\tport_sum\tdrive\tstate1\tstate2"
          "\tpotential\treported_S\ttau_s\trise_s\tdecay_s\trise_ticks\tdecay_ticks\tlast_S\n";
    int cycle=0;
    for(int hz:{2000,2000,20000,8000,2000}) {
        {
            auto model=GetModelLock(0);
            if(!model->SetGlobalTimeStep(hz))return 89;
        }
        if(MEnv_Reset(0,nullptr)!=RDK_SUCCESS)return 90;
        for(int tick=0;tick<=hz/200;++tick) {
            if(tick && mode=="change" && !visit([&](auto &s,const char*) {
                if(tick==2)s.SecretionTC=cycle%2?.001:.002;
                if(tick==hz/1000+1)s.DissociationTC=cycle%2?.005:.003;
                return true;
            }))return 91;
            if(tick && MEnv_Calculate(0,nullptr)!=RDK_SUCCESS)return 92;
            if(!visit([&](auto &s,const char *name) {
                if(!s.IsInit() || !s.Output->GetSize() || s.TimeStep.GetData()!=hz)return false;
                const auto &v=s.PreOutput.GetData();
                double ports=0.;
                for(auto &m:s.SynapticInputs.GetData())if(m.GetSize())ports+=m(0,0);
                auto input=[&](size_t i) {
                    if(s.ChannelInputs->size()<=i || !s.ChannelInputs[i].GetSize())return -1.;
                    return s.ChannelInputs[i](0,0);
                };
                out<<cycle<<'\t'<<hz<<'\t'<<tick<<'\t'<<name<<'\t'<<s.IsReady()<<'\t'
                   <<s.ChannelInputs->size()<<'\t'<<s.SynapticInputs->size()<<'\t'
                   <<s.NumConnectedSynapsis.GetData()<<'\t'<<input(1)<<'\t'<<input(2)<<'\t'
                   <<ports<<'\t'<<s.SumChannelInput(0,0)<<'\t'<<(v.empty()?0.:v[0])<<'\t'
                   <<(v.size()>1?v[1]:0.)<<'\t'<<s.Output(0,0)<<'\t'<<s.SumSynapticInput(0,0)<<'\t'
                   <<s.TimeConstant.GetData()<<'\t'<<s.SecretionTC.GetData()<<'\t'<<s.DissociationTC.GetData()
                   <<'\t'<<s.VSecretionTC<<'\t'<<s.VDissociationTC<<'\t'<<s.GetSynOutput()<<'\n';
                return out.good();
            }))return 93;
        }
        ++cycle;
    }
    return 0;
}
