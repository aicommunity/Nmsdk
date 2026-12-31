#include "InstallCore.h"
#include <iostream>
using namespace nm::setup;
int main(int argc, char** argv) try {
    if (argc != 5 || fs::current_path().filename().string().find("probe-") != 0 ||
        !fs::exists("synthetic.txt")) throw std::runtime_error("private fixture directory required");
    auto parent = fs::current_path()/"apps";
    Store store{parent,fs::u8path(u8"Поставка 01"),argv[1],{argv[2],argv[3]}};
    const std::string action = argv[4];
    if (action=="remove") {
        auto deletion = uninstall(store);
        if (deletion.folderRemains || deletion.retained) throw std::runtime_error("unexpected residue");
        return 0;
    }
    const bool newer = action=="update";
    Source source{fs::current_path()/(newer?"v2":"v1"),store.approved.at(newer?1:0),Media::full,{}};
    Version installed;
    if (action=="remove-addon") installed=rollback(store);
    else installed=install(store,source,newer ? Action::update : action=="add" ? Action::addDeveloper : Action::create);
    std::cout << installed.program.u8string() << '\n';
    return 0;
} catch (const Error& e) {
    std::cerr << e.what() << '\n';
    return e.code == Code::busy ? 75 : 65;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 74;
}
