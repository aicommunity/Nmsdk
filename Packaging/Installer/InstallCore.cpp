#include "Detail.h"

#include <algorithm>
#include <sstream>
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

namespace nm::setup {
using namespace detail;
namespace {
constexpr char marker[] = "NeuroModeler local installation 1\n";
constexpr char magic[] = "NeuroModeler current 1\n";
using History = std::vector<std::string>;

fs::path location(const Store& store) {
    folder(store.parent);
    require(store.parent.has_relative_path() && !store.folder.empty() && store.folder == store.folder.filename()
            && store.folder != "." && store.folder != "..", "choose a single new directory in user storage");
#ifdef _WIN32
    auto name = store.folder.native();
    require(name.find_first_of(L"\\/:?*\"<>|") == name.npos && name.back() != L' ' && name.back() != L'.' &&
            name.find(L'\0') == name.npos, "unsupported folder");
    wchar_t windows[MAX_PATH+1]{};
    const auto n = GetWindowsDirectoryW(windows,MAX_PATH+1);
    require(n && n <= MAX_PATH, "cannot identify system directory");
    const auto first = (*store.parent.relative_path().begin()).native();
    for (auto block : {L"Windows",L"Program Files",L"Program Files (x86)",L"ProgramData",L"Recovery"})
        require(_wcsicmp(first.c_str(),block) != 0, "choose a private user folder");
    for (auto dir = store.parent; dir.has_relative_path(); dir = dir.parent_path())
        require(!fs::equivalent(dir,windows), "system directory");
#else
    require(store.folder.native().find('\0') == std::string::npos, "unsupported folder");
    const auto first = *store.parent.relative_path().begin();
    for (auto forbidden : {"bin","boot","dev","etc","lib","lib64","proc","run","sbin","sys","usr","var","opt"})
        require(first != forbidden, "choose a private user folder");
    struct stat s{};
    require(stat(store.parent.c_str(),&s) == 0 && s.st_uid == geteuid() && !(s.st_mode & (S_IWGRP|S_IWOTH)),
            "private parent directory required");
#endif
    return store.parent / store.folder;
}

void quiet(const Hooks& hooks) {
    cancel(hooks);
    if (hooks.projectOpen && hooks.projectOpen())
        throw Error(Code::busy, "close the open project and all application windows");
}

std::unique_ptr<Stream> lock(const fs::path& root, Stream::Mode mode) {
    folder(root);
    folder(root / "versions");
    auto guard = root / ".use";
    require(readText(guard,sizeof marker) == marker, "unknown installation");
    return std::make_unique<Stream>(guard,mode);
}
std::string encode(const History& history) {
    std::string text = magic;
    require(!history.empty() && history.size() <= 256, "invalid version count");
    for (const auto& entry : history) text += entry + '\n';
    return text + hashText(text) + '\n';
}
History readHistory(const fs::path& p) {
    const auto text = readText(p,32768);
    std::istringstream lines(text);
    std::string line;
    require(bool(std::getline(lines,line)) && line + '\n' == magic, "unknown activation record");
    History result;
    std::set<std::string> seen;
    while (std::getline(lines,line) && line.size() == 65) {
        require(isDigest(line.substr(0,64)) && (line.back() == 'b' || line.back() == 'd') && seen.insert(line).second,
                "invalid installation entry");
        result.push_back(line);
    }
    require(text == encode(result), "activation record changed", Code::changed);
    return result;
}
struct Release {
    Layout layout;
    Version version;
};
Release reopen(const Store& store, const fs::path& root, const std::string& id) {
    const auto dir = root / "versions" / id;
    folder(dir);
    auto layout = installed(store,dir,id);
    Version version{layout.version, id.back() == 'd', layout.pin, dir / "program"};
    return {std::move(layout),version};
}

bool eraseSame(const fs::path& path, const std::string& text) {
    if (!ordinary(path,false) || readText(path,text.size()) != text) return false;
    return fs::remove(path);
}
// The per-version copy is covered by the approved layout. Publish an independent
// entry at the root on initial creation. Do not copy via links or run the file.
void stageLauncher(const fs::path& stage, const fs::path& program, const FileInfo& pin) {
    const auto source = program / launcherName;
    const auto target = stage / launcherName;
    require(matchesFile(source,pin), "invalid launcher", Code::changed);
    Stream input(source,Stream::readOnly);
    Stream output(target,Stream::createNew);
    char bytes[65536];
    u64 left = pin.size;
    while (const auto n = input.read(bytes,sizeof bytes)) {
        require(n<=left,"launcher size changed",Code::changed);
        output.write(bytes,n);
        left-=n;
    }
    require(!left,"launcher truncated",Code::changed);
    output.sync(true);
}
void emptyDir(const fs::path& dir) {
    if (ordinary(dir,true)) {
        std::error_code ec;
        fs::remove(dir,ec); // only an empty directory can be removed
    }
}
bool parentsIntact(const fs::path& root, const fs::path& rel) {
    if (!ordinary(root,true)) return false;
    fs::path dir = root;
    for (const auto& step : rel.parent_path()) {
        dir /= step;
        if (!ordinary(dir,true)) return false;
    }
    return true;
}
void removeKnown(const fs::path& dir, const Layout& layout, bool developer, Removal& report) {
    if (!ordinary(dir,true)) return;
    folder(dir);
    auto program = dir / "program";
    std::set<fs::path> parents;
    for (const auto& [name,info] : layout.files) {
        if (info.developer && !developer) continue;
        fs::path rel(name);
        if (!parentsIntact(program,rel)) continue;
        const auto p = program / rel;
        for (auto q = rel.parent_path(); !q.empty(); q = q.parent_path()) parents.insert(q);
        if (!existsRaw(p)) continue;
        if (!matchesFile(p,info) || !parentsIntact(program,rel)) {
            ++report.retained;
            continue;
        }
        require(fs::remove(p), "cannot remove known file", Code::io);
        ++report.removed;
    }
    for (auto it = parents.rbegin(); it != parents.rend(); ++it)
        if (parentsIntact(program,*it)) emptyDir(program / *it);
    emptyDir(program);
}
void discard(const fs::path& dir, const Layout& layout, bool developer) noexcept {
    // Cleanup must never recurse through unknown paths or delete foreign files.
    try {
        if (!ordinary(dir,true)) return;
        Removal ignored;
        removeKnown(dir,layout,developer,ignored);
        eraseSame(dir / "layout.json",layout.bytes);
        emptyDir(dir);
    } catch (...) {}
}
// Publication uses one sealed next pointer. If the process died after moving a
// new slot and before committing that pointer, current still selects the old tree.
// Remove only an independently re-authorized, complete and unchanged orphan.
void recover(const Store& store, const fs::path& root, const History& before) {
    const auto next = root / ".next";
    if (!existsRaw(next)) return;
    const auto planned = readHistory(next);
    History expected{planned.front()};
    for (const auto& id : before) if (id != planned.front()) expected.push_back(id);
    require(planned == expected && planned != before, "unrecognized recovery state", Code::changed);
    if (planned.size() > before.size()) {
        const auto candidate = root / "versions" / planned.front();
        if (existsRaw(candidate)) {
            auto pending = reopen(store,root,planned.front());
            verifyTree(pending.layout,pending.version.program,pending.version.developer,{});
            discard(candidate,pending.layout,pending.version.developer);
            require(!existsRaw(candidate), "recovery left unrecognized content", Code::changed);
        }
    }
    require(eraseSame(next,encode(planned)), "recovery state changed", Code::changed);
}
void activate(const fs::path& root, const History& before, const History& after,
              const Layout& layout, const Version& version, const Hooks& hooks,
              const std::function<void()>& transfer = {}) {
    const auto path = root / "current";
    const auto temp = root / ".next";
    const auto journal = root / randomName();
    const auto text = encode(after);
    writeNew(journal,text);
    try { publish(journal,temp,false); }
    catch (...) {
        try { eraseSame(journal,text); } catch (...) {}
        throw;
    }
    try {
        if (transfer) transfer();
        phase(hooks,"before-switch");
        folder(root);
        folder(version.program.parent_path());
        require(readText(temp,32768) == text && readHistory(path) == before, "switch conflict", Code::changed);
        require(readText(version.program.parent_path() / "layout.json", layout.bytes.size()) == layout.bytes,
                "candidate index changed", Code::changed);
        verifyTree(layout,version.program,version.developer,hooks);
        quiet(hooks);
        publish(temp,path,true); // last operation that can fail before commit
    } catch (...) {
        try { eraseSame(temp,text); } catch (...) {}
        throw;
    }
}
}

void detail::prepareCreate(const Store& store) {
    require(!existsRaw(location(store)), "installation folder occupied", Code::changed);
}
detail::Activation detail::activeVersions(const Store& store, bool allowRemoving) {
    const auto root = location(store);
    const auto use = lock(root,Stream::shared);
    const bool retiring = existsRaw(root / ".removing");
    require(!retiring || (allowRemoving && !existsRaw(root / "current")),
            "finish pending removal", Code::changed);
    auto history = readHistory(root / (retiring ? ".removing" : "current"));
    return {history,retiring,hashText(encode(history))};
}

struct Session::Data {
    std::unique_ptr<Stream> use;
    Version active;
};
Session::Session(const Store& store) : data_(std::make_unique<Data>()) {
    const auto root = location(store);
    data_->use = lock(root,Stream::shared);
    const auto state = readHistory(root / "current");
    auto current = reopen(store,root,state.front());
    folder(current.version.program);
    data_->active = std::move(current.version);
}
Session::~Session() = default;
const Version& Session::version() const { return data_->active; }

void verifyMedium(const Store& store, const Source& src, bool developer, const Hooks& hooks) {
    phase(hooks,"index");
    auto index = medium(store,src,hooks);
    if (index.components) selectParts(index,src.requested);
    consume(index,src,{},developer,{},hooks);
    cancel(hooks);
}

Version install(const Store& store, const Source& src, Action action, const Hooks& hooks) {
    const auto root = location(store);
    const bool create = action == Action::create;
    require(create || action == Action::change || action == Action::update || action == Action::addDeveloper, "unknown installation action");
    quiet(hooks);
    std::unique_ptr<Stream> use;
    History before;
    Release previous;
    if (create) {
        require(!existsRaw(root), "installation folder occupied", Code::changed);
    } else {
        use = lock(root,Stream::exclusive);
        phase(hooks,"locked");
        before = readHistory(root / "current");
        recover(store,root,before);
        previous = reopen(store,root,before.front());
    }
    phase(hooks,"index");
    auto layout = medium(store,src,hooks);
    bool developer = action == Action::addDeveloper || previous.version.developer;
    require((create || layout.standalone == previous.layout.standalone) &&
            (!layout.standalone || !developer), "different distribution");
    if (layout.components) {
        require(action!=Action::addDeveloper, "change components instead");
        auto choices=src.requested;
        if (action==Action::update) {
            require(choices.none(), "update preserves selection");
            choices=previous.layout.components ? previous.layout.requested :
                    selection::legacy(previous.version.developer);
        }
        selectParts(layout,choices);
        developer=layout.parts.count("developer")!=0;
    } else {
        require(!previous.layout.components && action!=Action::change, "component medium required");
    }
    fs::path base;
    if (!create) {
        if (action == Action::change) {
            require(previous.layout.components && layout.pin==previous.version.pin &&
                    layout.requested!=previous.layout.requested, "change requires different choices for this release", Code::changed);
        } else if (action == Action::addDeveloper) {
            require(!previous.version.developer && layout.pin == previous.version.pin,
                    "Developer requires the same installed base", Code::changed);
            base = previous.version.program;
        } else {
            require(layout.number > previous.layout.number, "update must advance version", Code::changed);
        }
        verifyTree(previous.layout,previous.version.program,previous.version.developer,hooks);
    }
    const auto id = activationId(layout,developer);
    History after{id};
    for (const auto& item : before) if (item != id) after.push_back(item);
    const auto finalDir = root / "versions" / id;
    Version version{layout.version,developer,layout.pin,finalDir / "program"};
    auto temporary = randomName();
#ifdef _WIN32
    // Keep staging comparable with a short destination. mkdirNew is exclusive,
    // a name collision is an error and never adopts an existing directory.
    if (create) temporary = "." + temporary.substr(temporary.size()-12);
#endif
    const auto stage = (create ? store.parent : root) / temporary;
    const auto candidate = create ? stage / "versions" / id : stage;
#ifdef _WIN32
    // The final user-selected directory can be considerably deeper than stage.
    // Do not assume the system or every installed tool opts in to long paths.
    for (const auto& program : {version.program, candidate / "program"}) {
        const auto fits = [](const fs::path& file) {
            require(file.native().size() < MAX_PATH && file.parent_path().native().size() < MAX_PATH-12,
                    "choose a shorter private installation directory");
        };
        fits(program / randomName());
        for (const auto& [name,info] : layout.files)
            if (!info.developer || developer) fits(program / name);
    }
#endif
    const auto state = encode(after);
    bool owned = false;
    bool moved = false;
    try {
        const bool known = std::find(before.begin(),before.end(),id) != before.end();
        if (known) {
            require(!create, "bad history");
            if (action!=Action::change || src.type!=Media::lite)
                consume(layout,src,{},developer,{},hooks);
            verifyTree(layout,version.program,developer,hooks);
        } else {
            require(!existsRaw(finalDir), "unexpected version already present", Code::changed);
            mkdirNew(stage);
            owned = true;
            if (create) {
                mkdirNew(stage / "versions");
                mkdirNew(candidate);
                writeNew(stage / ".use",marker);
                writeNew(stage / "current",state);
            }
            writeNew(candidate / "layout.json",layout.bytes);
            mkdirNew(candidate / "program");
            if (action==Action::change && src.type==Media::lite) base=previous.version.program;
            consume(layout,src,candidate / "program",developer,base,hooks,&previous.layout);
            if (create && launcher(layout)) stageLauncher(stage,candidate/"program",*launcher(layout));
            phase(hooks,"prepared");
            verifyTree(layout,candidate / "program",developer,hooks);
            if (create) {
                phase(hooks,"before-switch");
                require(readText(stage / ".use",sizeof marker) == marker && readHistory(stage / "current") == after &&
                        readText(candidate / "layout.json",layout.bytes.size()) == layout.bytes,
                        "first activation changed", Code::changed);
                verifyTree(layout,candidate / "program",developer,hooks);
                if (const auto* pin=launcher(layout))
                    require(matchesFile(stage/launcherName,*pin,hooks),"launcher changed",Code::changed);
                quiet(hooks);
                publish(stage,root,false);
                return version;
            }
        }
        activate(root,before,after,layout,version,hooks,[&]{
            if (owned) {
                folder(root / "versions");
                publish(candidate,finalDir,false);
                moved = true;
            }
        });
        return version;
    } catch (...) {
        if (owned) discard(moved ? finalDir : candidate,layout,developer);
        if (create && owned) {
            try {
                if (ordinary(stage,true)) {
                    if (const auto* pin=launcher(layout); pin && matchesFile(stage/launcherName,*pin))
                        fs::remove(stage/launcherName);
                    eraseSame(stage / ".use",marker);
                    eraseSame(stage / "current",state);
                    emptyDir(stage / "versions");
                    emptyDir(stage);
                }
            } catch (...) {}
        }
        throw;
    }
}

Version rollback(const Store& store, const Hooks& hooks) {
    const auto root = location(store);
    auto use = lock(root,Stream::exclusive);
    phase(hooks,"locked");
    quiet(hooks);
    const auto before = readHistory(root / "current");
    recover(store,root,before);
    require(before.size() >= 2, "no previous release", Code::unavailable);
    auto after = before;
    std::swap(after[0],after[1]);
    auto target = reopen(store,root,after[0]);
    require(reopen(store,root,before[0]).layout.standalone==target.layout.standalone, "different distribution");
    activate(root,before,after,target.layout,target.version,hooks);
    return std::move(target.version);
}

Removal uninstall(const Store& store, const Hooks& hooks) {
    const auto root = location(store);
    auto use = lock(root,Stream::exclusive);
    phase(hooks,"locked");
    quiet(hooks);
    auto retiring = root / ".removing";
    const bool resume = existsRaw(retiring);
    require(!resume || !existsRaw(root / "current"), "conflicting removal state");
    const fs::path source = resume ? retiring : root / "current";
    const auto state = readHistory(source);
    if (!resume) recover(store,root,state);
    std::vector<Release> releases;
    for (const auto& id : state) {
        auto slot = root / "versions" / id;
        if (resume && !existsRaw(slot)) continue;
        folder(slot);
        if (resume && !existsRaw(slot / "layout.json")) continue;
        releases.push_back(reopen(store,root,id));
    }
    phase(hooks,"before-remove");
    require(state == readHistory(source), "removal state changed", Code::changed);
    quiet(hooks);
    if (!resume) publish(source,retiring,false);
    // Cancellation stops at the commit point. If an I/O error follows, .removing
    // disables launch and allows the same operation to be resumed.
    Removal result;
    const auto entry = root / launcherName;
    if (existsRaw(entry)) {
        bool declared = false;
        for (const auto& item : releases) {
            const auto* pin=launcher(item.layout);
            if (!pin) continue;
            declared = true;
            if (!matchesFile(entry,*pin)) continue;
            require(fs::remove(entry),"cannot remove launcher",Code::io);
            ++result.removed;
            break;
        }
        if (declared && existsRaw(entry)) ++result.retained;
    }
    for (const auto& item : releases)
        removeKnown(item.version.program.parent_path(),item.layout,item.version.developer,result);
    for (const auto& item : releases) {
        const auto slot = item.version.program.parent_path();
        folder(slot);
        require(eraseSame(slot / "layout.json", item.layout.bytes), "retained a changed inventory", Code::changed);
        emptyDir(slot);
    }
    require(eraseSame(retiring,encode(state)), "retained a changed retirement record", Code::changed);
    use.reset();
    eraseSame(root / ".use",marker);
    emptyDir(root / "versions");
    emptyDir(root);
    result.folderRemains = existsRaw(root);
    return result;
}
}
