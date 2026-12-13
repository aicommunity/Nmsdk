   auto emit=[&](std::string name,double value){
    std::fprintf(dest,"%s,%d,%s,%u,%s,%.17g\n",row.name,mode,phase,trial->builds,name.c_str(),value);
   };
   emit("LTZone.Threshold",trial->LTZone->Threshold.GetData());
   for(auto m:trial->Membranes){
    auto membrane=dynamic_cast<NPulseMembrane*>(m);
    if(!membrane || m->GetName()=="LTMembrane")continue;
    std::string id=std::string(m->GetName())+".";
    for(std::string prefix:{"Exc","Inh"}){
     auto channel=prefix+"Channel";
     UEPtr<UContainer> obj=membrane->GetComponent(channel,true);
     auto c=dynamic_cast<NPulseChannel*>((UContainer*)obj);
     if(!c)throw 7;
     auto ch=id+channel+".";
     emit(ch+"Capacity",c->Capacity.GetData());
     emit(ch+"Resistance",c->Resistance.GetData());
     emit(ch+"RestingResistance",c->RestingResistance.GetData());
     emit(ch+"FBResistance",c->FBResistance.GetData());
     auto synapse=prefix+"Synapse1";
     UEPtr<UContainer> s=membrane->GetComponent(synapse,true);
     auto sy=dynamic_cast<NPulseSynapse*>((UContainer*)s);
     if(!sy)throw 8;
     auto syn=id+synapse+".";
     emit(syn+"SecretionTC",sy->SecretionTC.GetData());
     emit(syn+"DissociationTC",sy->DissociationTC.GetData());
     emit(syn+"Resistance",sy->Resistance.GetData());
     emit(syn+"InhibitionCoeff",sy->InhibitionCoeff.GetData());
     emit(syn+"UsePresynapticInhibition",sy->UsePresynapticInhibition.GetData());
    }
   }
