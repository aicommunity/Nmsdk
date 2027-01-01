#pragma once
#include "InstallCore.h"
namespace nm::launcher {
using namespace nm::setup;
struct Request {
    Store installation;
    fs::path data;
    std::string entry;
    std::vector<std::string> arguments; // UTF-8. No shell, interpolation or command strings.
};
struct Plan {
    fs::path executable, workingDirectory, runtime;
    std::vector<std::string> arguments;
#ifndef _WIN32
    std::string libraries;
    std::string fontConfig;
#endif
    std::uint64_t mirrorBytes = 0;
};
class Prepared {
    Session session;
    Plan plan_;
public:
    explicit Prepared(const Request&);
    const Plan& plan() const { return plan_; }
    // Blocking. Call only in the dedicated single-purpose launcher process.
    int run() const;
};
}
