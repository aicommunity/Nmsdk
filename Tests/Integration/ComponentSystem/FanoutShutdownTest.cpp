// Linux regression. Link static RDK and glog with GNU ld --wrap.
#include "rdk_logging.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string_view>

namespace {
[[noreturn]] void reject(int code, const char* reason) {
    std::fprintf(stderr, "FAIL %d %s\n", code, reason);
    std::fflush(stderr);
    std::_Exit(code);
}

struct Counters {
    google::LogSink* attached = nullptr;
    int adds = 0, removes = 0, messages = 0, destroyed = 0;
    int early = 0, late = 0;
    bool stopped = false;
} counts;

constexpr char beginMessage[] = "RDK-Fanout-Early";
constexpr char endMessage[] = "RDK-Fanout-Late";

struct Independent final : google::LogSink {
    void send(google::LogSeverity, const char*, const char*, int, const ::tm*, const char* body,
              size_t length) override {
        const std::string_view text(body, length);
        if (text == beginMessage) ++counts.early;
        if (text == endMessage) ++counts.late;
    }
} observer;

struct Recipient final : RDK::Logging::ILogSink {
    void Consume(const RDK::Logging::LogItem& item) override {
        if (item.Message == beginMessage) ++counts.messages;
        if (item.Message == endMessage) reject(43, "late callback through the RDK fanout");
    }
    ~Recipient() override {
        // Fail before dispatching a late message if the original code is still attached.
        if (counts.attached || counts.removes != 1)
            reject(42, "recipient destruction before RemoveLogSink");
        ++counts.destroyed;
        std::puts("recipient released");
    }
};

void lateMessage() {
    // Registered before the first RegisterLogSink call, hence runs after ~FanoutSink.
    if (counts.attached || counts.adds != 1 || counts.removes != 1 || counts.destroyed != 1)
        reject(44, "incomplete detach");
    if (counts.stopped) {
        if (counts.late || counts.early != 1 || counts.messages != 1)
            reject(46, "incorrect explicit shutdown");
        std::puts("PASS add=1 remove=1 released=1 early=1 shutdown=1");
        std::fflush(stdout);
        return;
    }
    google::LogMessage(__FILE__, __LINE__, google::GLOG_INFO).stream() << endMessage;
    if (counts.early != 1 || counts.late != 1 || counts.messages != 1)
        reject(45, "unexpected message counters");
    google::RemoveLogSink(&observer);
    google::ShutdownGoogleLogging();
    std::puts("PASS add=1 remove=1 released=1 early=1 late=1");
    std::fflush(stdout);
}
} // namespace

// Observe calls to the actual functions. The registry and message dispatch remain glog's.
extern "C" void __real__ZN6google10AddLogSinkEPNS_7LogSinkE(google::LogSink*);
extern "C" void __real__ZN6google13RemoveLogSinkEPNS_7LogSinkE(google::LogSink*);

extern "C" void __wrap__ZN6google10AddLogSinkEPNS_7LogSinkE(google::LogSink* sink) {
    __real__ZN6google10AddLogSinkEPNS_7LogSinkE(sink);
    if (sink == &observer) return;
    if (counts.attached) reject(31, "duplicate registration");
    ++counts.adds;
    counts.attached = sink;
    std::puts("registered");
}
extern "C" void __wrap__ZN6google13RemoveLogSinkEPNS_7LogSinkE(google::LogSink* sink) {
    __real__ZN6google13RemoveLogSinkEPNS_7LogSinkE(sink);
    if (sink == &observer) return;
    if (!counts.attached || counts.attached != sink) reject(32, "unexpected removal");
    ++counts.removes;
    counts.attached = nullptr;
    std::puts("unregistered");
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    const bool shutdown = !std::strcmp(argv[1], "shutdown");
    const bool detach = shutdown || !std::strcmp(argv[1], "detach");
    const bool exitNow = !std::strcmp(argv[1], "exit");
    if (!detach && !exitNow && std::strcmp(argv[1], "return") != 0) return 2;
    FLAGS_logtostderr = true;
    FLAGS_minloglevel = google::GLOG_INFO;
    google::InitGoogleLogging(argv[0]);
    google::AddLogSink(&observer);
    if (std::atexit(lateMessage) != 0) reject(30, "atexit");
    auto recipient = std::make_shared<Recipient>();
    RDK::Logging::RegisterLogSink(recipient);
    RDK::Logging::RegisterLogSink(recipient);
    google::LogMessage(__FILE__, __LINE__, google::GLOG_INFO).stream() << beginMessage;
    if (counts.adds != 1 || counts.early != 1 || counts.messages != 1)
        reject(33, "missing early delivery or missing ld --wrap");
    if (detach) {
        RDK::Logging::UnregisterLogSink(recipient);
        RDK::Logging::UnregisterLogSink(recipient);
    }
    recipient.reset();
    if (counts.destroyed != int(detach)) reject(34, "unexpected recipient lifetime");
    if (shutdown) {
        google::RemoveLogSink(&observer);
        google::ShutdownGoogleLogging();
        counts.stopped = true;
    }
    std::fflush(stdout);
    if (exitNow) std::exit(0);
    return 0;
}
