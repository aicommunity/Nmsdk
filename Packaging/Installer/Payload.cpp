#include "Detail.h"

#include <algorithm>
#include <charconv>
#include <limits>
#include <sstream>

namespace nm::setup::detail {
namespace {
constexpr u64 partLimit = 0x7fffffff;
constexpr u64 fileLimit = 512u * 1024u * 1024u;
constexpr std::size_t layoutLimit = 16u * 1024u * 1024u;

std::string fold(std::string s) {
    for (char& c : s) if (c >= 'A' && c <= 'Z') c = char(c - 'A' + 'a');
    return s;
}
void safe(const std::string& path, std::map<std::string,std::string>& prefixes) {
    constexpr auto letters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._/";
    require(!path.empty() && path.size() <= 206 && path.find_first_not_of(letters) == std::string::npos, "unsafe file name");
    std::size_t start = 0;
    for (;;) {
        auto sep = path.find('/', start);
        const auto token = fold(path.substr(start, sep-start));
        require(!token.empty() && token.front() != '.' && token.back() != '.', "unsafe segment");
        const auto stem = token.substr(0, token.find('.'));
        const bool device = stem == "con" || stem == "prn" || stem == "nul" || stem == "aux" ||
            (stem.size() == 4 && (stem.substr(0,3) == "lpt" || stem.substr(0,3) == "com") &&
             stem.back() >= '0' && stem.back() <= '9');
        require(!device, "reserved file name");
        const auto spelling = path.substr(0, sep);
        const auto key = fold(spelling);
        if (sep == std::string::npos) {
            require(prefixes.emplace(key, "").second, "duplicate file or directory");
            break;
        }
        require(prefixes.emplace(key, spelling).first->second == spelling, "file/directory collision or inconsistent case");
        start = sep + 1;
    }
}
u64 positiveInteger(const std::string& value, u64 limit, bool allowZero = true) {
    u64 result = 0;
    auto end = value.data() + value.size();
    auto parsed = std::from_chars(value.data(), end, result);
    require(!value.empty() && (value.front() != '0' || value.size() == 1) &&
            parsed.ec == std::errc{} && parsed.ptr == end && result <= limit && (allowZero || result), "noncanonical number");
    return result;
}

// The reviewed writer emits UTF-8 compact sorted JSON with precisely one LF.
// Accept only this closed schema and the ASCII subset used by the product paths.
// Strings needing escapes and extensions to the schema are deliberately rejected.
struct Cursor {
    const std::string& s;
    std::size_t i = 0;
    bool take(std::string_view expected) {
        if (s.compare(i, expected.size(), expected) != 0) return false;
        i += expected.size();
        return true;
    }
    void expect(std::string_view x) { require(take(x), "noncanonical layout"); }
    std::string string() {
        expect("\"");
        auto last = s.find('"',i);
        require(last != s.npos && last-i <= 206, "unterminated string");
        std::string value = s.substr(i,last-i);
        require(value.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._/") == s.npos,
                "unexpected layout string");
        i = last+1;
        return value;
    }
    void blob(Blob& item, u64 limit, bool empty = false) {
        expect(",\"sha256\":");
        item.sha = string();
        require(isDigest(item.sha), "expected SHA-256");
        expect(",\"size\":");
        const auto end = s.find('}',i);
        require(end != s.npos && end-i <= 10, "bad length");
        item.size = positiveInteger(s.substr(i,end-i),limit,empty);
        i = end+1;
    }
};
// An offline desktop layout cannot be used to install another program role.
// Paths have already passed safe(). Derive the target names from the caller's ABI.
void desktopEntry(const std::string& target, const std::string& name, const FileInfo& file) {
    const bool windows = target == "win-x64-qt5";
    const std::string bin = windows ? "Bin/Platform/Win/" : "Bin/Platform/Linux/";
    const auto suffix = windows ? ".exe" : "";
    const bool gui = name == bin + "NeuroModeler" + suffix;
    const bool console = name == bin + "NeuroModelerConsole" + suffix;
    const auto prefix = [&](const std::string& path){ return name.rfind(path,0) == 0; };
    require(file.executable == (gui || console) &&
            (!gui || file.part == "designer") && (!console || file.part == "console"),
            "unexpected desktop executable");
    require(prefix("Bin/Configs/") == (file.part == "examples"), "unexpected desktop sample");
    require(prefix(bin) || prefix("Bin/Configs/") || prefix("Bin/ClDesc/") || prefix("Bin/Help/") ||
            prefix("Bin/Docs/") || prefix("Bin/Styles/") || prefix("Bin/WatchPresets/") ||
            prefix("Bin/WatchTemplates/") || name == "license.txt", "unexpected desktop folder");
    const auto leaf = fold(name.substr(name.rfind('/') + 1));
    const auto dot = leaf.find_last_of('.');
    const auto ext = dot == std::string::npos ? std::string{} : leaf.substr(dot);
    require((gui || console || ext != ".exe") && ext != ".py" && ext != ".pyc" &&
            ext != ".pyd" && leaf.rfind("python",0) != 0 && leaf.rfind("libpython",0) != 0,
            "unexpected desktop file");
    if (prefix(bin) && !gui && !console)
        require(leaf.rfind("neuromodeler",0) != 0, "unexpected desktop program");
}
const std::set<std::string>& experimentInputs() {
    static const auto files=[] {
        std::set<std::string> paths;
        const std::string fig="Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/";
        const std::string iris="Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022/";
        for (const auto* leaf : {"project.ini","Model_00.xml","Parameters_00.xml","Interface.xml","README.md"}) {
            paths.insert(fig+leaf);
            paths.insert(iris+leaf);
        }
        paths.insert(iris+"input_data.txt");
        return paths;
    }();
    return files;
}

// Roles are fixed by the programs that Launcher can start. Do not let a
// component claim another role or make an ordinary resource executable.
void componentEntry(const std::string& target, const std::string& name, const FileInfo& item) {
    const bool win = target == "win-x64-qt5";
    const std::string platform = win ? "Win/" : "Linux/";
    const std::string suffix = win ? ".exe" : "";
    const std::string bin = "Bin/Platform/", web = "Portal/";
    const auto& part = item.part;
    const auto starts = [&](const std::string& prefix) { return name.rfind(prefix,0)==0; };
    const auto role = [&](const std::string& prefix, const std::string& exe) {
        return name==prefix+platform+exe+suffix;
    };
    const bool executable =
        (part=="console" && role(bin,"NeuroModelerConsole")) ||
        (part=="designer" && role(bin,"NeuroModeler")) ||
        (part=="portal" && role(web,"NeuroModelerPortal")) ||
        (part=="control" && role(web,"NeuroModelerDispatcher")) ||
        (part=="compute" && role(web,"NeuroModelerCompute")) ||
        (part=="developer" && (role(bin+"Developer-","NeuroModelerConsole") ||
                                role(bin+"Developer-","NeuroModeler") ||
                                role(web+"Developer-","NeuroModelerCourseCompute")));
    require(executable==item.executable,"unexpected component executable");
    if (executable) return;
    if (part=="console" || part=="designer" || part=="examples") {
        desktopEntry(target,name,item);
        require(name!="license.txt" && (part=="designer" || !starts("Bin/Help/")), "unexpected desktop resource");
    } else if (part=="profiles") {
        require(experimentInputs().count(name)!=0, "unexpected experiment input");
    } else if (part=="services") {
        require(starts(web+platform) && !starts(web+platform+"data/"),"unexpected shared service resource");
    } else if (part=="common") {
        require(name=="license.txt","unexpected shared resource");
    } else if (part=="developer") {
        require(starts("Developer/") || starts(bin+"Developer-"+platform) ||
                starts(web+"Developer-"+platform),"unexpected developer resource");
    } else if (part=="course" || part=="publications") {
        require(starts("Portal/Content/"+part+"/"),"unexpected learning resource");
    } else {
        require((part=="portal" || part=="control" || part=="compute") &&
                (starts(web+platform) || starts("Portal/Content/"+part+"/")), "unexpected service resource");
    }
    const auto leaf = fold(name.substr(name.rfind('/') + 1));
    require(leaf.size()<4 || leaf.substr(leaf.size()-4)!=".exe","unexpected executable extension");
}

void requireDesktop(const Layout& m) {
    for (const auto* key : {"license.txt","Bin/Help/ru/index.html","Bin/Help/en/index.html"}) {
        const auto row = m.files.find(key);
        require(row!=m.files.end() && row->second.size!=0, "missing license or help");
    }
    require(std::any_of(m.files.begin(),m.files.end(),[](const auto& pair) {
        const auto& name = pair.first;
        return pair.second.part=="examples" && pair.second.size && name.size()>12 &&
               fold(name.substr(name.size()-12))=="/project.ini";
    }), "missing desktop projects");
}

void parse(Layout& m, const std::string& target) {
    Cursor c{m.bytes};
    c.expect("{");
    m.standalone = c.take("\"distribution\":\"standalone\",");
    m.components = !m.standalone && c.take("\"distribution\":\"components\",");
    std::set<std::string> programParts;
    c.expect("\"files\":{");
    std::map<std::string,std::string> prefixes;
    std::string last;
    std::map<std::string,u64> sums;
    unsigned programs = 0;
    do {
        auto name = c.string();
        safe(name,prefixes);
        require(last < name && m.files.size() < 32768, "file order or count");
        last = name;
        auto& item = m.files[name];
        c.expect(":{\"executable\":");
        item.executable = c.take("true");
        if (!item.executable) c.expect("false");
        c.expect(",\"part\":");
        item.part = c.string();
        if ((m.standalone || m.components) && name==launcherName) {
            require(item.executable && item.part==(m.standalone ? "console" : "common"),
                    "unexpected launcher component");
        } else if (m.standalone) {
            require(item.part=="console" || item.part=="designer" || item.part=="examples", "unexpected desktop part");
            desktopEntry(target,name,item);
            if (item.executable) ++programs;
        } else if (m.components) {
            item.developer = item.part=="developer";
            componentEntry(target,name,item);
            if (item.executable) programParts.insert(item.part);
        } else {
            item.developer = item.part=="developer";
            require(item.developer || item.part=="base", "unexpected package part");
        }
        c.blob(item,fileLimit,true);
        require(item.size || !item.executable, "empty executable");
        sums[item.part] += item.size;
    } while (c.take(","));
    c.expect("},\"parts\":{");
    if (m.standalone) {
        require(programs == 2, "incomplete desktop");
        requireDesktop(m);
        for (const std::string part : {"console","designer","examples"}) {
            if (part != "console") c.expect(",");
            c.expect("\""+part+"\":{\"path\":\"payload/"+part+".zip\"");
            auto& blob = m.parts[part];
            c.blob(blob,partLimit);
            require(sums[part] && sums[part] < blob.size, "invalid desktop package size");
        }
    } else if (m.components) {
        requireDesktop(m);
        for (const auto* role : {"console","designer","portal","compute","control"})
            require(programParts.count(role), "missing component program");
        const bool shared=sums.count("profiles")!=0;
        require(shared==(sums.count("services")!=0), "incomplete shared archives");
        if (shared) {
            for (const auto& file : experimentInputs()) {
                const auto it=m.files.find(file);
                require(it!=m.files.end() && it->second.part=="profiles" && it->second.size,
                        "missing experiment input");
            }
        }
        for (const std::string part : selection::archives) {
            if (!shared && (part=="profiles" || part=="services")) continue;
            if (part!="common") c.expect(",");
            c.expect("\""+part+"\":{\"path\":\"payload/"+part+".zip\"");
            auto& blob = m.parts[part];
            c.blob(blob,partLimit);
            require(sums[part] && sums[part] < blob.size, "invalid component package size");
        }
    } else {
        c.expect("\"base\":{\"path\":\"payload/base.zip\"");
        c.blob(m.base,partLimit);
        c.expect(",\"developer\":{\"path\":\"payload/developer.zip\",\"requiresBase\":");
        require(c.string() == m.base.sha, "mismatched base dependency");
        c.blob(m.developer,partLimit);
        require(sums["base"] && sums["developer"] && sums["base"] < m.base.size &&
                sums["developer"] < m.developer.size, "invalid package sizes");
    }
    c.expect("},\"qt\":");
    const auto qt = c.string();
    c.expect(m.components ? ",\"schema\":3," : m.standalone ? ",\"schema\":2," : ",\"schema\":1,");
    c.expect("\"setup\":{\"name\":");
    m.setupName = c.string();
    c.blob(m.setup,fileLimit);
    c.expect(",\"target\":");
    require(c.string() == target, "different installation target");
#ifdef _WIN32
    require(target == "win-x64-qt5" && qt == "5.15.2" && m.setupName == "NeuroModelerSetup.exe", "wrong Windows target");
#else
    require(((target == "linux-x64-qt5" && qt == "5.15.3") || (target == "linux-x64-qt6" && qt == "6.2.4"))
            && m.setupName == "NeuroModelerSetup", "wrong Linux target");
#endif
    c.expect(",\"version\":");
    m.version = c.string();
    c.expect("}\n");
    require(c.i == c.s.size(), "trailing layout bytes");
    std::size_t at = 0;
    for (int k = 0; k < 4; ++k) {
        auto dot = m.version.find('.',at);
        m.number[k] = unsigned(positiveInteger(m.version.substr(at, dot-at), 0xffffffffu));
        if (dot == m.version.npos) {
            require(k >= 2, "short version");
            return;
        }
        at = dot+1;
    }
    throw Error(Code::invalid, "long version");
}

void exact(const fs::path& root, const std::set<std::string>& files, const Hooks& hooks,
           TreeKind kind = TreeKind::installed) {
    folder(root);
    std::set<std::string> dirs;
    for (const auto& name : files) {
        for (auto off = name.find('/'); off != name.npos; off = name.find('/',off+1))
            dirs.insert(name.substr(0,off));
    }
    auto remaining = files;
    for (const auto& e : fs::recursive_directory_iterator(root)) {
        cancel(hooks);
        const auto name = e.path().lexically_relative(root).generic_u8string();
        // UStorage::InitRTlibs creates this directory on the first model load.
        // Keep walking it. No child is accepted, even in a private execution copy.
        if (kind == TreeKind::executionCopy && name == "Bin/RTlibs") {
            require(ordinary(e.path(),true) && dirs.count(name) == 0, "invalid runtime library directory");
            continue;
        }
        if (ordinary(e.path(),true)) require(dirs.erase(name) == 1, "unexpected directory");
        else require(ordinary(e.path(),false) && remaining.erase(name) == 1, "unexpected file or link");
    }
    require(dirs.empty() && remaining.empty(), "missing files");
}

std::string le16(u64 n) {
    return std::string{char(n & 255), char((n >> 8) & 255)};
}
std::string le32(u64 n) {
    return le16(n) + le16(n >> 16);
}
std::uint32_t crc32(std::uint32_t crc, const char* data, std::size_t n) {
    static const auto table = [] {
        std::array<std::uint32_t,256> entries{};
        for (std::uint32_t i = 0; i < entries.size(); ++i) {
            auto c = i;
            for (int bit = 0; bit != 8; ++bit) c = (c >> 1) ^ ((c & 1) ? 0xedb88320u : 0u);
            entries[i] = c;
        }
        return entries;
    }();
    for (std::size_t i = 0; i < n; ++i) crc = table[(crc ^ static_cast<unsigned char>(data[i])) & 255] ^ (crc >> 8);
    return crc;
}

// A read-through check of the deterministic, non-seekable ZIP_STORED writer in layout.py.
// No path, offset or size is taken from a ZIP entry.
struct Reader {
    Stream input;
    Hash hash;
    u64 offset = 0;
    explicit Reader(const fs::path& p) : input(p, Stream::readOnly) {}
    void read(char* out, std::size_t n) {
        for (std::size_t pos=0; pos<n;) {
            auto got = input.read(out+pos,n-pos);
            require(got > 0, "truncated archive");
            pos += got;
        }
        offset += n;
        hash.add(out,n);
    }
    void expect(const std::string& value) {
        std::string bytes(value.size(),'\0');
        read(bytes.data(),bytes.size());
        require(bytes == value, "archive not produced by the reviewed writer");
    }
    void finish(const Blob& info) {
        char c = 0;
        require(offset == info.size && input.read(&c,1) == 0 && hash.finish() == info.sha,
                "package digest mismatch", Code::changed);
    }
};

fs::path makeParents(const fs::path& root, const std::string& name) {
    folder(root);
    const fs::path relative(name);
    auto p = root;
    for (const auto& part : relative.parent_path()) {
        p /= part;
        if (!existsRaw(p)) mkdirNew(p);
        require(ordinary(p,true), "linked staging directory");
    }
    return root / relative;
}
std::uint32_t payload(Reader& reader, const fs::path& dest, const std::string& name,
                      const FileInfo& info, const Hooks& hooks) {
    fs::path target, temp;
    std::unique_ptr<Stream> output;
    if (!dest.empty()) {
        target = makeParents(dest,name);
        // A temporary leaf in a deep sample directory can exceed MAX_PATH before
        // the approved destination does. The private root is on the same volume.
        temp = dest / randomName();
        output = std::make_unique<Stream>(temp,Stream::createNew);
    }
    try {
        Hash member;
        std::uint32_t crc = 0xffffffffu;
        char data[65536];
        for (u64 left = info.size; left;) {
            cancel(hooks);
            auto count = static_cast<std::size_t>(std::min<u64>(left,sizeof data));
            reader.read(data,count);
            member.add(data,count);
            crc = crc32(crc,data,count);
            if (output) output->write(data,count);
            left -= count;
        }
        require(member.finish() == info.sha, "file digest mismatch", Code::changed);
        if (output) {
            folder(target.parent_path());
            output->sync(info.executable);
            output.reset();
            publish(temp,target,false);
        }
        return ~crc;
    } catch (...) {
        output.reset();
        std::error_code ec;
        if (!temp.empty()) {
            try { folder(temp.parent_path()); if (ordinary(temp,false)) fs::remove(temp,ec); } catch (...) {}
        }
        throw;
    }
}
void archive(const fs::path& path, const Layout& layout, const std::string& part,
             const Blob& info, const fs::path& dest, const Hooks& hooks) {
    require(path.is_absolute() && ordinary(path,false), "missing package", Code::unavailable);
    folder(path.parent_path());
    require(fs::file_size(path) == info.size, "archive length mismatch", Code::changed);
    Reader stream(path);
    std::string central;
    u64 count = 0;
    for (const auto& [name, file] : layout.files) {
        if (file.part != part) continue;
        cancel(hooks);
        const auto offset = stream.offset;
        const auto common = le16(20) + le16(8) + le16(0) + le16(0) + le16(33);
        const auto lengths = le16(name.size()) + le16(0);
        stream.expect("PK\003\004" + common + std::string(12,'\0') + lengths + name);
        const auto crc = payload(stream,dest,name,file,hooks);
        const auto sizes = le32(crc) + le32(file.size) + le32(file.size);
        stream.expect("PK\007\010" + sizes);
        central += "PK\001\002" + le16(0x314) + common + sizes + lengths + std::string(6,'\0')
                 + le32((file.executable ? 0100755u : 0100644u) << 16) + le32(offset) + name;
        ++count;
    }
    auto begin = stream.offset;
    stream.expect(central);
    stream.expect("PK\005\006" + le32(0) + le16(count) + le16(count) + le32(central.size()) + le32(begin) + le16(0));
    stream.finish(info);
}
}

Layout load(const Store& store, const fs::path& file, const std::string& pin) {
    require(isDigest(pin) && std::find(store.approved.begin(), store.approved.end(), pin) != store.approved.end(),
            "release not approved", Code::unavailable);
    Layout layout;
    layout.bytes = readText(file,layoutLimit);
    layout.pin = hashText(layout.bytes);
    require(layout.pin == pin, "unexpected layout digest", Code::changed);
    parse(layout,store.target);
    return layout;
}

// Slot IDs address the exact set of explicit choices as well as the release.
// The approved digest always covers the unmodified publisher's document.
// Keep a single self-contained JSON document for crash recovery and Runtime.
void selectParts(Layout& layout, selection::Choices requested) {
    require(layout.components && layout.requested.none() && requested.any(), "missing component selection");
    const auto chosen = selection::resolve(requested);
    const auto filter = [&](auto& entries, const auto& part) {
        for (auto it=entries.begin();it!=entries.end();) {
            if (!selection::needs(chosen,part(*it))) it=entries.erase(it);
            else ++it;
        }
    };
    filter(layout.parts,[](const auto& x){return x.first;});
    filter(layout.files,[](const auto& x){return x.second.part;});
    layout.requested = requested;
    layout.bytes.pop_back(); // parse() requires one trailing LF
    layout.bytes = "{\"choices\":\""+requested.to_string()+"\",\"layout\":"+layout.bytes+"}\n";
    require(layout.bytes.size()<=layoutLimit, "component selection exceeds layout limit");
}

std::string activationId(const Layout& layout, bool developer) {
    require(!layout.components || (layout.requested.any() && layout.parts.count("developer")==unsigned(developer)),
            "wrong component edition");
    return (layout.components ? hashText(layout.bytes) : layout.pin) + (developer ? "d" : "b");
}

Layout installed(const Store& store, const fs::path& directory, const std::string& id) {
    require(id.size()==65 && isDigest(id.substr(0,64)), "invalid installation entry");
    const auto bytes = readText(directory/"layout.json",layoutLimit);
    require(hashText(bytes)==id.substr(0,64), "unexpected layout digest", Code::changed);
    Layout layout;
    Cursor prefix{bytes};
    const bool selected = prefix.take("{\"choices\":");
    selection::Choices mask;
    if (selected) {
        const auto bits = prefix.string();
        require(bits.size()==mask.size() && bits.find_first_not_of("01")==bits.npos, "invalid choices");
        mask = selection::Choices(bits);
        prefix.expect(",\"layout\":");
        require(bytes.size()>prefix.i+2 && bytes.compare(bytes.size()-2,2,"}\n")==0,"missing selection layout");
        layout.bytes = bytes.substr(prefix.i,bytes.size()-prefix.i-2)+"\n";
    } else layout.bytes = bytes;
    layout.pin = hashText(layout.bytes);
    require(std::find(store.approved.begin(),store.approved.end(),layout.pin)!=store.approved.end(),
            "release not approved", Code::unavailable);
    parse(layout,store.target);
    require(layout.components==selected, "unexpected choice record");
    if (selected) selectParts(layout,mask);
    require(bytes==layout.bytes && (!layout.standalone || id.back()=='b') &&
            activationId(layout,id.back()=='d')==id, "different distribution");
    return layout;
}

Layout medium(const Store& store, const Source& src, const Hooks& hooks) {
    folder(src.expanded);
    auto layout = load(store,src.expanded / "layout.json",src.pin);
    std::set<std::string> files = {"layout.json",layout.setupName};
    require(layout.standalone == (src.type == Media::standalone), "different distribution");
    require(layout.components || src.requested.none(), "component medium required");
    if (layout.standalone || (layout.components && src.type==Media::full)) {
        for (const auto& pair : layout.parts) files.insert("payload/"+pair.first+".zip");
    } else if (src.type == Media::full) {
        files.insert("payload/base.zip");
        files.insert("payload/developer.zip");
    } else {
        require(src.type == Media::lite && bool(src.acquire), "Lite needs a local payload provider", Code::unavailable);
    }
    exact(src.expanded,files,hooks);
    require(matches(src.expanded / layout.setupName,layout.setup,hooks), "setup changed", Code::changed);
    return layout;
}
void consume(const Layout& layout, const Source& src, const fs::path& dest, bool developer,
             const fs::path& previousBase, const Hooks& hooks, const Layout* previous) {
    if (layout.components) {
        require(layout.requested.any() && layout.parts.count("developer")==unsigned(developer) &&
                (previousBase.empty() || (previous && previous->pin==layout.pin)), "wrong component edition");
        for (const auto& [part,info] : layout.parts) {
            phase(hooks,part);
            if (!previousBase.empty() && previous->parts.count(part)) {
                folder(previousBase);
                for (const auto& [name,row] : layout.files) if (row.part==part) {
                    cancel(hooks);
                    const auto input=previousBase/name;
                    folder(input.parent_path());
                    Reader reader(input);
                    payload(reader,dest,name,row,hooks);
                    reader.finish(row);
                }
                continue;
            }
            const auto key = "payload/"+part+".zip";
            const auto path = src.type==Media::lite ? src.acquire(key,info.size,info.sha) : src.expanded/key;
            archive(path,layout,part,info,dest,hooks);
        }
        return;
    }
    if (layout.standalone) {
        require(src.type == Media::standalone && !developer && previousBase.empty(), "different distribution");
        for (const auto& [part,info] : layout.parts) {
            phase(hooks,part);
            archive(src.expanded/"payload"/(part+".zip"),layout,part,info,dest,hooks);
        }
        return;
    }
    for (bool addon : {false,true}) {
        const auto& info = addon ? layout.developer : layout.base;
        const std::string key = addon ? "payload/developer.zip" : "payload/base.zip";
        const bool wanted = addon ? developer : previousBase.empty();
        if (src.type == Media::full || wanted) {
            phase(hooks,addon ? "developer" : "base");
            const auto path = src.type == Media::full ? src.expanded / key : src.acquire(key,info.size,info.sha);
            cancel(hooks);
            archive(path,layout,addon ? "developer" : "base",info,wanted ? dest : fs::path{},hooks);
        }
    }
    if (!previousBase.empty()) {
        folder(previousBase);
        for (const auto& [name,file] : layout.files) if (!file.developer) {
            const auto input = previousBase / name;
            folder(input.parent_path());
            Reader fileReader(input);
            payload(fileReader,dest,name,file,hooks);
            fileReader.finish(file);
        }
    }
}
void verifyTree(const Layout& layout, const fs::path& dest, bool developer, const Hooks& hooks, TreeKind kind) {
    require(!layout.standalone || !developer,"different distribution");
    std::set<std::string> names;
    for (const auto& [name,file] : layout.files) if (!file.developer || developer) names.insert(name);
    exact(dest,names,hooks,kind);
    for (const auto& name : names) {
        const auto path = dest / name;
        if (matchesFile(path,layout.files.at(name),hooks)) continue;
        if (kind == TreeKind::executionCopy) {
            // Generated INIs bind the private copy to its absolute location.
            // Never fix up a copy that failed verification or disclose its path.
            if (path.filename()=="NeuroModeler.ini" || path.filename()=="NeuroModelerConsole.ini")
                throw Error(Code::changed, "Runtime INI differs from the expected settings for this data path. "
                            "If moving data, keep the backup and copy personal data without Runtime to a new --data directory.");
            throw Error(Code::changed, "private Runtime file changed");
        }
        throw Error(Code::changed, "installed file changed");
    }
}
}
