// N05, no return link. Either simulate the upstream neuron or replay a
// sequence of measured motor transitions. Time stamps are never rounded
// to the recording grid. Local offsets are preserved for exact replays.
#include "N05Parameters.h"
#include <vector>

using namespace N05;
struct Edge {
    int tick;
    double offset,level;
};

int main() {
    try {
        int hz,period,n,observed;
        std::cin >> hz >> period >> n >> observed;
        require(hz>=8000 && hz<=4096000 && hz%2000==0 && period>0 &&
                n>0 && n<=60000000 && observed>=0 && observed<10000);
        const int stride=hz/1000;
        const double dt=1./hz;
        Parameters pm,pr;
        Neuron motor=readCell(&pm),cell=readCell(&pr);
        pm.LocateConductanceCuts=pr.LocateConductanceCuts=true;
        require(motor.reset(pm) && cell.reset(pr) && motor.inputs()==1 && cell.inputs()==1);
        std::vector<Edge> edges(observed);
        int prior=-1;
        double drive=0.;
        for(auto &e:edges) {
            std::cin >> e.tick >> e.offset >> e.level;
            require(!std::cin.fail() && e.tick>prior && e.tick<n && e.offset>=0. &&
                    e.offset<=dt && e.level==1.-drive);
            prior=e.tick;
            drive=e.level;
        }
        int j=0;
        drive=0.;
        std::cout << std::setprecision(17);
        for(int tick=0;tick<n;++tick) {
            Edge edge{tick,-1.,drive};
            if(observed) {
                if(j<observed && edges[j].tick==tick) edge=edges[j++];
            } else {
                const double u=tick>=150*stride && (tick-150*stride)%period<stride?1.:0.;
                require(motor.step(dt,&u,1) && !(motor.first>=0. && motor.firstOff>=0.));
                edge.level=motor.level();
                edge.offset=std::max(motor.first,motor.firstOff);
                require((edge.offset>=0.)==(edge.level!=drive));
            }
            int switches=0;
            auto run=[&](double begin,double end) {
                if(begin==end) return;
                const double old=cell.level();
                require(end>begin && cell.step(end-begin,&drive,1));
                if(cell.first>=0. || cell.firstOff>=0.) {
                    require(old!=cell.level() && ++switches==1 && cell.eventCount<=1 &&
                            !(cell.first>=0. && cell.firstOff>=0.));
                    double offset=begin+std::max(cell.first,cell.firstOff);
                    std::cout<<"R "<<tick<<' '<<offset<<' '<<cell.level()<<'\n';
                }
            };
            if(edge.offset<0.) run(0.,dt);
            else {
                std::cout<<"M "<<tick<<' '<<edge.offset<<' '<<edge.level<<'\n';
                run(0.,edge.offset);
                drive=edge.level;
                run(edge.offset,dt);
            }
            if((tick+1)%stride==0)
                std::cout<<"S "<<(tick+1)/stride<<' '<<drive<<' '<<cell.rho()<<' '
                         <<cell.conductance(0)<<' '<<cell.voltage()<<' '<<cell.generator()<<' '<<cell.level()<<'\n';
        }
        require(j==observed);
        return 0;
    } catch(const std::exception &e) {
        std::cerr<<e.what()<<'\n';
        return 1;
    }
}
