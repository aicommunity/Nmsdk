#include "Detail.h"
#include "LiteDownload.h"
#include <iostream>
#include <map>
#include <stdexcept>

using namespace nm::setup;
static void check(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
template<class F> void rejected(const char* label, Code expected, F run) {
    try { run(); }
    catch (const Error& e) {
        if (e.code != expected || !*e.what()) throw std::runtime_error(std::string(label)+": "+e.what());
        std::cout << "rejected " << label << '\n';
        return;
    }
    throw std::runtime_error(std::string("unexpected success: ")+label);
}

int main(int argc, char** argv) try {
    check(argc == 5, "expected target, approved layout pin, loopback root and optional TLS root");
    const auto home = fs::current_path();
    const auto media = home / "Lite";
    const auto scratch = home / "scratch";
    const std::string pin = argv[2], root = argv[3], tls = argv[4];
    const Store store{home/"private", "Example01", argv[1], {pin}};
    const auto installation = store.parent / store.folder;
    auto source = [&](const std::string& url, const Hooks& h = {}, const LiteOptions& options = {}) {
        return liteSource(store,media,pin,{{pin,url}},scratch,h,options);
    };
#ifndef NMSDK_LITE_LOOPBACK_TEST
    rejected("HTTP disabled in production", Code::invalid, [&]{ source(root); });
    for (const char* bad : {"file:///tmp/", "https://host", "https://host/a/../", "https://host/%20/",
                             "https://host:0/", "https://host//", "https://user@host/", "https://host/?x/"})
        rejected("bad channel",Code::invalid,[&]{ source(bad); });
    // Merely constructing the provider for a valid origin makes no request.
    auto offline = source("https://example.invalid/releases/01/");
    check(offline.type==Media::lite && bool(offline.acquire),"missing provider");
    if (tls != "-") {
        rejected("untrusted loopback TLS", Code::unavailable,[&]{verifyMedium(store,source(tls),false);});
    }
    check(fs::is_empty(scratch), "guard left temporary files");
    std::cout << "PASS production guard\n";
#else
    auto channel = [&](const std::string& test){ return root+test+"/"; };
    rejected("loopback only",Code::invalid,[&]{source("http://example.invalid:8000/");});
    rejected("missing approved origin",Code::unavailable,[&]{liteSource(store,media,pin,{},scratch);});
    rejected("unapproved release",Code::unavailable,[&]{
        liteSource(store,media,std::string(64,'a'),{{std::string(64,'a'),root}},scratch);
    });
    rejected("ambiguous channel",Code::invalid,[&]{
        liteSource(store,media,pin,{{pin,root},{pin,root}},scratch);
    });
    rejected("scratch under medium",Code::invalid,[&]{
        liteSource(store,media,pin,{{pin,root}},media);
    });
    LiteOptions excess;
    excess.retries=3;
    rejected("unbounded retries",Code::invalid,[&]{ source(root,{},excess); });
    const auto layout = detail::load(store,media/"layout.json",pin);
    auto requested = source(channel("forbidden"));
    rejected("unknown part",Code::invalid,[&]{
        requested.acquire("payload/other.zip",layout.base.size,layout.base.sha);
    });
    rejected("wrong size",Code::changed,[&]{
        requested.acquire("payload/base.zip",layout.base.size+1,layout.base.sha);
    });
    rejected("different part hash",Code::changed,[&]{
        requested.acquire("payload/base.zip",layout.base.size,layout.developer.sha);
    });
    bool cancel=false;
    Hooks hooks;
    hooks.cancelled=[&]{return cancel;};
    LiteOptions options;
    bool started=false, receiving=false, verified=false;
    std::uint64_t last=0;
    unsigned retries=0;
    options.progress=[&](const TransferProgress& p){
        check(p.total==layout.base.size && p.key=="payload/base.zip", "progress for wrong package");
        if (p.phase==TransferPhase::retrying) {
            check(started && !verified && p.attempt==1, "invalid retry state");
            ++retries;
            return;
        }
        check(p.attempt==retries+1 && p.received<=p.total, "invalid progress range");
        if (p.phase==TransferPhase::starting) {
            check(p.received==0, "partial data reused");
            started=true;
            last=0;
        }
        check(started && last<=p.received, "non-monotone progress");
        last=p.received;
        if (p.phase==TransferPhase::receiving) receiving=true;
        if (p.phase==TransferPhase::verified) {
            check(receiving && p.received==p.total && !verified, "premature verification");
            verified=true;
        }
    };
    auto retried=install(store,source(channel("interrupt"),hooks,options),Action::create,hooks);
    check(retried.pin==pin && !retried.developer && retries==1 && verified &&
          fs::is_regular_file(retried.program/"Bin/Example/input.dat"),"retried base install");
    check(fs::is_empty(scratch), "retry left partial package");
    const auto state=detail::readText(installation/"current",16384);
    rejected("corrupt developer package", Code::changed, [&]{
        install(store,source(channel("corrupt")),Action::addDeveloper);
    });
    check(state==detail::readText(installation/"current",16384) &&
          !Session(store).version().developer && fs::is_empty(scratch), "failed add-on changed installation");
    const auto upgraded=install(store,source(channel("addon")),Action::addDeveloper);
    check(upgraded.developer && fs::is_regular_file(upgraded.program/"Developer/Example.h"),
          "developer not added");
    rejected("occupied install root",Code::changed,[&]{
        install(store,requested,Action::create);
    });

    options.progress=[&](const TransferProgress& p){
        if(p.phase==TransferPhase::receiving && p.received>0 && p.received<p.total) cancel=true;
    };
    const auto cancelled=source(channel("manual"),hooks,options);
    rejected("cancelled while receiving",Code::cancelled,[&]{verifyMedium(store,cancelled,false,hooks);});
    check(fs::is_empty(scratch),"cancelled payload left behind");
    rejected("cancelled before request",Code::cancelled,[&]{verifyMedium(store,cancelled,false,hooks);});
    cancel=false;
    options.progress={};
    verifyMedium(store,source(channel("manual"),hooks,options),false,hooks);
    check(fs::is_empty(scratch),"manual retry left files");

    // A restart without a validator was checked above. Now require two
    // resumptions within the same acquisition, including an intervening 503.
    constexpr std::uint64_t cut=65536+137, second=cut+4097;
    options.retries=2;
    for (const std::string test : {"double-range", "transient-range"}) {
        const auto next=test=="double-range" ? second : cut;
        std::vector<std::uint64_t> starts, retained;
        unsigned confirmed=0;
        options.progress=[&](const TransferProgress& p){
            if (p.phase==TransferPhase::starting) starts.push_back(p.received);
            if (p.phase==TransferPhase::retrying) retained.push_back(p.received);
            if (p.phase==TransferPhase::verified) {
                check(p.attempt==3 && p.received==p.total,"verified partial transfer");
                ++confirmed;
            }
        };
        verifyMedium(store,source(channel(test),hooks,options),false,hooks);
        check(starts==std::vector<std::uint64_t>{0,cut,next} &&
              retained==std::vector<std::uint64_t>{cut,next} && confirmed==1 &&
              fs::is_empty(scratch), "multiple resumptions");
    }
    options.retries=1;
    for (const std::string test : {"cancel-before", "cancel-during"}) {
        bool enabled=true;
        unsigned confirmed=0;
        options.progress=[&](const TransferProgress& p){
            if (p.phase==TransferPhase::verified) ++confirmed;
            if (enabled && ((test=="cancel-before" && p.phase==TransferPhase::retrying && p.received==cut) ||
                (test=="cancel-during" && p.attempt==2 && p.phase==TransferPhase::receiving &&
                 p.received>cut && p.received<p.total))) cancel=true;
        };
        {
            auto same=source(channel(test),hooks,options);
            rejected(test.c_str(), Code::cancelled,[&]{verifyMedium(store,same,false,hooks);});
            check(!confirmed && fs::is_empty(scratch),"cancelled range retained");
            enabled=cancel=false;
            verifyMedium(store,same,false,hooks); // no prefix across operations
        } // successful cache released with the last Source
        check(confirmed==1 && fs::is_empty(scratch), "retry after cancellation");
    }
    options.progress={};

    for (auto item : {std::make_pair("mismatch",Code::changed), {"wrong-length",Code::changed},
                      {"extra",Code::changed}, {"redirect",Code::unavailable}, {"denied",Code::unavailable},
                      {"exhausted",Code::unavailable}}) {
        rejected(item.first,item.second,[&]{ verifyMedium(store,source(channel(item.first)),false); });
        check(fs::is_empty(scratch),"failure left payload");
    }
    verifyMedium(store,source(channel("chunked")),false);
    verifyMedium(store,source(channel("transient")),false);
    {
        auto approved=source(channel("cache"));
        verifyMedium(store,approved,true);
        verifyMedium(store,approved,true);
        const auto path=approved.acquire("payload/base.zip",layout.base.size,layout.base.sha);
        check(path.is_absolute() && path.parent_path().parent_path()==scratch &&
              detail::matches(path,layout.base), "unexpected returned path");
        check(fs::remove(path),"replace owned test data");
        detail::writeNew(path,"foreign-file");
        rejected("changed cache",Code::changed,[&]{verifyMedium(store,approved,false);});
        check(detail::readText(path,20)=="foreign-file","foreign file removed");
        check(fs::remove(path) && fs::remove(path.parent_path()),"test cleanup");
    }
    check(fs::is_empty(scratch) && Session(store).version().developer,"end state");
    std::cout << "PASS Lite delivery\n";
#endif
    return 0;
} catch(const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
