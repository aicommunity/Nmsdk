"""D340. One controlled site displacement in a private equation build on S25-N."""
from pathlib import Path
import tempfile
import subprocess
import sys
import shutil


def probe(fit):
    with tempfile.TemporaryDirectory() as work:
        out=Path(work)
        for f in fit.glob('*.h'):shutil.copyfile(f,out/f.name)
        p=out/'AutonomousShortPacket.h'
        text=p.read_text()
        token='if(pass>=4 && !moved && s.worst==2 && x[0]>=.02498*(m-1) && delta[0]>=-1.e-6'
        assert text.count(token)==1
        # The observed saturated second step is limited by the early peak.
        # Limit the intervention to the next late-3rd dominance, with one contact.
        code="""const bool probe=pass==2 && !moved && b.contacts==1 && !b.extension &&
            history && history->size()==3 && (*history)[1].limitingPanel>=6 &&
            (*history)[1].position[0]>=.02498*(m-1) && s.worst==2 && s.high<=s.low;
        if((probe || (pass>=4 && !moved && s.worst==2 && x[0]>=.02498*(m-1) && delta[0]>=-1.e-6))"""
        p.write_text(text.replace(token,code))
        q=out/'probe.cpp'
        q.write_text('''#include "PacketSelective.h"
#include <iostream>
#include <iomanip>
using namespace NMSDK::TimeLearner::ShortPacket;
int main() {
    Packet t={20,382,466,520};
    std::vector<Projection> hist;
    std::cout<<std::setprecision(17);
    try {
        auto b=trainBranch(t,&hist,true,Coupling::Early);
        auto s=refineBranch(t,b);
        std::cout<<"fit "<<b.site<<" "<<b.length<<" "<<s.final.high-s.final.low<<" "<<b.isolatedOffset<<"\\n";
    }catch(const std::invalid_argument& e) {
        std::cout<<"stop "<<e.what()<<"\\n";
    }
    for(auto& h:hist)std::cout<<"step "<<h.site<<" "<<h.limitingPanel<<" "<<h.gap<<" "<<h.isolatedOffset<<"\\n";
}
''')
        subprocess.run(['g++','-std=c++17','-O3','-fopenmp',q,'-o',out/'probe'],check=True,timeout=240)
        return subprocess.check_output([out/'probe'],text=True,timeout=240)


if __name__=='__main__':
    print(probe(Path(sys.argv[1])),end='')
