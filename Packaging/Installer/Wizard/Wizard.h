#pragma once
#include "SetupModel.h"
#ifdef NMSDK_SETUP_LAUNCH
#include "Start.h"
#endif
#include <atomic>
#include <future>
#include <mutex>

namespace nm::setup::wizard {
using namespace model;

// One persistent form. Rebuild only the visible rows after changing the operation.
enum Field { ActionId, Format, Platform, StartMode, PresetId, Destination, Medium, Pins, Origin, Scratch, Personal, Count };
inline constexpr std::array<const char*,selection::names.size()> componentLabels{{
    "Проектировщик", "Консоль расчётов", "Примеры проектов", "Учебный курс",
    "Научные публикации", "Управление расчётами", "Вычислительный узел", "Средства разработчика"
}};
struct Form {
    std::string text[Count];
    int action = 0, format = 0, platform = 0, mode = 0;
    bool addon = false;
    bool desktopMedium = false;
    bool componentMedium = false;
    selection::Choices requested = selection::preset(selection::Preset::desktop);
    selection::Choices previous{};
    int preset = 0;
    void choosePreset(int index);
    void chooseComponent(std::size_t index, bool enabled);
};
struct Row {
    Field id;
    std::string label;
    std::vector<std::string> options;
    bool directory = false;
};
enum class Stage { edit, components, reading, review, working, done, failed, live };
struct Page {
    std::string header, note, details, next, back;
    bool ask = false;
    bool showAddon = false;
    bool canAdvance = true;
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
    bool closeRequested();
    bool browse() const;
    void browseFailed();
private:
    struct Result { std::shared_ptr<Plan> plan; std::string message; bool success = false, current = false; };
    Stage stage_ = Stage::edit;
    std::shared_ptr<Plan> plan_;
    std::string message_;
    std::string displayedMedium_;
    bool mediumChanged_ = false;
    bool refreshMedium();
    std::future<Result> task_;
    mutable std::mutex guard_;
    Progress progress_;
    std::atomic<bool> stop_{false};
    void start(bool readCurrent=false);
#ifdef NMSDK_SETUP_LAUNCH
    std::shared_ptr<Plan> activated_;
    std::unique_ptr<Start> start_;
    bool browserFailed_=false;
#endif
};
const char* confirmation();
std::string quantity(std::uint64_t bytes);
fs::path selectedFolder(const fs::path& picked, int action, Field which);
int run(const fs::path& medium);
} // namespace nm::setup::wizard
