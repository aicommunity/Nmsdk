#include "LaunchCli.h"
#include <iostream>

using namespace nm::launcher;
#ifdef _WIN32
int wmain(int argc, wchar_t** argv) try {
    auto word = [&](int i){ return fs::path(argv[i]).u8string(); };
#else
int main(int argc, char** argv) try {
    auto word = [&](int i){ return std::string(argv[i]); };
#endif
    std::vector<std::string> args;
    for (int i=1;i<argc;++i) args.push_back(word(i));
    return launch(args);
} catch (...) {
    std::cerr << "NeuroModelerLauncher: unable to read arguments\n";
    return 74;
}
