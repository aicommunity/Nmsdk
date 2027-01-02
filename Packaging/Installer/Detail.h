#pragma once
#include "InstallCore.h"
#include <array>
#include <cstdint>
#include <map>
#include <set>

namespace nm::setup::detail {
using u64 = std::uint64_t;
#ifdef _WIN32
inline constexpr char launcherName[] = "NeuroModelerLauncher.exe";
#else
inline constexpr char launcherName[] = "NeuroModelerLauncher";
#endif
struct Blob {
    u64 size = 0;
    std::string sha;
};
struct FileInfo : Blob {
    bool developer = false;
    bool executable = false;
    std::string part;
};
struct Layout {
    std::string bytes, pin, version, setupName;
    std::array<unsigned,4> number{};
    Blob setup, base, developer;
    bool standalone = false;
    bool components = false;
    selection::Choices requested{};
    std::map<std::string, Blob> parts;
    std::map<std::string, FileInfo> files;
};

// The only executable outside the application directories is the launcher.
// Schema 1 predates this contract. Never promote an arbitrary legacy entry.
inline const FileInfo* launcher(const Layout& layout) {
    if (!layout.standalone && !layout.components) return nullptr;
    auto it = layout.files.find(launcherName);
    return it==layout.files.end() ? nullptr : &it->second;
}

inline void require(bool test, const char* message, Code code = Code::invalid) {
    if (!test) throw Error(code, message);
}
inline bool isDigest(const std::string& s) {
    return s.size() == 64 && s.find_first_not_of("0123456789abcdef") == std::string::npos &&
           s.find_first_not_of('0') != std::string::npos;
}
inline void cancel(const Hooks& h) {
    if (h.cancelled && h.cancelled()) throw Error(Code::cancelled, "cancelled");
}
inline void phase(const Hooks& h, const std::string& stage) {
    if (h.phase) h.phase(stage);
    cancel(h);
}

class Hash {
    struct Impl;
    std::unique_ptr<Impl> data_;
public:
    Hash();
    ~Hash();
    void add(const void*, std::size_t);
    std::string finish();
};

class Stream {
    struct Impl;
    std::unique_ptr<Impl> file_;
public:
    enum Mode { readOnly, createNew, shared, exclusive };
    Stream(const fs::path&, Mode);
    ~Stream();
    std::size_t read(void*, std::size_t);
    void write(const void*, std::size_t);
    void sync(bool executable = false);
};

bool existsRaw(const fs::path&);
bool ordinary(const fs::path&, bool directory);
void folder(const fs::path&);
void mkdirNew(const fs::path&);
std::string randomName();
void publish(const fs::path& from, const fs::path& to, bool replace);
std::string hashText(const std::string&);
std::string readText(const fs::path&, std::size_t limit);
void writeNew(const fs::path&, const std::string&);
bool matches(const fs::path&, const Blob&, const Hooks& = {});
bool matchesFile(const fs::path&, const FileInfo&, const Hooks& = {});
struct Activation {
    std::vector<std::string> versions;
    bool removing;
    std::string digest;
};
void prepareCreate(const Store&);
Activation activeVersions(const Store&, bool allowRemoving);
Layout load(const Store&, const fs::path&, const std::string& pin);
Layout installed(const Store&, const fs::path& directory, const std::string& id);
void selectParts(Layout&, selection::Choices);
std::string activationId(const Layout&, bool developer);
Layout medium(const Store&, const Source&, const Hooks&);
void consume(const Layout&, const Source&, const fs::path& dest, bool developer,
             const fs::path& previousBase, const Hooks&, const Layout* previous = nullptr);
enum class TreeKind { installed, executionCopy };
void verifyTree(const Layout&, const fs::path& dest, bool developer, const Hooks&,
                TreeKind = TreeKind::installed);
}
