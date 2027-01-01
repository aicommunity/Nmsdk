#pragma once
#include <fstream>
#include <iostream>
#include <chrono>
#include <thread>
namespace nm::setup::wizard {
template<class UI>
int checkStart(UI& ui) {
    std::cout<<std::unitbuf;
    using namespace std::chrono;
    auto require=[&](bool ok,const char* text) {
        if (!ok) throw std::runtime_error(text);
        std::cout<<"ok "<<text<<"\n";
    };
    auto until=[&](auto predicate,const char* what) {
        auto deadline=steady_clock::now()+seconds(35);
        do {
            ui.pulse();
            if (predicate()) return;
            std::this_thread::sleep_for(milliseconds(50));
        } while (steady_clock::now()<deadline);
        std::cerr<<ui.pageText()<<'\n';
        throw std::runtime_error(what);
    };
    auto wait=[&](Stage s){ until([&]{return ui.task().stage()==s;},"navigation"); };
    auto ready=[&]{until([&]{return ui.task().browse();},"missing local listener");};
    auto finish=[&]{
        until([&]{return ui.task().page().back=="К выбору";},"application completion");
        ui.previous();
        wait(Stage::done);
    };
    auto sync=[&](const std::string& phase) {
        std::ofstream(phase+".ready")<<"ok\n";
        until([&]{return fs::exists(phase+".continue");},phase.c_str());
    };
    const auto home=fs::current_path();
    const auto install=home/fs::u8path(u8"private/НМ & 01");
    const auto personal=home/fs::u8path(u8"Данные & %(01)");
    std::string pin;
    std::ifstream("input.txt")>>pin;
    ui.put(Destination,install.u8string());
    ui.put(Pins,pin);
    if (ui.task().form.desktopMedium) {
        const auto initial=ui.task().page();
        bool found=false;
        for (const auto& row:initial.fields) {
            if (row.id==Format || row.id==Origin || row.id==Scratch) throw std::runtime_error("foreign medium");
            if (row.id==ActionId) found=row.options.size()==6 && row.options[1]==title(Operation::update);
        }
        require(found && initial.header=="Только NeuroModeler","desktop-only actions");
        ui.capture("21");
        ui.go();wait(Stage::review);
        require(ui.pageText().find("Только NeuroModeler")!=std::string::npos && !ui.enabled(),
                "offline desktop preview before confirmation");
        ui.approve();ui.go();wait(Stage::done);
        auto installed=ui.task().page();
        bool launch=false;
        for (const auto& row:installed.fields) if (row.id==StartMode)
            launch=row.options==std::vector<std::string>{"Завершить работу мастера","Запустить Проектировщик"};
        require(launch && ui.browserRequests==0 && !fs::exists(personal) &&
                ui.pageText().find("Developer")==std::string::npos,"only installed actions offered");
        ui.choose(StartMode,1);
        ui.capture("22");
        ui.previous();wait(Stage::edit);
        ui.choose(ActionId,3);ui.go();wait(Stage::review);
        ui.go();wait(Stage::done);
        require(ui.pageText().find("Проверены файлы")!=std::string::npos,"desktop verification");
        ui.previous();wait(Stage::edit);
        ui.choose(ActionId,5);ui.go();wait(Stage::review);
        ui.approve();ui.go();wait(Stage::done);
        require(!fs::exists(install) && ui.browserRequests==0,"desktop removal");
        std::cout<<"PASS standalone\n";
        return 0;
    }
    ui.go();wait(Stage::review);
    ui.approve();ui.go();wait(Stage::done);
    require(!fs::exists(personal) && ui.task().form.mode==0 && ui.browserRequests==0,"no automatic launch");
    ui.choose(StartMode,1);
    ui.put(Personal,personal.u8string());
    ui.capture("11");
    ui.go();wait(Stage::live);
    sync("gui");
    finish();
    require(fs::is_regular_file(personal/".nm-user-root"),"explicit GUI with separate data and session");
    ui.choose(StartMode,2);ui.go();ready();
    require(ui.pageText().find(localUrl)!=std::string::npos && ui.browserRequests==0,"reader ready with fixed local URL");
    ui.capture("12");
    ui.go();
    require(ui.browserRequests==1,"explicit navigation callback");
    sync("reader");
    ui.previous();finish();
    ui.choose(StartMode,3);ui.go();ready();
    require(ui.pageText().find(localUrl)!=std::string::npos && ui.browserRequests==1,"practice uses same origin without browser autostart");
    ui.capture("13");
    sync("busy");
    ui.closeWhileBusy();
    until([&]{return ui.pageText().find("Есть активная операция")!=std::string::npos;},"missing BUSY response");
    require(ui.task().browse(),"close blocked and practice remains available");
    ui.capture("14");
    sync("cancel");
    ui.previous();finish();
    require(!ui.task().browse(),"controlled stop closes services");
    sync("pending");
    ui.go();
    until([&]{return ui.task().page().back=="К выбору";},"queue rejection");
    require(!ui.task().browse() && ui.pageText().find("остались задания")!=std::string::npos,
            "previous pending queue requires manual continuation");
    ui.capture("15");
    finish();
    sync("foreign");
    ui.choose(StartMode,2);
    ui.go();wait(Stage::live);
    until([&]{return ui.task().page().back=="К выбору";},"port in use");
    require(!ui.task().browse() && ui.browserRequests==1,"unconfirmed port never opens a browser");
    ui.capture("16");
    finish();
    ui.choose(StartMode,3);
    ui.go();wait(Stage::live);
    until([&]{return ui.task().page().back=="К выбору";},"occupied practice stop");
    require(!ui.task().browse() && ui.browserRequests==1 && ui.pageText().find("локальный адрес")!=std::string::npos,
            "practice preserves listen error after dispatcher shutdown");
    ui.capture("17");
    std::cout<<"PASS\n";
    return 0;
}
} // namespace nm::setup::wizard
