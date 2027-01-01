#pragma once
#include "SetupModel.h"
#include <atomic>
#include <future>
#include <mutex>

namespace nm::setup::wizard {
using namespace model;

// One persistent form. Rebuild only the visible rows after changing the operation.
enum Field { ActionId, Format, Platform, Destination, Medium, Pins, Origin, Scratch, Count };
struct Form {
    std::string text[Count];
    int action = 0, format = 0, platform = 0;
    bool addon = false;
};
struct Row {
    Field id;
    std::string label;
    std::vector<std::string> options;
    bool directory = false;
};
enum class Stage { edit, reading, review, working, done, failed };
struct Page {
    std::string header, note, details, next, back;
    bool ask = false;
    bool showAddon = false;
    std::vector<Row> fields;
};
struct Progress {
    std::string status;
    int percent = -1;
};

class Wizard {
public:
    Form form;
    explicit Wizard(const fs::path& medium);
    ~Wizard();
    Stage stage() const { return stage_; }
    bool busy() const { return stage_==Stage::reading || stage_==Stage::working; }
    Page page() const;
    Progress progress() const;
    bool poll();
    void back();
    bool advance(bool confirmed); // true requests closing a successful wizard
    void cancel();
private:
    struct Result { std::shared_ptr<Plan> plan; std::string message; bool success = false; };
    Stage stage_ = Stage::edit;
    std::shared_ptr<Plan> plan_;
    std::string message_;
    std::future<Result> task_;
    mutable std::mutex guard_;
    Progress progress_;
    std::atomic<bool> stop_{false};
    void start();
};
const char* confirmation();
std::string quantity(std::uint64_t bytes);
fs::path selectedFolder(const fs::path& picked, int action, Field which);
int run(const fs::path& medium);
} // namespace nm::setup::wizard
