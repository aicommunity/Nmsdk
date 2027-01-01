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
    if (ui.task().form.componentMedium) {
        using C=selection::Component;
        using P=selection::Preset;
        auto choices=[&](Field field) {
            for (const auto& row:ui.task().page().fields) if (row.id==field) return row.options;
            return std::vector<std::string>{};
        };
        auto contains=[&](const std::string& value){return ui.pageText().find(value)!=std::string::npos;};
        const auto actions=choices(ActionId);
        require(!ui.task().form.desktopMedium && actions.size()==7 && actions[1]==title(Operation::change)
                && choices(Format).size()==2,"component Full distinguished from standalone");
        // Inert prefixes exercise presentation changes only. Neither document
        // is approved or used to install files. The real medium still needs its pin.
        const auto legacy=home/"legacy", desktop=home/"desktop";
        fs::create_directories(legacy/"payload");
        fs::create_directories(desktop/"payload");
        std::ofstream(legacy/"layout.json")<<"{\"files\":{},\"schema\":1}";
        std::ofstream(desktop/"layout.json")<<"{\"distribution\":\"standalone\",\"schema\":2}";
        auto switchTo=[&](const fs::path& dir){
            ui.put(Medium,dir.u8string());ui.go();wait(Stage::edit);
        };
        auto& form=ui.task().form;
        const auto full=home/"01/Full";
        ui.choose(ActionId,2);
        switchTo(desktop);
        require(form.desktopMedium && form.action==1 && choices(ActionId).at(1)==title(Operation::update),
                "manual standalone path preserves update");
        ui.choose(ActionId,4);
        switchTo(legacy);
        require(!form.desktopMedium && !form.componentMedium && form.action==5 && choices(Format).size()==3,
                "legacy path preserves verification");
        ui.choose(ActionId,1);
        switchTo(full);
        require(form.componentMedium && form.action<0 && !ui.enabled() && !fs::exists(install),
                "no implicit conversion of Developer to change");
        ui.choose(ActionId,1);
        switchTo(legacy);
        require(form.action<0 && !ui.enabled(),"no implicit conversion of change to Developer");
        ui.choose(ActionId,0);
        const std::string foreign(64,pin==std::string(64,'a')?'b':'a');
        ui.put(Pins,foreign);
        switchTo(full);
        require(form.action==0 && form.componentMedium && form.text[Pins]==foreign &&
                form.text[Destination]==install.u8string(),"component path preserves install and external pin");
        ui.go();wait(Stage::components);
        ui.go();wait(Stage::failed);
        require(!fs::exists(install) && contains("сумм"),"changed path cannot approve its own index");
        ui.go();wait(Stage::edit);
        ui.put(Pins,pin);
        ui.choose(ActionId,5);ui.choose(Format,1);
        ui.put(Medium,(home/"01/Lite").u8string());
        ui.put(Origin,"https://releases.example.invalid/build/");
        ui.put(Scratch,(home/"scratch").u8string());
        require(!ui.task().page().showAddon,"no legacy Developer shortcut on component Lite");
        ui.go();wait(Stage::components);
        for (std::size_t i=0;i<selection::presets.size();++i) {
            ui.choose(PresetId,int(i));
            require(ui.checked()==selection::preset(static_cast<P>(i)) && ui.enabled(),"preset checkboxes");
        }
        for (std::size_t i=0;i<selection::names.size();++i) ui.toggle(i);
        require(ui.checked().none() && !ui.enabled(),"empty selection blocked");
        ui.toggle(std::size_t(C::developer));
        require(ui.checked()==selection::components({C::developer}) && contains("Проектировщик, Консоль"),
                "Developer dependencies are automatic");
        ui.choose(PresetId,int(P::server));
        ui.go();wait(Stage::review);
        require(!ui.enabled() && contains("Вычислительный узел") && contains("Консоль расчётов") &&
                contains("https://releases.example.invalid/") && fs::is_empty(home/"scratch") &&
                !fs::exists(install),"Lite preview without downloads");
        ui.previous();wait(Stage::components);
        require(ui.checked()==selection::preset(P::server),"back preserves requested choices");
        ui.previous();wait(Stage::edit);
        ui.choose(Format,0);ui.choose(ActionId,0);
        ui.put(Medium,(home/"01/Full").u8string());
        ui.go();wait(Stage::components);
        ui.choose(PresetId,int(P::reading));
        ui.toggle(std::size_t(C::course));
        const auto reading=selection::components({C::publications});
        require(ui.checked()==reading && contains("общая программа портала"),"editable reading preset");
        ui.capture("31");
        ui.go();wait(Stage::review);
        require(!ui.enabled() && contains("Научные публикации") && !contains("Учебный курс") &&
                !fs::exists(install),"review edited selection before consent");
        ui.approve();ui.go();wait(Stage::done);
        const std::string quit="Завершить работу мастера",designer="Запустить Проектировщик";
        require(choices(StartMode)==std::vector<std::string>{quit,"Открыть портал для чтения"},
                "reading only after publication installation");
        ui.choose(StartMode,1);
        require(contains(localUrl) && !contains("Workspace"),"reading index routes to portal without dispatcher");
        ui.capture("32");
        ui.previous();wait(Stage::edit);
        ui.choose(ActionId,1);
        ui.go();wait(Stage::components);
        require(ui.checked()==reading && !ui.enabled(),"change starts with installed selection");
        ui.choose(PresetId,int(P::desktop));
        ui.toggle(std::size_t(C::control));
        require(contains("диспетчер") && contains("Консоль расчётов") && ui.enabled(),"control dependencies");
        ui.capture("33");
        ui.go();wait(Stage::review);
        require(!ui.enabled() && contains("Прежний выбор") && contains("Научные публикации") &&
                contains("Управление расчётами"),"change review compares both selections");
        ui.approve();ui.go();wait(Stage::done);
        require(choices(StartMode)==std::vector<std::string>{quit,designer,"Открыть портал с локальным практикумом"},
                "designer and practice without reading");
        ui.choose(StartMode,2);
        require(contains("Workspace") && contains(localUrl),"practice index routes to dispatcher");
        ui.capture("34");
        ui.previous();wait(Stage::edit);
        ui.choose(ActionId,4);ui.go();wait(Stage::review);
        ui.go();wait(Stage::done);
        require(contains("Проверены файлы") && contains("Управление расчётами"),"verify changed installation");
        if (fs::exists(full/"payload/profiles.zip")) {
            ui.previous();wait(Stage::edit);
            ui.choose(ActionId,1);
            ui.go();wait(Stage::components);
            ui.choose(PresetId,int(P::desktop));
            ui.toggle(std::size_t(C::designer));
            ui.toggle(std::size_t(C::examples));
            ui.toggle(std::size_t(C::control));
            require(ui.checked()==selection::components({C::control}) && ui.enabled() &&
                    contains("Для локального практикума") && contains("Консоль расчётов"),"control selected alone");
            ui.capture("35");
            ui.go();wait(Stage::review);
            ui.approve();ui.go();wait(Stage::done);
            require(choices(StartMode)==std::vector<std::string>{quit,"Открыть портал с локальным практикумом"},
                    "practice available without optional examples and designer");
            ui.choose(StartMode,1);
            require(contains("Fig5 и Iris2022") && contains("Workspace") && contains(localUrl),
                    "control-only experiment inputs");
            ui.put(Personal,personal.u8string());
            ui.capture("36");
            ui.go();ready();
            require(ui.pageText().find(localUrl)!=std::string::npos && ui.browserRequests==0,
                    "live practice without designer");
            ui.previous();finish();
            require(!ui.task().browse() && fs::is_regular_file(personal/"Workspace/queue.json"),
                    "private control workspace retained after shutdown");
        }
        ui.previous();wait(Stage::edit);
        ui.choose(ActionId,6);ui.go();wait(Stage::review);
        ui.approve();ui.go();wait(Stage::done);
        require(!fs::exists(install) && !fs::exists(home/"NeuroModelerData") &&
                ui.browserRequests==0 && fs::is_empty(home/"scratch"),"remove without autostart");
        std::cout<<"PASS components\n";
        return 0;
    }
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
