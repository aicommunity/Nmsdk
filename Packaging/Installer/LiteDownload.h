#pragma once
#include "InstallCore.h"

namespace nm::setup {
// Supplied by the release authority, never extracted from a download or a URL field in layout.json.
struct LiteOrigin {
    std::string pin;   // SHA-256 of exactly one approved layout.json
    std::string root;  // https://host/fixed/path/ (trailing slash required)
};

enum class TransferPhase { starting, receiving, retrying, verified };
struct TransferProgress {
    std::string key;
    unsigned attempt;  // 1-based. received counts the retained prefix, or zero on a full restart.
    std::uint64_t received, total;
    TransferPhase phase;
};
struct LiteOptions {
    unsigned retries = 1; // 0..2, transient failures only
    std::function<void(const TransferProgress&)> progress;
};

// Prepare on the trusted side. Network I/O is synchronous, lazy and belongs on the
// install worker. Use the same cancellation predicate in install()/verifyMedium().
// The last copy of Source owns the temporary files. scratchParent must already be
// private, local, writable, and outside the installation and the expanded medium.
Source liteSource(const Store& store, const fs::path& medium, const std::string& pin,
                  const std::vector<LiteOrigin>& origins, const fs::path& scratchParent,
                  const Hooks& hooks = {}, const LiteOptions& options = {});
} // namespace nm::setup
