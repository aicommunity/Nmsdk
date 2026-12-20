// A260. Preserve all four onsets, allowing falling edges to move.
// Keep only histories reachable in the original prefix tolerance box.
// Parameter coordinates are fractional changes in gain and threshold.
#include "PacketStability.h"
#include <iostream>
#include <iomanip>
#include <utility>
using namespace NMSDK::TimeLearner::ShortPacket;

struct Offset2D { double g,h; };
using Polygon=std::vector<Offset2D>;
struct Failure {
    double rho=1;
    Offset2D direction{};
    int input=-1, tick=-1, onset=-1;
    void consider(Offset2D p,int i,int k,int j) {
        double r=std::max(std::abs(p.g),std::abs(p.h));
        if(r<rho) *this={r,p,i,k,j};
    }
    void include(const Polygon& poly,int i,int k,int j) {
        // The infinity norm is linear within each cone between diagonals.
        if(poly.empty())return;
        auto a=poly.back();
        for(auto b:poly) {
            consider(b,i,k,j);
            for(double s:{-1.,1.}) {
                double d=a.g+s*a.h, e=b.g+s*b.h;
                if((d<0)!=(e<0)) {
                    double t=d/(d-e);
                    consider({a.g+t*(b.g-a.g),a.h+t*(b.h-a.h)},i,k,j);
                }
            }
            a=b;
        }
    }
};
struct History {
    Polygon region;
    double state=0,drive=0,feedback=0,c=0,x=0,y=0;
    bool previous=false,older=false;
    void step(bool pulse) {
        state+=(pulse-state)/(older && !pulse ? 5. : 20.);
        drive+=(state-drive)/5.;
        feedback+=(-2.*older-feedback)/5.;
        c+=((previous ? 0. : drive)-c)/28.8;
        x+=((previous ? 0. : feedback)-x)/28.8;
        y+=(-double(previous)-y)/28.8;
    }
    Polygon side(bool high,StemSetting q) const {
        auto value=[&](Offset2D p) {
            double f=c+x*q.gain*(1+p.g)+(y-double(!previous))*q.threshold*(1+p.h);
            return high?f:-f;
        };
        Polygon out;
        auto a=region.back();
        double d=value(a);
        for(auto b:region) {
            double e=value(b);
            if((d<0)!=(e<0)) {
                double f=d/(d-e);
                out.push_back({a.g+f*(b.g-a.g),a.h+f*(b.h-a.h)});
            }
            if(e>=0)out.push_back(b);
            a=b;d=e;
        }
        // Ignore zero-area fragments at equalities. We report the open
        // tolerance box and separately check the two sides of its boundary.
        double area=0;
        for(size_t i=2;i<out.size();++i)
            area+=(out[i-1].g-out[0].g)*(out[i].h-out[0].h)-
                  (out[i-1].h-out[0].h)*(out[i].g-out[0].g);
        if(area==0)out.clear();
        return out;
    }
};
struct Check {
    Failure first, fourth;
    int splits=0;
    void propagate(const Packet& t,int i,const Packet& rises,StemSetting q,double bound) {
        auto r=bound;
        History h;
        h.region={{-r,-r},{r,-r},{r,r},{-r,r}};
        std::vector<History> paths{h};
        int j=0;
        for(int k=0;k<=rises[3];++k) {
            bool pulse=false;
            for(int start:t)pulse|=k>=start && k<start+20;
            const bool need=k==rises[j];
            std::vector<History> keep;
            for(auto& path:paths) {
                path.step(pulse);
                int children=0;
                for(bool high:{false,true}) {
                    auto poly=path.side(high,q);
                    if(poly.empty())continue;
                    if((high && !path.previous)!=need) {
                        first.include(poly,i,k,j);
                        if(j==3)fourth.include(poly,i,k,j);
                        continue;
                    }
                    History next=path;
                    next.region=std::move(poly);
                    next.older=path.previous;
                    next.previous=high;
                    keep.push_back(std::move(next));
                    ++children;
                }
                if(children==2)++splits;
            }
            check(!keep.empty(),"no nominal path");
            paths=std::move(keep);
            if(need)++j;
        }
    }
};
void print(const char* tag,Failure f) {
    std::cout<<tag<<" "<<f.input<<" "<<f.onset+1<<" "<<f.tick<<" "<<f.rho<<" "<<f.direction.g<<" "<<f.direction.h<<"\n";
}
#ifndef NMSDK_STEM_REGIONS_ONLY
int main() {
    std::cout<<std::setprecision(17);
    Packet target{20,112,208,520};
    auto p=stabilityPanel(target);
    auto a=trainAxon(target,true);
    auto ref=refineAxon(target,a);
    check(std::abs(a.gain-2.1337583902727171)<1e-12 &&
          std::abs(a.turnOn-.019192030470588095)<1e-12,"wrong A259 model");
    auto q=StemSetting{a.gain,a.turnOn};
    Check all;
    std::array<Packet,8> rises;
    // Include a narrow exterior strip around the A259 bound.
    constexpr double box=.003745;
    for(int i=0;i<8;i++) {
        rises[i]=stem(p[i],a).rise;
        all.propagate(p[i],i,rises[i],q,box);
    }
    std::cout<<"splits "<<all.splits<<" box "<<box<<" margin "<<Stability::margin(ref.final)<<"\n";
    print("first",all.first);
    if(all.fourth.input>=0)print("fourth",all.fourth);
    else std::cout<<"fourth preserved through "<<box<<" if earlier onsets hold\n";
    const auto f=all.first;
    check(f.input==6 && f.tick==87 && f.onset==1 && all.fourth.input<0 &&
          std::abs(f.rho-.0037284291407523673)<1.e-10,"unexpected A259 boundary");
    for(double dr:{-1.e-8,1.e-8}) {
        auto b=a;
        const double scale=(f.rho+dr)/f.rho;
        b.gain*=1+scale*f.direction.g;
        b.turnOn*=1+scale*f.direction.h;
        int changed=0;
        for(int i=0;i<8;i++) {
            const auto v=stem(p[i],b);
            for(int j=0;j<4;j++)if(v.rise[j]!=rises[i][j]) {
                check(i==6 && j==1 && rises[i][j]==87 && v.rise[j]==88,"other edge moved");
                std::cout<<"rise "<<i<<" "<<j+1<<" "<<rises[i][j]<<" "<<v.rise[j]<<"\n";
                ++changed;
            }
        }
        std::cout<<"test "<<dr<<" "<<changed<<"\n";
        check((dr<0)==(changed==0),"boundary not reproduced");
    }
}
#endif
