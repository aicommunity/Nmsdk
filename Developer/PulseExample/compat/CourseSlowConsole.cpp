// Deliberate stalls. Test-only targets, never installed or selected by the client.
#include <chrono>
#include <cstdio>
#include <string>
#include <thread>
int main(int argc, char** argv) {
#ifdef COURSE_STALL_DURING_RUN
    if (argc == 3 && std::string(argv[1]) == "--check-config") {
        std::puts("Configuration is VALID");
        return 0;
    }
    if (argc != 7 || std::string(argv[1]) != "--config") return 2;
#else
    if (argc != 3 || std::string(argv[1]) != "--check-config") return 2;
#endif
    std::this_thread::sleep_for(std::chrono::seconds(30));
    return 1;
}
