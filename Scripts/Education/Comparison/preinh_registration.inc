{
 UEPtr<TrialNeuron> seed=new TrialNeuron;
 seed->SetName("TrialDefaults");
 seed->Default();
 UploadClass("TrialDefaults",seed);
 FILE* dest=std::fopen(".lab/preinh-registration/events.csv","w");
 if(!dest)throw 1;
 std::fprintf(dest,"version,mode,phase,builds,property,value\n");
 const char* names[]={"02c89326bd","8c04814f74","current","selected"};
 for(int mode=0;mode<4;++mode){
  const char* version=names[mode];
  auto record=[&](UEPtr<NPulseNeuron> trial,const char* phase){
   auto ext=dynamic_pointer_cast<TrialNeuron>(trial);
   unsigned builds=ext?ext->builds:0;
   // EMIT
  };
  UEPtr<NPulseNeuron> cell;
  if(mode==0){
   UEPtr<TrialNeuron> replayCell;
   // BEFORE
   cell=replayCell;
  }else if(mode==1){
   UEPtr<TrialNeuron> replayCell;
   // AFTER
   cell=replayCell;
  }else{
   cell=dynamic_pointer_cast<NPulseNeuron>(storage->TakeObject("NSPNeuronGenPreinh2_5"));
   if(!cell || !cell->Build())throw 10;
   record(cell,"first");
   if(mode==3){
    for(auto raw:cell->Membranes){
     auto m=dynamic_cast<NPulseMembrane*>(raw);
     if(!m || raw->GetName()=="LTMembrane")continue;
     for(std::string side:{"Exc","Inh"}){
      auto c=dynamic_pointer_cast<NPulseChannel>(m->GetComponent(side+"Channel",true));
      auto s=dynamic_pointer_cast<NPulseSynapse>(m->GetComponent(side+"Synapse1",true));
      if(!c || !s)throw 11;
      c->Capacity=2.5e-10;
      s->DissociationTC=.002;
     }
    }
   }
  }
  record(cell,"prototype");
  std::string key="TrialFastPreinh"+sntoa(mode);
  UploadClass(key,cell);
  cell=dynamic_pointer_cast<NPulseNeuron>(storage->TakeObject(key));
  if(!cell)throw 12;
  record(cell,"taken");
  if(!cell->Build())throw 13;
  record(cell,"instance");
  cell->Init();
  if(!cell->IsInit() || !cell->Reset())throw 14;
  for(int child=0;child<cell->GetNumComponents();++child)
   if(!cell->GetComponentByIndex(child)->IsInit())throw 15;
  record(cell,"reset");
 }
 std::fclose(dest);
}
