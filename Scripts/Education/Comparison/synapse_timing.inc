// Called only by the sequential education console. All changes happen
// between scheduler calls, with the model lock held for that change.
inline int synapseTiming(std::ostream &out,const char *mode) {
    using NMSDK::NPulseSynapse;
    auto get=[](UContainer &model) -> NPulseSynapse* {
        auto n=model.GetComponent("Sequential");
        if(!n)return nullptr;
        auto d=n->GetComponent("Dendrite1_1");
        if(!d)return nullptr;
        auto s=d->GetComponent("ExcSynapse1");
        return dynamic_cast<NPulseSynapse*>((UContainer*)s);
    };
    if(std::string(mode)=="limits") {
        out<<"parameter\tvalue\trejected\tunchanged\tready\n";
        for(auto name:{"SecretionTC","DissociationTC"}) {
            for(auto test:{"zero","negative","nan","infinity"}) {
                const std::string kind=test;
                const double value=kind=="zero"?0.:kind=="negative"?-.001:kind=="nan"?
                    std::numeric_limits<double>::quiet_NaN():std::numeric_limits<double>::infinity();
                auto model=GetModelLock(0);
                auto s=get(*model);
                if(!s || !s->IsReady())return 80;
                auto &p=std::string(name)=="SecretionTC"?s->SecretionTC:s->DissociationTC;
                const double prior=p.GetData();
                bool rejected=false;
                try {p=value;}
                catch(const UIProperty::EPropertySetterFail&){rejected=true;}
                out<<name<<'\t'<<test<<'\t'<<rejected<<'\t'<<(prior==p.GetData())<<'\t'<<s->IsReady()<<'\n';
                if(prior!=p.GetData())p=prior;
                s->Build();
            }
        }
        return out.good()?0:81;
    }
    out<<"cycle\thz\ttick\tinput\trise_s\tdecay_s\tready_before\tready_after\tstate\tconductance_S\n";
    int cycle=0;
    for(int hz:{2000,20000,8000,2000}) {
        {
            auto model=GetModelLock(0);
            if(!model->SetGlobalTimeStep(hz))return 82;
        }
        if(MEnv_Reset(0,nullptr)!=RDK_SUCCESS)return 83;
        for(int tick=1;tick<=hz/200;++tick) {
            bool before;
            {
                auto model=GetModelLock(0);
                auto s=get(*model);
                if(!s || !s->IsInit() || !s->IsReady() || s->TimeStep.GetData()!=hz)return 84;
                if(std::string(mode)=="change") {
                    if(tick==2)s->SecretionTC=cycle%2?.001:.002;
                    if(tick==hz/1000+1)s->DissociationTC=cycle%2?.005:.003;
                }
                before=s->IsReady();
            }
            if(MEnv_Calculate(0,nullptr)!=RDK_SUCCESS)return 85;
            auto model=GetModelLock(0);
            auto s=get(*model);
            if(!s || !s->Input.IsConnected() || !s->Input->GetSize() || !s->Output->GetSize())return 86;
            std::string rho;
            s->GetPropertyValue("PreOutput",rho);
            out<<cycle<<'\t'<<hz<<'\t'<<tick<<'\t'<<(*s->Input)(0,0)<<'\t'
               <<s->SecretionTC.GetData()<<'\t'<<s->DissociationTC.GetData()<<'\t'
               <<before<<'\t'<<s->IsReady()<<'\t'<<rho<<'\t'<<s->Output(0,0)<<'\n';
        }
        ++cycle;
    }
    return out.good()?0:87;
}
