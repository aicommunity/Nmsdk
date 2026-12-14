class TrialNeuron final : public NPulseNeuron {
public:
 UProperty<bool, TrialNeuron, ptPubParameter> UseElementDefaults{"UseElementDefaults",this,&TrialNeuron::SetUseElementDefaults};
 UProperty<double, TrialNeuron, ptPubParameter> MembraneCapacity{"MembraneCapacity",this,&TrialNeuron::SetMembraneCapacity};
 UProperty<double, TrialNeuron, ptPubParameter> SynapseDissociationTC{"SynapseDissociationTC",this,&TrialNeuron::SetSynapseDissociationTC};
 unsigned builds=0;
 TrialNeuron* New() override {return new TrialNeuron;}
 bool ADefault() override {
  if(!NPulseNeuron::ADefault())return false;
  UseElementDefaults=false;
  MembraneCapacity=0.;
  SynapseDissociationTC=0.;
  return true;
 }
 bool ABuild() override {
  if(!NPulseNeuron::ABuild())return false;
  ++builds;
  ApplyElementDefaults();
  return true;
 }
 // METHODS
};
// FACTORY
{
 // TABLE
 UEPtr<TrialNeuron> seed=new TrialNeuron;
 seed->SetName("TrialDefaults");
 seed->Default();
 UploadClass("TrialDefaults",seed);
 FILE* dest=std::fopen(".lab/fast-cells/events.csv","w");
 if(!dest)throw 1;
 std::fprintf(dest,"name,variant,phase,builds,enabled,parent_capacity_F,parent_dissociation_s,membrane,child,applied\n");
 for(auto row:kFast)for(int mode=0;mode<4;++mode){
  auto trial=dynamic_pointer_cast<TrialNeuron>(storage->TakeObject("TrialDefaults"));
  if(!trial)throw 2;
  trial->LTMembraneClassName="";
  trial->MembraneClassName="NPMembraneBio";
  trial->LTZoneClassName="NPulseLTZoneThreshold";
  auto record=[&](const char* phase){
   for(auto m:trial->Membranes){
    auto membrane=dynamic_cast<NPulseMembrane*>(m);
    if(!membrane || m->GetName()=="LTMembrane")continue;
    auto emit=[&](std::string child,double value){
     std::fprintf(dest,"%s,%d,%s,%u,%d,%.17g,%.17g,%s,%s,%.17g\n",
       row.name,mode,phase,trial->builds,int(trial->UseElementDefaults.GetData()),
       trial->MembraneCapacity.GetData(),trial->SynapseDissociationTC.GetData(),
       std::string(m->GetName()).c_str(),child.c_str(),value);
    };
    for(std::string prefix:{"Exc","Inh"}){
     auto channel=prefix+"Channel";
     UEPtr<UContainer> obj=membrane->GetComponent(channel,true);
     if(auto c=dynamic_cast<NPulseChannel*>((UContainer*)obj))emit(channel,c->Capacity.GetData());
     int count=prefix=="Exc"?int(membrane->NumExcitatorySynapses):int(membrane->NumInhibitorySynapses);
     for(int i=1;i<=count;++i){
      auto synapse=prefix+"Synapse"+sntoa(i);
      UEPtr<UContainer> s=membrane->GetComponent(synapse,true);
      if(auto sy=dynamic_cast<NPulseSynapse*>((UContainer*)s))emit(synapse,sy->DissociationTC.GetData());
     }
    }
   }
  };
  auto configure=[&](){
   trial->UseElementDefaults=true;
   trial->SynapseDissociationTC=row.dissoc;
   trial->MembraneCapacity=row.cap;
  };
  if(mode==3)configure();
  if(!trial->Build())throw 3;
  trial->LTZone->Threshold=0.0117;
  record("first");
  if(mode==1 || mode==2)configure();
  if(mode==2)trial->ApplyElementDefaults();
  else if(!trial->Build())throw 4;
  trial->LTZone->Threshold=0.0117;
  record("prototype");
  std::string key="Trial"+std::string(row.name)+sntoa(mode);
  UploadClass(key,trial);
  trial=dynamic_pointer_cast<TrialNeuron>(storage->TakeObject(key));
  if(!trial)throw 5;
  record("taken");
  if(!trial->Build())throw 6;
  record("instance");
 }
 std::fclose(dest);
}
