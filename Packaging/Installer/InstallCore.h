#pragma once

#include "Selection.h"
#include <cstdint>
#include <filesystem>
#include <functional>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

// Local, unprivileged installation. All paths are absolute; no executable is launched.
namespace nm::setup {
namespace fs = std::filesystem;

enum class Code { invalid, changed, busy, cancelled, io, unavailable };
struct Error : std::runtime_error {
    Code code;
    Error(Code c, const std::string& reason) : std::runtime_error(reason), code(c) {}
};

struct Store {
    fs::path parent;     // Existing user-owned application directory chosen by the trusted host
    fs::path folder;     // Exactly one new name below parent
    std::string target;  // Expected ABI, not read from the medium
    std::vector<std::string> approved; // SHA-256 pins from the release authority, including installed versions
};

enum class Action { create, addDeveloper, update, change };
enum class Media { full, lite, standalone };
struct Source {
    fs::path expanded;  // Exact expanded Full, Lite or standalone media
    std::string pin;    // Independently selected release
    Media type = Media::full;
    // Lite only. Return a checked local regular file for this release key.
    // The core verifies every byte before publishing anything.
    std::function<fs::path(const std::string& key, std::uint64_t size, const std::string& sha256)> acquire;
    selection::Choices requested{}; // Explicit selection for a component medium.
};

struct Hooks {
    std::function<bool()> cancelled;
    // Additional veto for unsaved work or an older nonparticipating process.
    std::function<bool()> projectOpen;
    // Phase names contain no user data. Throwing before activation aborts the operation.
    std::function<void(const std::string&)> phase;
};

struct Version {
    std::string version;
    bool developer = false;
    std::string pin;
    fs::path program;
};
struct Removal {
    std::size_t removed = 0;
    std::size_t retained = 0; // Changed known files, not unrelated additions
    bool folderRemains = false;
};

// Acquire before resolving an executable or loading any project, hold until the last
// participating process exits. There is no enumeration or termination of processes.
class Session {
    struct Data;
    std::unique_ptr<Data> data_;
public:
    explicit Session(const Store&);
    ~Session();
    const Version& version() const;
};

void verifyMedium(const Store&, const Source&, bool includeDeveloper, const Hooks& = {});
Version install(const Store&, const Source&, Action, const Hooks& = {});
Version rollback(const Store&, const Hooks& = {});
Removal uninstall(const Store&, const Hooks& = {});
}
