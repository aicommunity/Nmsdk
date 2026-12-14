for(int mode=0;mode<4;++mode){
 UEPtr<NPulseNeuron> cell;
 if(mode==0){
  // PARENT
 }else if(mode==1){
  // ARCHIVE
 }else{
  cell=dynamic_pointer_cast<NPulseNeuron>(storage->TakeObject("MODERN"));
  if(!cell || !cell->Build())throw 10;
  if(mode==3){
   for(auto raw:cell->Membranes){
    auto part=dynamic_cast<NPulseMembrane*>(raw);
    if(!part || raw->GetName()=="LTMembrane")continue;
    for(std::string side:{"Exc","Inh"}){
     auto channel=dynamic_pointer_cast<NPulseChannel>(part->GetComponent(side+"Channel",true));
     auto synapse=dynamic_pointer_cast<NPulseSynapse>(part->GetComponent(side+"Synapse1",true));
     if(!channel || !synapse)throw 11;
     // CONFIGURE
    }
   }
  }
 }
 record("PROFILE",mode,cell,"prototype");
 std::string key="PackTrialPROFILE"+sntoa(mode);
 UploadClass(key,cell);
 cell=dynamic_pointer_cast<NPulseNeuron>(storage->TakeObject(key));
 if(!cell)throw 12;
 record("PROFILE",mode,cell,"taken");
 if(!cell->Build())throw 13;
 record("PROFILE",mode,cell,"instance");
 cell->Init();
 if(!cell->IsInit() || !cell->Reset())throw 14;
 for(int child=0;child<cell->GetNumComponents();++child)
  if(!cell->GetComponentByIndex(child)->IsInit())throw 15;
 record("PROFILE",mode,cell,"reset");
}
