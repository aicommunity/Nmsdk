#pragma once
#ifdef NM_START_TEST
#include "CheckStart.h"
#endif
#include <fstream>
#include <iostream>
#include <chrono>
#include <thread>
namespace nm::setup::wizard {
template<class UI>
int check(UI& ui) {
    std::cout << std::unitbuf;
    const auto home=fs::current_path();
    const auto root=home/fs::u8path(u8"private/Модель");
    std::ifstream input("input.txt");
    std::string first,second;
    input>>first>>second;
    auto require=[&](bool ok,const char* text){
        if (!ok) throw std::runtime_error(text);
        std::cout<<"ok "<<text<<'\n';
    };
    auto wait=[&](Stage expected){
        auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);
        while (ui.task().busy() && std::chrono::steady_clock::now()<deadline) {
            ui.pulse();
            std::this_thread::sleep_for(std::chrono::milliseconds(8));
        }
        if (ui.task().stage()!=expected) {
            std::cerr<<"unexpected page "<<int(ui.task().stage())<<" expected "<<int(expected)<<" "<<ui.pageText()<<'\n';
            throw std::runtime_error("wizard navigation");
        }
    };
    auto verify=[&]{ui.go();wait(Stage::review);};
    auto apply=[&]{
        if (ui.task().page().ask) {
            require(!ui.enabled(),"action disabled before consent");
            ui.approve();
        }
        ui.go(); wait(Stage::done);
    };
    auto reset=[&]{ui.previous();wait(Stage::edit);};
    require(selectedFolder(home,0,Destination)==home/"NeuroModeler" &&
            selectedFolder(home,1,Destination)==home,"picker distinguishes new folder and existing installation");
    ui.put(Destination,root.u8string());
    ui.put(Pins,std::string(64,'c'));
    ui.capture("01");
    ui.go(); wait(Stage::failed);
    require(!fs::exists(root) && !ui.pageText().empty(),"refuse unapproved media before changes");
    ui.go();
    ui.put(Pins,first);
    ui.go();ui.abort();
    wait(Stage::failed);
    require(!fs::exists(root),"cancel preview without installation");
    ui.go();
    ui.choose(ActionId,5);
    ui.choose(Format,1);
    ui.put(Medium,(home/"01/Lite").u8string());
    ui.put(Origin,"https://releases.example.invalid/build/");
    ui.put(Scratch,(home/"scratch").u8string());
    ui.extension();
    ui.capture("02");
    verify();
    require(!ui.enabled() && ui.pageText().find("Developer")!=std::string::npos &&
        ui.pageText().find("https://releases.example.invalid/")!=std::string::npos &&
        fs::is_empty(home/"scratch"),"Lite review states transfer and extension without network");
    ui.capture("03");
    reset();
    ui.choose(Format,0);
    ui.choose(ActionId,0);
    ui.put(Medium,(home/"01/Full").u8string());
    verify();
    require(ui.pageText().find("262145")!=std::string::npos && ui.pageText().find(first)!=std::string::npos &&
            ui.pageText().find("тестовый пакет")!=std::string::npos,"review shows test version, bytes and digest");
    ui.approve();
    reset();
    verify();
    apply();
    require(fs::is_regular_file(root/"current"),"install through actual GUI events");
    ui.capture("04");
    reset();
    ui.choose(ActionId,1);
    verify(); apply();
    require(ui.pageText().find("Developer")!=std::string::npos,"add Developer");
    reset();
    ui.choose(ActionId,2);
    ui.put(Pins,second+"\r\n"+first);
    ui.put(Medium,(home/"02/Full").u8string());
    verify();
    {
        Session open({root.parent_path(),root.filename(),ui.task().form.platform==0?
#ifdef _WIN32
            "win-x64-qt5"
#else
            "linux-x64-qt5"
#endif
            :"linux-x64-qt6",{first,second}});
        ui.approve();ui.go();wait(Stage::failed);
        require(!ui.pageText().empty() && open.version().version=="0.0.0.1","active project blocks update");
        ui.capture("05");
    }
    ui.go();verify();apply();
    require(ui.pageText().find("0.0.0.2")!=std::string::npos,"update with both independent approvals");
    reset();ui.choose(ActionId,3);verify();apply();
    require(ui.pageText().find("0.0.0.1")!=std::string::npos,"rollback in the same window");
    reset();ui.choose(ActionId,4);verify();apply();
    require(ui.pageText().find("0.0.0.1")!=std::string::npos,"verify active version");
    std::ofstream(root/fs::u8path(u8"заметки.txt"))<<"keep";
    reset();ui.choose(ActionId,6);verify();
    ui.capture("06");apply();
    require(!fs::exists(root/"current") && fs::exists(root/fs::u8path(u8"заметки.txt")),"leave unrelated files");
    std::cout<<"PASS\n";
    return 0;
}
} // namespace nm::setup::wizard
