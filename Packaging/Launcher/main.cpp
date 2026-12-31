#include "Launch.h"
#include <iostream>

using namespace nm::launcher;
#ifdef _WIN32
int wmain(int argc, wchar_t** argv) try {
    auto word = [&](int i){ return fs::path(argv[i]).u8string(); };
#else
int main(int argc, char** argv) try {
    auto word = [&](int i){ return std::string(argv[i]); };
#endif
    if (argc==2 && word(1)=="--help") {
        std::cout << "NeuroModelerLauncher --root DIR --data DIR --target ABI --approved INDEX_SHA256 "
                     "[--approved INDEX_SHA256]... ENTRY -- [ARGUMENTS...]\n"
                     "gui, console, portal, dispatcher, compute, developer-gui, developer-console, developer-compute\n"
                     "Use @default for --console, --gui, --fig5, --iris2022, --workspace.\n";
        return 0;
    }
    Request request;
    int i=1;
    auto option = [&](const char* name) {
        if (i+1>=argc || word(i)!=name) throw Error(Code::invalid,"invalid launcher arguments, use --help");
        i+=2;
        return word(i-1);
    };
    auto root = fs::u8path(option("--root"));
    request.installation.parent = root.parent_path();
    request.installation.folder = root.filename();
    request.data = fs::u8path(option("--data"));
    request.installation.target = option("--target");
    while (i<argc && word(i)=="--approved") request.installation.approved.push_back(option("--approved"));
    if (i+1>=argc || word(i+1)!="--" || request.installation.approved.empty())
        throw Error(Code::invalid,"missing release, role or --");
    request.entry = word(i);
    for (i+=2; i<argc; ++i) request.arguments.push_back(word(i));
    Prepared run(request);
    return run.run();
} catch (const Error& e) {
    std::cerr << "NeuroModelerLauncher: " << e.what() << '\n';
    return e.code == Code::busy ? 75 : 65;
} catch (...) {
    std::cerr << "NeuroModelerLauncher: check paths, available space and permissions\n";
    return 74;
}
