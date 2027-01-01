#include "Launch.h"
#include "Detail.h"
#include "../../App/LauncherProfileLayout.h"

#include <algorithm>
#include <map>
#include <set>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace nm::launcher {
using namespace nm::setup::detail;
namespace {
constexpr char personal[] = "NeuroModeler.Personal.1\n";
#ifdef _WIN32
const std::string platform = "Win", ext = ".exe";
#else
const std::string platform = "Linux", ext;
#endif
std::string program(const std::string& entry) {
    const std::string bin = "Bin/Platform/", port = "Portal/";
    const std::map<std::string,std::string> entries{
        {"gui",bin+platform+"/NeuroModeler"}, {"console",bin+platform+"/NeuroModelerConsole"},
        {"portal",port+platform+"/NeuroModelerPortal"}, {"dispatcher",port+platform+"/NeuroModelerDispatcher"},
        {"compute",port+platform+"/NeuroModelerCompute"},
        {"developer-gui",bin+"Developer-"+platform+"/NeuroModeler"},
        {"developer-console",bin+"Developer-"+platform+"/NeuroModelerConsole"},
        {"developer-compute",port+"Developer-"+platform+"/NeuroModelerCourseCompute"}
    };
    auto p = entries.find(entry);
    require(p != entries.end(), "unknown entry point");
    return p->second+ext;
}

bool within(const fs::path& input,const fs::path& root) {
    auto absolute = fs::absolute(input).lexically_normal();
    auto resolved = fs::weakly_canonical(absolute);
    const auto test = [](const fs::path& a,const fs::path& b) {
        auto i = a.begin();
        for (const auto& step : b) {
            if (i == a.end()) return false;
#ifdef _WIN32
            if (CompareStringOrdinal(i->c_str(),-1,step.c_str(),-1,TRUE)!=CSTR_EQUAL) return false;
#else
            if (*i != step) return false;
#endif
            ++i;
        }
        return true;
    };
    return test(absolute,root) || test(resolved,fs::weakly_canonical(root));
}

void ensure(const fs::path& path) {
    if (!existsRaw(path)) mkdirNew(path);
    folder(path);
}
std::string resourceName(const fs::path& path) {
#ifdef _WIN32
    auto full = path.generic_wstring();
    auto cp = GetACP();
    BOOL changed = FALSE;
    BOOL* flag = cp == CP_UTF8 ? nullptr : &changed;
    DWORD options = flag ? WC_NO_BEST_FIT_CHARS : WC_ERR_INVALID_CHARS;
    auto length = WideCharToMultiByte(cp,options,full.data(),int(full.size()),nullptr,0,nullptr,flag);
    require(length>0 && !changed,"directory cannot be represented in the local character set");
    std::string result(length,'\0');
    require(WideCharToMultiByte(cp,options,full.data(),int(full.size()),result.data(),length,nullptr,flag)==length &&
            !changed,"directory cannot be represented in the local character set");
#else
    std::string result = path.generic_string();
#endif
    require(result.find_first_of("\r\n") == result.npos, "unsupported directory");
    return result;
}
void dataRoot(const fs::path& path,const fs::path& root) {
    require(path.is_absolute() && path.has_filename() && path.lexically_normal()==path,
            "choose a separate absolute data directory");
    folder(path.parent_path());
    require(!within(path,root) && !within(root,path), "data must be outside the installation");
#ifdef _WIN32
    auto first = (*path.relative_path().begin()).native();
    for (auto block : {L"Windows",L"Program Files",L"Program Files (x86)",L"ProgramData",L"Recovery"})
        require(_wcsicmp(first.c_str(),block)!=0,"choose a private data directory");
#else
    const auto first = *path.relative_path().begin();
    for (auto block : {"bin","boot","dev","etc","lib","lib64","opt","proc","run","sbin","sys","usr","var"})
        require(first!=block,"choose a private data directory");
#endif
    if (!existsRaw(path)) {
        mkdirNew(path);
        writeNew(path/".nm-user-root",personal);
    }
    folder(path);
#ifndef _WIN32
    struct stat s{};
    require(stat(path.c_str(),&s)==0 && s.st_uid==geteuid() && !(s.st_mode&(S_IWGRP|S_IWOTH)),
            "private data directory required");
#endif
    require(readText(path/".nm-user-root",sizeof personal)==personal,"not a NeuroModeler data directory");
}
std::map<std::string,std::string> extras(const Layout& source, bool developer, const fs::path& runtime) {
    std::map<std::string,std::string> generated{
        {".nm-runtime","NeuroModeler.Runtime.1\n"+runtime.filename().string()+"\n"},
        {"layout.json",source.bytes}
    };
    const auto ini = NMSDK::launcher::profileIni(resourceName(runtime/"Bin"));
    for (const auto& key : {"gui","console","developer-gui","developer-console"}) {
        const auto exe = program(key);
        const auto file = source.files.find(exe);
        if (file == source.files.end() || (!developer && file->second.developer)) continue;
        generated[fs::path(exe).replace_extension(".ini").generic_string()] = ini;
    }
    return generated;
}
void duplicate(const fs::path& from, const fs::path& to, const FileInfo& pin) {
    folder(from.parent_path());
    Stream input(from,Stream::readOnly);
    Stream output(to,Stream::createNew);
    Hash hash;
    char data[65536];
    std::uint64_t size = 0;
    while (const auto n = input.read(data,sizeof data)) {
        size += n;
        require(size<=pin.size, "changed installation source",Code::changed);
        hash.add(data,n);
        output.write(data,n);
    }
    require(size==pin.size && hash.finish()==pin.sha, "changed installation source",Code::changed);
    output.sync(pin.executable);
}
std::uint64_t prepare(const Version& current, const Layout& source, const fs::path& dest) {
    auto generated = extras(source,current.developer,dest);
    auto view = source;
    for (const auto& [name,data] : generated) {
        FileInfo file;
        file.sha = hashText(data);
        file.size = data.size();
        require(view.files.emplace(name,file).second,"package collides with profile resources");
    }
    std::uint64_t total = 0;
    for (const auto& [name,info] : view.files) if (!info.developer || current.developer) total += info.size;
    if (!existsRaw(dest)) {
        const auto stage = dest.parent_path()/randomName();
        require(fs::space(dest.parent_path()).available>=total,"insufficient space for private runtime",Code::io);
        mkdirNew(stage);
        for (const auto& [name,info] : view.files) {
            if (!current.developer && info.developer) continue;
            const auto target = stage / name;
            auto p = stage;
            for (auto& dir : fs::path(name).parent_path()) {
                p /= dir;
                if (!existsRaw(p)) mkdirNew(p);
                require(ordinary(p,true),"linked destination");
            }
            const auto local = generated.find(name);
            if (local != generated.end()) writeNew(target,local->second);
            else duplicate(current.program / name,target,info);
        }
        verifyTree(view,stage,current.developer,{});
        publish(stage,dest,false);
    }
    verifyTree(view,dest,current.developer,{},TreeKind::executionCopy);
    return total;
}

std::vector<std::string> translate(const Request& req,const Plan& plan) {
    const auto install = req.installation.parent / req.installation.folder;
    const auto dev = req.entry.find("developer-")==0 ? std::string("developer-") : std::string();
    const auto fig = plan.runtime/"Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5";
    const auto iris = plan.runtime/"Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022";
    const std::map<std::string,fs::path> keys{
        {"--console",plan.runtime/program(dev+"console")}, {"--gui",plan.runtime/program(dev+"gui")},
        {"--fig5",fig},{"--iris2022",iris},{"--workspace",req.data/"Workspace"}
    };
    const std::set<std::string> paths{
        "--config","-c","--check-config","--validate-config","--workspace","--console","--gui",
        "--data-dir","--fig5","--iris2022","--servers","--cldesc-lexicon","-l"
    };
    std::vector<std::string> result;
    for (std::size_t i=0; i<req.arguments.size(); ++i) {
        auto word = req.arguments[i];
        require(word.find('\0') == word.npos,"NUL in argument");
        auto equal = word.find('=');
        auto key = word.substr(0,equal);
        if (!paths.count(key)) {
            require(word.rfind("--portal-",0)!=0 && key!="--neuron-lab","private process mode");
            if (req.entry=="gui" || req.entry=="console" || req.entry=="developer-gui" || req.entry=="developer-console") {
                require(key!="--generate-cldesc" && key!="-g","generate descriptions from a source checkout");
                // Do not let a combined Qt short option bypass path processing.
                require(key.size()<3 || key.front()!='-' || key[1]=='-' ||
                        key.find_first_of("clg",1)==std::string::npos,"pass each file option separately");
            }
            result.push_back(word);
            continue;
        }
        std::string value;
        if (equal != word.npos) value = word.substr(equal+1);
        else {
            require(++i < req.arguments.size(),"missing path argument");
            value = req.arguments[i];
        }
        require(!value.empty() && value.find('\0') == value.npos,"empty path argument");
        auto builtin = keys.find(key);
        fs::path path;
        if (value == "@default" && builtin != keys.end()) path = builtin->second;
        else {
            path = fs::absolute(fs::u8path(value)).lexically_normal();
            require(!within(path,install)&&!within(path,req.data/"Runtime"), "pass a personal project or workspace");
            if (key=="--config" || key=="-c" || key=="--check-config" || key=="--validate-config") {
                require(path.has_filename() && value.find_last_not_of(" \t\r\n")==value.size()-1,
                        "choose a project ini file");
                folder(path.parent_path());
                require(ordinary(path,false),"select an existing local project without links");
                (void)resourceName(path); // RDK accepts only locally representable names
            }
        }
        if (key == "--gui" || key == "--console") {
            require(path == builtin->second && ordinary(path,false),"select the packaged executable with @default");
        }
        result.push_back(key);
        result.push_back(path.u8string());
    }
    return result;
}
}

