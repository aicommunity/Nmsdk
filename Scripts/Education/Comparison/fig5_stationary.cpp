// DC test at the channel boundary. Each input carries a separate conductance.
#include "rdk.h"
#include "NPulseChannelV01.h"
#include "Article2022.h"
#include <fstream>
#include <iomanip>
#include <cmath>
#include <iostream>

struct Channel: NMSDK::NPulseChannel {
    static bool tick(NPulseChannel& channel){return (channel.*(&Channel::ACalculate2))();}
    static bool initialize(NPulseChannel& channel){return (channel.*(&Channel::AReset))();}
};
int main(int argc,char** argv){
    if(argc!=4)return 2;
    std::ifstream in(argv[1]);
    std::ofstream out(argv[2]),raw(argv[3],std::ios::binary);
    out<<"id,Hz,steps,N,G_S,Rm,Cm,drive,tau_end_s,rho_end,channel_end,article_end,v01_end,article_v01_end\n"<<std::setprecision(17);
    int id,n,hz,count,done=0;
    double r,rm,cm,drive;
    NMSDK::NPulseMembrane owner;
    owner.Feedback.SetDataDirect(0.);
    while(in>>id>>r>>n>>rm>>cm>>drive>>hz>>count){
        if(r<=0 || n<=0 || rm<=0 || cm<=0 || drive!=-1 || count<=0 || hz<=0)return 3;
        Channel normal;
        NMSDK::NPulseChannelV01 legacy;
        // The two test channels are stack objects outside the container's child list.
        struct Disconnect {
            NMSDK::NPulseChannel &first,&second;
            ~Disconnect(){first.SetOwner(nullptr);second.SetOwner(nullptr);}
        } disconnect{normal,legacy};
        auto setup=[&](NMSDK::NPulseChannel& c){
            c.SetOwner(&owner);
            c.TimeStep.SetDataDirect(hz);
            c.Capacity=cm;c.Resistance=rm;c.RestingResistance=rm;c.FBResistance=rm;
            c.UseAverageSynapsis=false;c.UseAveragePotential=false;
            c.Type.SetDataDirect(0.);
            c.Output->Assign(1,1,0.);
            c.SumChannelInput->Assign(1,1,0.);
            c.SumSynapticInput->Assign(1,1,0.);
            c.ChannelInputs->resize(1);
            c.ChannelInputs[0].Assign(1,1,drive);
            c.SynapticInputs->resize(n);
            for(int i=0;i<n;++i)c.SynapticInputs[i].Assign(1,1,1./(r*rm));
            return Channel::initialize(c) && c.Output(0,0)==0.;
        };
        if(!setup(normal)||!setup(legacy))return 4;
        auto& c=normal;
        NMSDK::Article2022::Parameters p;
        p.Mode=1;p.ModelVariant=1;p.ZeroInitialChannels=true;
        p.MembraneResistance=rm;p.MembraneCapacity=cm;
        p.PositiveRestPotential=1.;p.NegativeRestPotential=drive;
        p.SynapseResistance=r*rm;p.Nsyn=n;
        NMSDK::Article2022::Neuron ref;
        if(!ref.reset(p))return 5;
        p.ModelVariant=2;p.Nd=4;
        NMSDK::Article2022::Neuron refLegacy;
        if(!refLegacy.reset(p))return 9;
        double input=1.;
        for(int k=0;k<count;++k){
            if(!Channel::tick(c)||!Channel::tick(legacy)||!ref.step(1./hz,&input,1)||!refLegacy.step(1./hz,&input,1))return 6;
            const double values[]={c.Output(0,0),ref.channel(0),ref.rho(),legacy.Output(0,0),refLegacy.channel(0)};
            for(auto v:values)if(!std::isfinite(v))return 7;
            raw.write(reinterpret_cast<const char*>(values),sizeof(values));
        }
        double g=0.;
        for(int i=0;i<n;++i)g+=c.SynapticInputs[i](0,0);
        out<<id<<','<<c.TimeStep.GetData()<<','<<count<<','<<c.SynapticInputs->size()<<','<<g
           <<','<<c.FBResistance.GetData()<<','<<c.Capacity.GetData()<<','<<c.ChannelInputs[0](0,0)
           <<','<<c.TimeConstant.GetData()<<','<<ref.rho()<<','<<c.Output(0,0)<<','<<ref.channel(0)<<','<<legacy.Output(0,0)<<','<<refLegacy.channel(0)<<'\n';
        ++done;
    }
    out.close();raw.close();
    return done&&in.eof()&&out&&raw?0:8;
}
