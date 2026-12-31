#include "SetupModel.h"
#include <iostream>
using namespace nm::setup;
using namespace nm::setup::model;

namespace {
void require(bool ok) {
    if (!ok) throw std::runtime_error("model expectation");
}
template<class F> void reject(Code expected, const F& run) {
    try { run(); }
    catch (const Error& e) {
        require(e.code==expected && !explain(e).empty());
        return;
    }
    throw std::runtime_error("unexpected acceptance");
}
}

int main(int argc, char** argv) try {
    require(argc==5);
    const auto home=fs::current_path();
    Request input;
    input.store={home,"Model",argv[1],{argv[2],argv[3],argv[4]}};
    input.medium=home/"01"/"Full";
    const auto dest=home/"Model";
    Plan first(input);
    require(!fs::exists(dest) && first.preview().confirmation && first.preview().candidateBytes>0);
    reject(Code::cancelled,[&]{ first.execute(false); });
    Callbacks cb;
    cb.hooks.projectOpen=[] {return true;};
    reject(Code::busy,[&]{first.execute(true,cb);});
    cb.hooks.projectOpen={};
    bool cancel=false;
    cb.hooks.cancelled=[&]{return cancel;};
    cb.hooks.phase=[&](const std::string& p){if (p=="prepared") cancel=true;};
    reject(Code::cancelled,[&]{first.execute(true,cb);});
    require(cancel && !fs::exists(dest));
    require(first.execute(true).version.pin==argv[2]);

    input.medium.clear();
    input.action=Operation::remove;
    Plan removeOld(input);
    input.action=Operation::check;
    Plan checkOld(input);
    input.action=Operation::update;
    input.medium=home/"03"/"Full";
    Plan staleUpdate(input);
    input.medium=home/"02"/"Full";
    Plan upgrade(input);
    {
        Session use(input.store);
        reject(Code::busy,[&]{ upgrade.execute(true); });
    }
    require(upgrade.execute(true).version.pin==argv[3]);
    reject(Code::changed,[&]{ removeOld.execute(true); });
    reject(Code::changed,[&]{ staleUpdate.execute(true); });
    reject(Code::changed,[&]{ checkOld.execute(false); });
    require(Session(input.store).version().pin==argv[3]);

    input.medium.clear();
    input.action=Operation::rollback;
    Plan back(input);
    require(back.preview().pin==argv[2] && back.preview().versions==2);
    require(back.execute(true).version.pin==argv[2]);
    reject(Code::changed,[&]{ back.execute(true); });
    input.action=Operation::remove;
    Plan remove(input);
    reject(Code::cancelled,[&]{ remove.execute(false); });
    require(!remove.execute(true).removal.folderRemains);
    require(!fs::exists(dest));
    std::cout << "PASS SetupModel confirmation, cancellation, busy and stale selections\n";
    return 0;
} catch(const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