Prepared::Prepared(const Request& request) : session(request.installation) {
    const auto& version = session.version();
    const auto role = program(request.entry);
    const auto slot = version.program.parent_path();
    const auto id = slot.filename().string();
    auto source = installed(request.installation,slot,id);
    const auto found = source.files.find(role);
    const bool developer = request.entry.find("developer-")==0;
    require(found!=source.files.end() && found->second.executable && found->second.developer==developer &&
            (!developer || version.developer),"entry unavailable in this edition",Code::unavailable);
    verifyTree(source,version.program,version.developer,{});
    plan_.runtime = request.data/"Runtime"/id;
#ifdef _WIN32
    const auto fits = [&](const std::string& name){
        const auto file = plan_.runtime / name;
        require(file.native().size() < MAX_PATH && file.parent_path().native().size() < MAX_PATH-12,
                "choose a shorter private data directory");
    };
    for (const auto& [name,info] : source.files) if (!info.developer || version.developer) fits(name);
    for (const auto& generated : extras(source,version.developer,plan_.runtime)) fits(generated.first);
#endif
    dataRoot(request.data,request.installation.parent/request.installation.folder);
    Stream preparing(request.data/".nm-user-root",Stream::exclusive);
    plan_.executable = plan_.runtime/role;
    auto suffix = (developer ? "Developer-" : "") + platform;
    plan_.workingDirectory = request.data/"Profile/Platform"/suffix;
    for (const auto& dir : {"Runtime","Workspace","Profile","Profile/Configs","Profile/Platform","Profile/EventsLog"})
        ensure(request.data/dir);
    ensure(plan_.workingDirectory);
    ensure(request.data/"Profile/EventsLog"/suffix);
    // A dispatcher can start both console and GUI children in its own cwd.
    plan_.mirrorBytes = prepare(version,source,plan_.runtime);
#ifndef _WIN32
    // A portal process can start a GUI or a console from the other directory.
    // Use only directories already covered by the per-file mirror verification.
    const auto fonts = (fs::path("Bin/Platform")/suffix/"fonts.conf").generic_string();
    if (source.files.count(fonts)) plan_.fontConfig = (plan_.runtime/fonts).string();
    const auto peer = (role.find("Portal/")==0 ? fs::path("Bin/Platform") : fs::path("Portal")) / suffix;
    for (const auto& entry : {fs::path(role).parent_path(),peer}) {
        const auto prefix = (entry / "lib").generic_string()+"/";
        auto first = source.files.lower_bound(prefix);
        if (first==source.files.end() || first->first.compare(0,prefix.size(),prefix)!=0) continue;
        require(first->second.developer==developer,"library edition mismatch");
        const auto path = plan_.runtime / entry / "lib";
        folder(path);
        auto name=path.string();
        require(name.find_first_of(":;$") == std::string::npos,"choose a directory without loader separators");
        if (!plan_.libraries.empty()) plan_.libraries+=':';
        plan_.libraries+=name;
    }
#endif
    plan_.arguments = translate(request,plan_);
}
}
