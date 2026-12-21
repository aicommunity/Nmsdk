#include "../../../Rdk/GUI/Qt/Plot/StableRange.h"
#include <iostream>
using namespace RDK::Plot;
#define CHECK(x) do { if(!(x)){std::cerr<<"line "<<__LINE__<<": " #x "\n";return 1;} } while(false)
int main(){
    // A very small non-zero start used to admit the high training
    // threshold. The guide must not affect either end of the stable range.
    StableRange potentials;
    const Extent threshold{Extent::Guide,100.,100.};
    std::vector<Extent> quiet{{Extent::Primary,0.,1e-14},threshold};
    CHECK(StableRange::fit(quiet,true,1e-9).hi<1e-9);
    CHECK(StableRange::fit(quiet,false).hi>=100.);
    CHECK(potentials.update(quiet,false,1e-9).hi<=1.);
    const auto normal=potentials.update({{Extent::Primary,0.,.052},threshold},true,1e-9);
    CHECK(normal.hi>=.052 && normal.hi<.1);
    for(int i=0;i<20;++i){
        CHECK(potentials.update(quiet,true,1e-9).hi==normal.hi);
        CHECK(potentials.update({threshold},false,1e-9).hi==normal.hi);
        CHECK(potentials.update({{Extent::Primary,0.,.05},{Extent::Guide, .12,.12}},true,1e-9).hi==normal.hi);
    }
    StableRange y;
    Extent pulse;
    for(int i=0;i<10000;++i)pulse.add(0);
    pulse.add(NAN);pulse.add(INFINITY);
    CHECK(y.update({pulse},true).hi==1);
    pulse.add(17);
    std::vector<Extent> data(30,Extent{Extent::Primary,0,1e-10});
    data.push_back(pulse);
    data.push_back({Extent::Guide,100,100});
    auto a=y.update(data,true);
    CHECK(a.hi>=17 && a.hi<100);
    data.push_back({Extent::Aggregate,-180,190});
    CHECK(y.update(data,true).hi==a.hi && y.get().lo==0);
    CHECK(StableRange::fit(data,false).lo<=-180 && StableRange::fit(data,false).hi>=190);
    std::vector<Extent> low{{Extent::Primary,-.5,1.}};
    for(int n=0;n<100;n++)CHECK(y.update(low,false).hi==a.hi);
    for(int n=0;n<2;n++)CHECK(y.update(low,true).hi==a.hi);
    CHECK(y.update(low,true).hi<2 && y.get().lo<=-.5);
    CHECK(y.update({{Extent::Primary,0,75}},false).hi>=75);
    CHECK(y.update({},true).hi>=75);
    CHECK(StableRange::fit({{Extent::Primary,1,1},{Extent::Primary,0,40}},true).hi>=40);
    CHECK(StableRange::fit({{Extent::Primary,0,2},{Extent::Primary,0,3},{Extent::Primary,0,40}},true).hi<10);
    CHECK(StableRange::fit({{Extent::Primary,0,1},{Extent::Primary,0,2},
        {Extent::Primary,0,2.e4},{Extent::Aggregate,0,4.e4}},true,1e-6).hi<4);
    CHECK(StableRange::fit({{Extent::Primary,0,1.e-10},{Extent::Primary,0,1.e-10},
        {Extent::Primary,0,1.e4}},true,1e-6).hi>=1.e4);
    CHECK(StableRange::fit({{Extent::Primary,0,1.e-10},{Extent::Aggregate,0,50}},true,1e-6).hi>=50);
    std::cout<<"StableRange PASS\n";
}
