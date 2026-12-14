// Standalone checks for the limits and conventions in the four class descriptions.
#include "Article2022.h"
#include <iostream>
#include <limits>
using namespace NMSDK::Article2022;

int main() {
    int checks=0;
#define CHECK(test) do { if(!(test)) { std::cerr<<__LINE__<<" failed: "<<#test<<"\n"; return 1; } ++checks; } while(false)
    for (auto field : {&Parameters::Ns,&Parameters::Nd,&Parameters::Nsyn,&Parameters::Substeps}) {
        Parameters p;
        int low=field==&Parameters::Nd ? 0 : 1;
        for(int v:{low-1, low, 65536, 65537}) {
            p.*field=v;
            CHECK((p.error()==nullptr)==(low<=v && v<=65536));
        }
    }
    for(int variant=-1;variant<=6;++variant)
    for(int mode=-1;mode<=4;++mode)
    for(int ns=1;ns<=3;++ns)
    for(int nd=0;nd<=5;++nd)
    for(bool zero:{false,true})
    for(bool init:{false,true})
    for(int depth:{0,1,2}) {
        Parameters p;
        p.ModelVariant=variant; p.Mode=mode; p.Ns=ns; p.Nd=nd;
        p.ZeroInitialChannels=zero; p.UseInitialPotential=init; p.DendriteFeedbackDepth=depth;
        bool linear=(variant==0 || variant==1) && depth<=nd;
        bool special=(variant==2 && ns<=2 && nd==4) || (variant==3 && ns==1 && nd==4)
            || (variant==4 && ns==1 && nd==2 && zero) || (variant==5 && ns==1 && nd<=1 && zero);
        bool valid=mode>=0 && mode<=3 && (linear || (special && mode<=1 && !depth))
            && (!zero || !init) && (mode!=2 || (ns==1 && nd==0 && !zero));
        Neuron cell;
        CHECK(cell.reset(p)==valid);
    }
    Neuron cell;
    Parameters p;
    p.Mode=3; p.Ns=2; p.UseAveragePotential=false;
    CHECK(cell.reset(p) && std::abs(cell.voltage()-2*p.ThresholdOff)<1e-14);
    p.UseInitialPotential=true; p.InitialPotential=-.034;
    CHECK(cell.reset(p) && std::abs(cell.voltage()-2*p.InitialPotential)<1e-14);
    p.UseAveragePotential=true;
    CHECK(cell.reset(p) && std::abs(cell.voltage()-p.InitialPotential)<1e-14);
    p.ThresholdOn=p.ThresholdOff;
    CHECK(!cell.reset(p));
    p=Parameters{}; p.Mode=2; p.SomaResistance=1;
    CHECK(!cell.reset(p));
    p.SomaResistance=0; p.IaFThreshold=p.IaFResetPotential;
    CHECK(!cell.reset(p));
    p=Parameters{}; p.Mode=2; p.UseGeneratorInertia=true; p.IaFRestCurrent=1.e-7;
    p.OutputAmplitude=2;
    double u[]={0.,1.};
    CHECK(cell.reset(p) && cell.step(.0005,u,1));
    CHECK(cell.eventCount>0 && cell.level()==2 && cell.generator()==cell.voltage());
    CHECK(cell.step(1.e-9,u,1) && cell.eventCount==0 && cell.level()==0);
    p=Parameters{}; p.Nsyn=2; p.Nd=1;
    CHECK(cell.reset(p) && cell.inputs()==1 && !cell.step(.0001,u,2));
    for(auto sites:{std::vector<int>{1}, {0,1}, {3,1}, {1,-3}}) {
        p.SynapseSites=sites;
        CHECK(!cell.reset(p));
    }
    p.SynapseSites={1,-2};
    CHECK(cell.reset(p) && cell.inputs()==2 && !cell.step(.0001,u,1));
    for(double bad:{-1.e-12,1.+1.e-12,std::numeric_limits<double>::quiet_NaN()}) {
        double invalid[]={0.,bad};
        CHECK(!cell.step(.0001,invalid,2));
    }
    CHECK(cell.step(.0001,u,2) && cell.rho(0)==0 && cell.rho(1)>0);
    CHECK(cell.conductance(3)>0 && cell.conductance(0)==0 && cell.conductance(1)==0 && cell.conductance(2)==0);
    u[0]=1.;
    CHECK(cell.step(.0001,u,2) && cell.conductance(0)>0);
    p.MaskInhibitionCoefficients={.2,1.};
    CHECK(!cell.reset(p));
    p.UsePresynapticInhibition=true;
    CHECK(cell.reset(p));
    p.MaskInhibitionCoefficients.pop_back();
    CHECK(!cell.reset(p));
    p.MaskInhibitionCoefficients.push_back(0.);
    CHECK(!cell.reset(p));
    p.MaskInhibitionCoefficients.back()=1.; p.SynapseSites.clear();
    CHECK(!cell.reset(p));
    std::cout<<checks<<" checks passed\n";
}
