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
void parse(Layout& m, const std::string& target) {
    Cursor c{m.bytes};
    c.expect("{\"files\":{");
    std::map<std::string,std::string> prefixes;
    std::string last;
    u64 sums[] = {0,0};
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
        item.developer = c.take("\"developer\"");
        if (!item.developer) c.expect("\"base\"");
        c.blob(item,fileLimit,true);
        require(item.size || !item.executable, "empty executable");
        sums[item.developer] += item.size;
    } while (c.take(","));
    c.expect("},\"parts\":{\"base\":{\"path\":\"payload/base.zip\"");
    c.blob(m.base,partLimit);
    c.expect(",\"developer\":{\"path\":\"payload/developer.zip\",\"requiresBase\":");
    require(c.string() == m.base.sha, "mismatched base dependency");
    c.blob(m.developer,partLimit);
    require(sums[0] && sums[1] && sums[0] < m.base.size && sums[1] < m.developer.size, "invalid package sizes");
    c.expect("},\"qt\":");
    const auto qt = c.string();
    c.expect(",\"schema\":1,\"setup\":{\"name\":");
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
void archive(const fs::path& path, const Layout& layout, bool developer,
             const fs::path& dest, const Hooks& hooks) {
    const auto& info = developer ? layout.developer : layout.base;
    require(path.is_absolute() && ordinary(path,false), "missing package", Code::unavailable);
    folder(path.parent_path());
    require(fs::file_size(path) == info.size, "archive length mismatch", Code::changed);
    Reader stream(path);
    std::string central;
    u64 count = 0;
    for (const auto& [name, file] : layout.files) {
        if (file.developer != developer) continue;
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

Layout medium(const Store& store, const Source& src, const Hooks& hooks) {
    folder(src.expanded);
    auto layout = load(store,src.expanded / "layout.json",src.pin);
    std::set<std::string> files = {"layout.json",layout.setupName};
    if (src.type == Media::full) {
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
             const fs::path& previousBase, const Hooks& hooks) {
    for (bool addon : {false,true}) {
        const auto& info = addon ? layout.developer : layout.base;
        const std::string key = addon ? "payload/developer.zip" : "payload/base.zip";
        const bool wanted = addon ? developer : previousBase.empty();
        if (src.type == Media::full || wanted) {
            phase(hooks,addon ? "developer" : "base");
            const auto path = src.type == Media::full ? src.expanded / key : src.acquire(key,info.size,info.sha);
            cancel(hooks);
            archive(path,layout,addon,wanted ? dest : fs::path{},hooks);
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
    std::set<std::string> names;
    for (const auto& [name,file] : layout.files) if (!file.developer || developer) names.insert(name);
    exact(dest,names,hooks,kind);
    for (const auto& name : names)
        require(matchesFile(dest / name,layout.files.at(name),hooks), "installed file changed", Code::changed);
}
}
