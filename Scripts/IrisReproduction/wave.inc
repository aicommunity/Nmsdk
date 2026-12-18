  if(ExperimentMode && ExperimentNum==1 && std::getenv("IRIS_WAVE")) {
   static auto log=[](const char *name) {
    std::ofstream s(std::string(std::getenv("IRIS_WAVE"))+"/"+name);
    s<<std::setprecision(17);return s;
   };
   static auto trace=log("trace.csv");
   static int tick=0;
   static std::vector<NPulseMembrane*> parts;
   static std::vector<NPulseSynapseCommon*> synapses;
   if(!tick) {
    auto params=log("structure.csv");
    params<<"i,j,k,R,C,weight,ready,init,active,connected\n";
    trace<<"tick,time,ltz,spike,total";
    for(int i=0;i<5;i++){
     trace<<",src"<<i+1<<",soma"<<i+1;
     for(int j=DendriteLength[i];j>=1;j--) {
      auto seg=Neuron->GetComponentL<NPulseMembrane>("Dendrite"+sntoa(i+1)+"_"+sntoa(j),true);
      parts.push_back(seg.Get());
      auto ch=seg->GetComponentL<NPulseChannel>("ExcChannel",true);
      params<<i+1<<","<<j<<",0,"<<ch->Resistance.GetData()<<","<<ch->Capacity.GetData()<<",,"<<ch->IsReady()<<","<<ch->IsInit()<<","<<ch->GetActivity()<<",\n";
      if(j==DendriteLength[i]) for(int k=1;k<=NumSynapse[i];k++){
       auto sy=seg->GetComponentL<NPulseSynapseCommon>("ExcSynapse"+sntoa(k),true);
       synapses.push_back(sy.Get());
       params<<i+1<<","<<j<<","<<k<<","<<sy->Resistance.GetData()<<",,"<<sy->Weight.GetData()<<","<<sy->IsReady()<<","<<sy->IsInit()<<","<<sy->GetActivity()<<","<<sy->Input.IsConnected()<<"\n";
      }
     }
    }
    for(auto sy:synapses)trace<<",input,transmitter,conductance";
    for(auto seg:parts)trace<<","<<seg->GetName();
    trace<<"\n";
   }
   auto zone=Neuron->GetComponentL<NLTZone>("LTZone",true);
   trace<<++tick<<","<<Environment->GetTime().GetDoubleTime()<<","<<zone->Potential.GetData()<<","<<zone->Output(0,0)<<","<<SomaNeuronAmplitude(0,0);
   for(int i=0;i<5;i++)trace<<","<<Generators[i]->Output(0,0)<<","<<SomaNeuronAmplitude(i+1,0);
   struct Inspector : NPulseSynapseCommon { static auto field(){return &Inspector::PreOutput;} };
   for(auto sy:synapses)trace<<","<<(sy->Input->GetSize()?sy->Input(0,0):0)<<","<<(sy->*Inspector::field()).GetData()<<","<<sy->Output(0,0);
   for(auto seg:parts)trace<<","<<seg->SumPotential(0,0);
   trace<<"\n";
  }
