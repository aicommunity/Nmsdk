#include "InstallCore.h"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <optional>
#include <cstdlib>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif

using namespace nm::setup;
static int checks = 0;
static void check(bool result, const std::string& name) {
    if (!result) throw std::runtime_error(name);
    std::cout << "ok " << ++checks << " " << name << "\n";
}
template<class F> void reject(const std::string& label, F action, std::optional<Code> expected = {}) {
    try { action(); }
    catch (const Error& e) {
        if (expected && e.code != *expected) throw std::runtime_error(label + ": " + e.what());
        check(true,label + " rejected: " + e.what());
        return;
    }
    throw std::runtime_error(label + " unexpectedly accepted");
}
static std::string text(const fs::path& p) {
    std::ifstream input(p,std::ios::binary);
    if (!input) throw std::runtime_error("missing test output");
    return {std::istreambuf_iterator<char>(input),std::istreambuf_iterator<char>()};
}
static void put(const fs::path& p, const std::string& value) {
    std::ofstream out(p,std::ios::binary);
    out << value;
    if (!out) throw std::runtime_error("fixture write");
}

int main(int argc, char** argv) try {
    std::cout << std::unitbuf;
    if ((argc != 2 && argc != 3) || !fs::exists("pins.txt") || !fs::exists("sentinel") ||
        fs::current_path().filename().string().find("mini-") != 0) throw std::runtime_error("isolated fixtures required");
    auto home = fs::current_path();
    const auto parent = home / "applications";
    std::map<std::string,std::string> pins;
    std::ifstream input("pins.txt");
    std::string key, hash;
    while (input >> key >> hash) pins.emplace(key,hash);
    Store store{parent,fs::u8path(u8"Проверка 01"),argv[1],{pins.at("v1"),pins.at("v2"),pins.at("v3")}};
    const auto root = parent / store.folder;
    auto full = [&](const std::string& name) {
        return Source{home / name / "Full",pins.at(name),Media::full,{}};
    };
    auto one = full("v1");
    auto two = full("v2");
    if (argc == 3) {
        const std::string mode = argv[2];
        store.folder = "Cross";
        if (mode == "create") {
            install(store,one,Action::create);
        } else if (mode == "hold") {
            Session open(store);
            std::cout << "LOCKED\n";
            std::string line;
            std::getline(std::cin,line);
        } else if (mode == "busy") {
            reject("cross-process active project",[&]{install(store,two,Action::update);},Code::busy);
        } else if (mode == "interrupt") {
            Hooks quit;
            quit.phase=[](const std::string& stage) { if (stage=="before-switch") std::_Exit(77); };
            install(store,two,Action::update,quit);
            throw std::runtime_error("missing interruption");
        } else if (mode == "recover") {
            check(Session(store).version().pin==one.pin,"interruption leaves original active");
            check(install(store,two,Action::update).pin==two.pin,"reuse after interrupted activation");
            check(!uninstall(store).folderRemains,"clean after recovery");
        } else throw std::runtime_error("unknown fixture mode");
        return 0;
    }
    verifyMedium(store,one,true);
    check(fs::is_empty(parent),"offline verification writes nothing");
    for (const auto& [label,pin] : pins) {
        if (label == "v1" || label == "v2" || label == "v3") continue;
        auto policy = store;
        // An independently pinned but malformed package must fail structural checks too.
        policy.approved.push_back(pin);
        Source bad{home / label,pin,Media::full,{}};
        reject(label,[&]{ install(policy,bad,Action::create); });
        if (!fs::is_empty(parent)) throw std::runtime_error("invalid media left published or temporary files: " + label);
    }
    auto untrusted = store;
    untrusted.approved.clear();
    reject("unapproved release",[&]{ install(untrusted,one,Action::create); },Code::unavailable);
#ifdef _WIN32
    auto deep = store;
    if (parent.native().size()>=160) throw std::runtime_error("choose a shorter fixture directory");
    deep.folder = std::string(166-parent.native().size(),'z');
    const auto deepRoot = parent / deep.folder;
    check(deepRoot.native().size()<MAX_PATH-12 &&
          (deepRoot / "versions" / (one.pin+"b") / "program/Bin/Help/article.html").native().size()>=MAX_PATH,
          "only final descendants exceed Windows path limit");
    bool prepared = false;
    Hooks early;
    early.phase = [&](const std::string& phase){ if (phase=="prepared") prepared=true; };
    reject("deep final program",[&]{ install(deep,one,Action::create,early); },Code::invalid);
    check(!prepared && fs::is_empty(parent),"deep path fails before activation and extraction");
#endif
    auto nested = store;
    nested.folder = "folder/child";
    reject("unapproved nested root",[&]{ install(nested,one,Action::create); });
    nested.parent = home / "linked";
    nested.folder = "other";
    reject("symlink or junction as root",[&]{ install(nested,one,Action::create); });
    fs::create_directory(root);
    put(root / "mine","user file");
    reject("occupied installation folder",[&]{ install(store,one,Action::create); },Code::changed);
    check(text(root / "mine") == "user file","existing content remains");
    fs::remove(root / "mine");
    fs::remove(root);

    for (auto media : {Media::full,Media::lite}) {
        bool isLite = media == Media::lite;
        std::vector<std::string> downloads;
        auto delivery = [&](const std::string& release) {
            if (!isLite) return full(release);
            return Source{home / release / "Lite",pins.at(release),Media::lite,
                [&,release](const std::string& name, std::uint64_t size, const std::string& sha) {
                    const auto path = home / release / "Full" / name;
                    if (sha.size() != 64 || size != fs::file_size(path)) throw std::runtime_error("wrong Lite key");
                    downloads.push_back(name);
                    return path;
                }};
        };
        auto a = delivery("v1");
        auto b = delivery("v2");
        if (isLite) {
            auto broken = a;
            broken.acquire = [&](const auto&,auto,const auto&){ return home / "missing.zip"; };
            reject("Lite missing payload",[&]{ install(store,broken,Action::create); },Code::unavailable);
            broken.acquire = [&](const auto&,auto,const auto&){ return home / "v2/archives/base.zip"; };
            reject("Lite wrong payload",[&]{ install(store,broken,Action::create); });
        }
        bool abort = false;
        Hooks hook;
        hook.cancelled = [&]{ return abort; };
        hook.phase = [&](const std::string& stage) { if (stage=="prepared") abort=true; };
        reject("cancel staged create",[&]{ install(store,a,Action::create,hook); },Code::cancelled);
        check(fs::is_empty(parent),"cancelled create cleaned");
        downloads.clear();
        auto first = install(store,a,Action::create);
        check(first.version=="1.0.1" && !first.developer && !fs::exists(first.program/"Developer") &&
              text(first.program/"Bin/Help/article.html")=="<p>Documentation</p>" &&
              fs::file_size(first.program/"Bin/Example/Description.rtf")==0,
              isLite ? "Lite base and reviewed empty file" : "Full offline base and reviewed empty file");
        check(isLite ? downloads == std::vector<std::string>{"payload/base.zip"} : downloads.empty(), "base selection");
        reject("no rollback before first update",[&]{rollback(store);},Code::unavailable);
        reject("other Developer release",[&]{ install(store,b,Action::addDeveloper); },Code::changed);
        {
            Session reader(store);
            Session second(store);
            check(reader.version().program==first.program && second.version().pin==first.pin,"two simultaneous sessions");
            reject("active project blocks add-on",[&]{install(store,a,Action::addDeveloper);},Code::busy);
            reject("active project blocks update",[&]{install(store,b,Action::update);},Code::busy);
            reject("active project blocks removal",[&]{uninstall(store);},Code::busy);
            reject("active project blocks rollback",[&]{rollback(store);},Code::busy);
        }
        downloads.clear();
        auto added = install(store,a,Action::addDeveloper);
        check(added.developer && text(added.program/"Developer/Example.h") == "// Sample 1\n" &&
              !fs::exists(first.program/"Developer"),"separate Developer tree");
        check(isLite ? downloads == std::vector<std::string>{"payload/developer.zip"} : downloads.empty(),
              "Developer consumes verified base, no second Lite base download");
        reject("second Developer add",[&]{install(store,a,Action::addDeveloper);},Code::changed);
        put(root/"personal.txt","private draft");
        auto before = text(root/"current");
        Hooks late;
        bool busy = false;
        late.projectOpen = [&]{ return busy; };
        late.phase = [&](const std::string& stage){ if (stage=="before-switch") busy=true; };
        reject("project opens while preparing",[&]{install(store,b,Action::update,late);},Code::busy);
        check(text(root/"current") == before && Session(store).version().pin == added.pin,"late veto retained active");
        abort = false;
        hook.phase = [&](const std::string& stage) { if (stage=="before-switch") abort=true; };
        reject("cancel before switch",[&]{ install(store,b,Action::update,hook); },Code::cancelled);
        Hooks crash;
        crash.phase = [&](const std::string& stage) {
            if (stage != "before-switch") return;
            reject("no launch during switch", [&]{Session locked(store);},Code::busy);
            throw Error(Code::io,"simulated precommit failure");
        };
        reject("switch failure",[&]{install(store,b,Action::update,crash);},Code::io);
        check(text(root/"current")==before && text(root/"personal.txt")=="private draft","rollback after failure");
#ifdef _WIN32
        auto held = CreateFileW((root/"current").c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr,
                                OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL,nullptr);
        if (held==INVALID_HANDLE_VALUE) throw std::runtime_error("cannot hold pointer for failure test");
        reject("Windows refuses pointer replacement",[&]{install(store,b,Action::update);},Code::io);
        CloseHandle(held);
        check(text(root/"current")==before && !fs::exists(root/".next"),"physical switch failure leaves old pointer");
#endif
        downloads.clear();
        auto next = install(store,b,Action::update);
        check(next.version=="1.0.2" && next.developer && next.pin==two.pin &&
              text(next.program/"Developer/Example.h")=="// Sample 2\n","retry and keep Developer");
        check(!isLite || downloads == std::vector<std::string>{"payload/base.zip","payload/developer.zip"},"update selection");
        reject("downgrade outside rollback",[&]{install(store,a,Action::update);},Code::changed);
        auto previous = rollback(store);
        check(previous.pin==one.pin && previous.developer && Session(store).version().program==added.program,
              "manual rollback to previous complete tree");
        check(install(store,b,Action::update).program == next.program,"reuse previously verified installation");
        const auto page = added.program/"Bin/Help/article.html";
        auto old = text(page);
        put(page,std::string(old.size(),'x'));
        reject("rollback modified previous file",[&]{rollback(store);},Code::changed);
        check(Session(store).version().pin==two.pin,"broken rollback leaves newer active");
        put(page,old);
        abort = false;
        hook.phase = [&](const std::string& stage){ if(stage=="before-remove") abort=true; };
        reject("cancel removal",[&]{ uninstall(store,hook); },Code::cancelled);
        check(Session(store).version().pin==two.pin,"cancel retained installation");
        auto removed = uninstall(store);
        check(removed.removed==16 && removed.retained==0 && removed.folderRemains &&
              !fs::exists(root/"current") && text(root/"personal.txt")=="private draft",
              "only package files removed across three slots");
        fs::remove(root/"personal.txt");
        check(fs::remove(root),"no installer residue");
    }

    auto first = install(store,one,Action::create);
    auto changed = first.program / "Bin/Help/article.html";
    put(changed,std::string(text(changed).size(),'x'));
    reject("changed installation blocks upgrade",[&]{install(store,two,Action::update);},Code::changed);
    put(first.program/"project.notes","keep me");
    auto hard = first.program/"Bin/Example/input.dat";
    fs::create_hard_link(hard,home/"linked-data");
    auto retained = uninstall(store);
    check(retained.retained==2 && fs::exists(hard) && text(changed).front()=='x' &&
          text(first.program/"project.notes")=="keep me","leave modified, additional and hard-linked files");
    store.folder = "More";
    first = install(store,one,Action::create);
    auto articleFolder = first.program/"Bin/Help";
    fs::rename(articleFolder,first.program/"Bin/MovedByUser");
    fs::rename(home/"linked",articleFolder);
    reject("nested reparse point or symlink blocks upgrade",[&]{install(store,two,Action::update);});
    check(uninstall(store).folderRemains && fs::exists(articleFolder) &&
          text(home/"outside/article.html")=="<p>Documentation</p>","nested link and its exact matching target untouched");

    store.folder = "Interrupted";
    first = install(store,one,Action::create);
    const auto folder = store.parent/store.folder;
    fs::rename(folder/"current",folder/".removing"); // durable retirement, partial deletion
    fs::remove(first.program/"Bin/Help/article.html");
    reject("retired installation cannot launch",[&]{Session closed(store);});
    check(uninstall(store).removed==3 && !fs::exists(folder),"resume partial removal");

    store.folder = "Switch";
    first = install(store,one,Action::create);
    Hooks adverse;
    adverse.phase = [&](const std::string& stage) {
        if (stage=="before-switch") {
            auto path = store.parent/store.folder/"versions"/(two.pin+"b")/"program/Bin/Help/article.html";
            put(path,std::string(text(path).size(),'u'));
        }
    };
    reject("same-size substitution before pointer swap",[&]{install(store,two,Action::update,adverse);},Code::changed);
    check(Session(store).version().pin==one.pin && text(store.parent/store.folder/"versions"/(two.pin+"b")/
          "program/Bin/Help/article.html").front()=='u',"retain unexpected changes and previous active");
    std::cout << "PASS " << checks << " " << store.target << "\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr << "FAIL " << e.what() << "\n";
    return 1;
}
