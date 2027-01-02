#pragma once
#include "SetupModel.h"
#include <memory>

namespace nm::setup::wizard {
inline constexpr char localUrl[]="http://127.0.0.1:18724/";
enum class DestinationKind { designer=1, reader=2, practice=3 };

// Each application is supervised by a separate instance of the same installed
// setup client. Its Launcher session outlives the primary and detached workers.
class Start final {
    struct Data;
    std::unique_ptr<Data> data_;
public:
    Start(const model::Plan&, const fs::path& data, DestinationKind);
    ~Start();
    Start(const Start&)=delete;
    Start& operator=(const Start&)=delete;
    bool poll();
    void stop();
    bool canBrowse() const;
    bool desktop() const;
    bool finished() const;
    std::string status() const;
};
}
