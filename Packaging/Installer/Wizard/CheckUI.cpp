#include "Wizard.h"
#include <iostream>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <objbase.h>
#include <thread>
#endif

int main() try {
    namespace fs=std::filesystem;
    const auto home=fs::current_path();
    if (home.filename().string().find("wizard-")!=0 || !fs::exists("sentinel") ||
        !fs::is_empty(home/"private") || !fs::is_empty(home/"scratch")) return 70;
#ifdef _WIN32
    // A test-only desktop for the one thread creating our own window.
    // No access to other windows, no switch to the new desktop.
    GUID guid{};
    if (FAILED(CoCreateGuid(&guid))) return 75;
    wchar_t desktopName[64]{};
    if (!StringFromGUID2(guid,desktopName,64)) return 75;
    const auto privateDesktop=CreateDesktopW(desktopName,nullptr,nullptr,0,
             DESKTOP_CREATEWINDOW|DESKTOP_READOBJECTS|DESKTOP_WRITEOBJECTS,nullptr);
    if (!privateDesktop) return 76;
    int result=77;
    try {
        std::thread driver([&]{
            if (!SetThreadDesktop(privateDesktop)) return;
            try { result=nm::setup::wizard::run(home/"01"/"Full"); }
            catch(const std::exception& e){ std::cerr<<e.what()<<'\n';result=78; }
        });
        driver.join();
    } catch (...) { CloseDesktop(privateDesktop); throw; }
    if (!CloseDesktop(privateDesktop)) return 79;
    std::cout << "private desktop released\n";
    return result;
#else
    return nm::setup::wizard::run(home/"01"/"Full");
#endif
} catch (const std::exception& e) {std::cerr << e.what() << "\n";return 71;}
