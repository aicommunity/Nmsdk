#include "LaunchCli.h"
#include <iostream>
#include <memory>

namespace nm::launcher {
int launch(const std::vector<std::string>& words) try {
    if (words.size()==1 && words.front()=="--help") {
        std::cout << "NeuroModelerLauncher --root DIR --data DIR --target ABI --approved INDEX_SHA256 "
                     "[--approved INDEX_SHA256]... [--edition base|developer] [--activation ID] ENTRY -- [ARGUMENTS...]\n"
                     "gui, console, portal, dispatcher, compute, developer-gui, developer-console, developer-compute\n"
                     "Use @default for --console, --gui, --fig5, --iris2022, --workspace.\n";
        return 0;
    }
    Request request;
    std::size_t i=0;
    auto word=[&](std::size_t n)->const std::string&{return words[n];};
    auto option = [&](const char* name) {
        if (i+1>=words.size() || word(i)!=name) throw Error(Code::invalid,"invalid launcher arguments, use --help");
        i+=2;
        return word(i-1);
    };
    auto root = fs::u8path(option("--root"));
    request.installation.parent = root.parent_path();
    request.installation.folder = root.filename();
    request.data = fs::u8path(option("--data"));
    request.installation.target = option("--target");
    while (i<words.size() && word(i)=="--approved") request.installation.approved.push_back(option("--approved"));
    std::string edition;
    if (i<words.size() && word(i)=="--edition") {
        edition=option("--edition");
        if (edition!="base" && edition!="developer") throw Error(Code::invalid,"invalid expected edition");
    }
    std::string activation;
    if (i<words.size() && word(i)=="--activation") {
        activation=option("--activation");
        if (activation.size()!=65) throw Error(Code::invalid,"invalid expected activation");
    }
    if (i+1>=words.size() || word(i+1)!="--" || request.installation.approved.empty())
        throw Error(Code::invalid,"missing release, role or --");
    request.entry = word(i);
    for (i+=2; i<words.size(); ++i) request.arguments.push_back(word(i));
    // A same-pin Developer switch must not prepare a different execution
    // copy. Keep the read lease across the check and Prepared's own lock.
    std::unique_ptr<Session> reviewed;
    if (!edition.empty() || !activation.empty()) {
        reviewed=std::make_unique<Session>(request.installation);
        if (!activation.empty() && activation!=reviewed->version().program.parent_path().filename().string())
            throw Error(Code::changed,"active selection changed");
        if (!edition.empty() && edition!=(reviewed->version().developer?"developer":"base"))
            throw Error(Code::changed,"active edition changed");
    }
    Prepared run(request);
    reviewed.reset();
    return run.run();
} catch (const Error& e) {
    std::cerr << "NeuroModelerLauncher: " << e.what() << '\n';
    return e.code == Code::busy ? 75 : 65;
} catch (...) {
    std::cerr << "NeuroModelerLauncher: check paths, available space and permissions\n";
    return 74;
}
}
