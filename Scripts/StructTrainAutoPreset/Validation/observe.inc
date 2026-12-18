// Diagnostic target only. One fresh console process, one Subject.
  {
   static auto log = auditFile("events.csv");
   static auto wave = auditFile("wave.csv");
   static auto physics = auditFile("graph.csv");
   static auto values = auditFile("channels.csv");
   const double now=Environment->GetTime().GetDoubleTime();
   static const double t0=now;
   static int phase=0, tick=0;
   static bool first=true;
   static const bool trained=IsNeedToTrain.GetData();
   const int count=NumInputDendrite.GetData();
   auto snapshot=[&](int state) {
    const int count=NumInputDendrite.GetData();
    for(int i=0;i<count;++i) {
     int total=0;
     for(int j=1;j<=DendriteLength[i];++j) {
      auto seg=Neuron->GetComponentL<NPulseMembrane>(MakeLearnerDendriteName(i+1,j),true);
      if(!seg) std::_Exit(31);
      auto c=seg->GetComponentL<NPulseChannel>("ExcChannel",true);
      if(!c) std::_Exit(32);
      physics<<state<<","<<i+1<<","<<j<<","<<DendriteLength[i]<<","<<NumSynapse[i]<<","<<InitialSomaPotential[i]
             <<","<<c->Resistance.GetData()<<","<<c->Capacity.GetData()<<","<<c->RestingResistance.GetData()<<","<<c->FBResistance.GetData();
      for(int k=1;;++k) {
       auto syn=seg->GetComponentL<NPulseSynapseCommon>("ExcSynapse"+sntoa(k),true);
       if(!syn) break;
       if(j==DendriteLength[i]) ++total;
       physics<<","<<syn->Resistance.GetData()<<","<<syn->Weight.GetData();
      }
      physics<<"\n";
     }
     auto extra=Neuron->GetComponentL<NPulseMembrane>(MakeLearnerDendriteName(i+1,DendriteLength[i]+1),true);
     if(extra || total!=NumSynapse[i]) {physics.flush(); std::_Exit(33);}
    }
    physics.flush();
   };
   if(first) {
    log<<"start,"<<t0<<","<<trained<<","<<UseAutoPreset.GetData()<<","<<apBuilds<<","<<apMicroseconds
       <<","<<CalculateMode.GetData()<<","<<LTZThreshold.GetData()<<","<<TimeStep.GetData()<<std::endl;
    snapshot(0);
    first=false;
    // Lifecycle tests use a separate process, never a measurement run.
    if(std::getenv("AP_TEST")) {
     std::string test=std::getenv("AP_TEST");
     if(test=="toggle") {
      UseAutoPreset=false;
      ForceRebuildStructure();
      snapshot(3);
      UseAutoPreset=true;
      ForceRebuildStructure();
      snapshot(4);
     }
     if(test=="reset") {Reset();snapshot(3);ForceRebuildStructure();snapshot(4);}
     if(test=="pattern") {
      auto saved=InputPattern.GetData();
      auto changed=saved;
      for(int i=0;i<5;++i) changed[i]=0.2;
      InputPattern=changed;
      ForceRebuildStructure();snapshot(3);
      InputPattern=saved;
      ForceRebuildStructure();snapshot(4);
     }
     if(test=="resize") {NumInputDendrite=4;ForceRebuildStructure();snapshot(3);}
     log<<"lifecycle,"<<apBuilds<<std::endl;
     std::_Exit(0);
    }
   }
   if(phase==0 && IsNeedToTrain.GetData() && now-t0>=100.0-1e-10) {
    snapshot(1);
    log<<"limit,"<<now<<std::endl;
    std::_Exit(0);
   }
   if(phase==0 && !IsNeedToTrain.GetData()) {
    // The automatic transition returned early on the preceding tick.
    log<<"stop,"<<(trained?now-1./TimeStep.GetData():t0)<<","<<LTZThreshold.GetData()<<std::endl;
    snapshot(1);
    phase=1;
   }
   if(phase) {
    if(tick==0) {
     Neuron->Reset();
     for(auto& g:Generators) g->Reset();
     LTZThreshold=phase==1 ? 100.0 : 0.0115;
     auto z=Neuron->GetComponentL<NLTZone>("LTZone");
     log<<"window,"<<phase<<","<<now<<","<<z->Threshold.GetData()<<std::endl;
    } else {
     wave<<phase<<","<<tick<<","<<now<<","<<Neuron->Output(0,0);
     for(int j=0;j<=count;++j)wave<<","<<SomaNeuronAmplitude(j,0);
     for(int i=0;i<count;++i)wave<<","<<Generators[i]->Output(0,0);
     wave<<"\n";
     if(phase==1) {
      for(int i=0;i<count;++i) {
       auto seg=Neuron->GetComponentL<NPulseMembrane>(MakeLearnerDendriteName(i+1,DendriteLength[i]),true);
       auto c=seg->GetComponentL<NPulseChannel>("ExcChannel",true);
       values<<tick<<","<<i+1<<","<<c->TimeConstant.GetData()<<"\n";
      }
     }
    }
    if(++tick==1334) {
     if(phase==2) {
      snapshot(2); wave.flush(); values.flush();
      log<<"end,"<<now<<","<<apBuilds<<std::endl;
      std::_Exit(0);
     }
     ++phase;tick=0;
    }
    return true;
   }
  }
