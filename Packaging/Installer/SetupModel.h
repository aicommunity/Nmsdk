#pragma once
#include "LiteDownload.h"

namespace nm::setup::model {

enum class Operation { install, developer, update, rollback, remove, check, verify, change };
bool needsMedium(Operation);
const char* command(Operation);
const char* title(Operation);
const char* phaseText(const std::string&);
std::string explain(const Error&);

struct Request {
    Operation action = Operation::install;
    // The target and approved sums are provided independently of the medium.
    Store store;
    fs::path medium;
    Media media = Media::full;
    std::vector<LiteOrigin> origins;
    fs::path scratch; // lite only, defaults to store.parent
    selection::Choices requested{};
    bool verifyDeveloper = false; // only needed for a separate verification of Lite
};
struct Preview {
    bool confirmation = false;
    bool resumingRemoval = false;
    std::string previous, version, pin, activation;
    selection::Choices requested{}, previousRequested{};
    bool previousDeveloper = false;
    bool previousStandalone = false;
    bool hasProfiles = false;
    bool standalone = false;
    bool developer = false;
    std::uint64_t fileBytes = 0;     // uncompressed files in selected version(s)
    std::uint64_t candidateBytes = 0; // new version, before filesystem overhead
    std::uint64_t runtimeBytes = 0;   // separate copy created on first launch, estimate
    std::uint64_t downloadBytes = 0; // excludes repeats, zero for offline operations
    std::uint64_t files = 0;
    std::uint64_t versions = 0;      // number of slots in current activation record
    std::string origin;
};
struct Callbacks {
    Hooks hooks;
    std::function<void(const TransferProgress&)> transfer;
};
struct Outcome {
    Version version;
    Removal removal;
};

// Construct in a worker. Show preview() on the UI thread, then execute that
// exact object in a worker. Never call input/UI functions while holding a lock.
class Plan {
public:
    explicit Plan(Request request, const Callbacks& callbacks = {});
    const Request& request() const noexcept { return input_; }
    const Preview& preview() const noexcept { return shown_; }
    Outcome execute(bool confirmed, const Callbacks& callbacks = {}) const;
private:
    Request input_;
    Preview shown_;
    std::string generation_;
};

} // namespace nm::setup::model
