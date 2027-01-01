// Test-only, non-computational stand-in for the GUI and console executables.
#include <filesystem>
#include <fstream>
#include <thread>
#include <chrono>
#include <string>
#include <iostream>

int main(int argc,char** argv) {
    namespace fs=std::filesystem;
    const auto here=fs::current_path();
    if (argc!=3) return 64;
    const auto gui=std::string(argv[1])=="--scenario" && std::string(argv[2])=="designer";
    const auto validation=std::string(argv[1])=="--check-config" && fs::exists("project.ini") &&
                          here.filename().string().find("validation-")==0;
    if (gui && here.parent_path().filename()!="Platform") return 65;
    if (!gui && !validation) return 66;
    std::ofstream("probe-ready")<<"ok\n";
    for (int n=0;n<800 && !fs::exists("probe-exit");++n) std::this_thread::sleep_for(std::chrono::milliseconds(40));
    if (!fs::exists("probe-exit")) return 70;
    if (validation) std::cout << "Configuration is VALID\nChannels loaded: 1/1\n";
    return 0;
}
