#include "LaunchCli.h"
#include <iostream>
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <array>
#else
#include <cerrno>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace nm::launcher {
#ifdef _WIN32
// Inverse of the MS CRT splitting rules, including empty values and trailing slashes.
std::wstring quote(const std::wstring& word) {
    std::wstring result(1,L'"');
    std::size_t n = 0;
    for (const wchar_t c : word) {
        if (c == L'\\') { ++n; continue; }
        result.append(c == L'"' ? 2*n+1 : n, L'\\');
        result.push_back(c);
        n = 0;
    }
    result.append(2*n,L'\\');
    result.push_back(L'"');
    return result;
}
#endif
namespace {
void require(bool ok,const char* text) {
    if (!ok) throw Error(Code::io,text);
}
#ifdef _WIN32
struct Handle {
    HANDLE value = nullptr;
    ~Handle() { if (value && value != INVALID_HANDLE_VALUE) CloseHandle(value); }
};
struct Attributes {
    LPPROC_THREAD_ATTRIBUTE_LIST value = nullptr;
    ~Attributes() { if (value) DeleteProcThreadAttributeList(value); }
};
int runProcess(const Plan& plan) {
    std::wstring line = quote(plan.executable.native());
    for (const auto& word : plan.arguments) line += L" " + quote(fs::u8path(word).native());
    require(line.size() < 32767,"command too long");
    Handle group{CreateJobObjectW(nullptr,nullptr)};
    require(group.value != nullptr,"job unavailable");
    STARTUPINFOEXW si{};
    si.StartupInfo.cb = sizeof(si);
    std::array<Handle,3> streams;
    std::vector<HANDLE> pass;
    const DWORD keys[] = {STD_INPUT_HANDLE,STD_OUTPUT_HANDLE,STD_ERROR_HANDLE};
    const HANDLE self = GetCurrentProcess();
    for (std::size_t i=0; i<streams.size(); ++i) {
        HANDLE h = GetStdHandle(keys[i]);
        if (h && h != INVALID_HANDLE_VALUE &&
            DuplicateHandle(self,h,self,&streams[i].value,0,TRUE,DUPLICATE_SAME_ACCESS)) pass.push_back(streams[i].value);
    }
    SIZE_T size = 0;
    InitializeProcThreadAttributeList(nullptr,2,0,&size);
    std::vector<unsigned char> bytes(size);
    auto list = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(bytes.data());
    require(InitializeProcThreadAttributeList(list,2,0,&size) != FALSE,"attribute list");
    Attributes attributes{list};
    si.lpAttributeList = attributes.value;
    require(UpdateProcThreadAttribute(list,0,PROC_THREAD_ATTRIBUTE_JOB_LIST,&group.value,sizeof(HANDLE),nullptr,nullptr)
            != FALSE,"job attribute unavailable");
    if (!pass.empty()) {
        require(UpdateProcThreadAttribute(list,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,pass.data(),
                                         pass.size()*sizeof(HANDLE),nullptr,nullptr) != FALSE,"standard handles");
        si.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
        si.StartupInfo.hStdInput = streams[0].value;
        si.StartupInfo.hStdOutput = streams[1].value;
        si.StartupInfo.hStdError = streams[2].value;
    }
    PROCESS_INFORMATION process{};
    // Job membership is assigned by CreateProcessW before the first instruction.
    // No KILL_ON_JOB_CLOSE. Leaving the launcher does not request process termination.
    require(CreateProcessW(plan.executable.c_str(),line.data(),nullptr,nullptr,!pass.empty(),
                           EXTENDED_STARTUPINFO_PRESENT,nullptr,plan.workingDirectory.c_str(),
                           &si.StartupInfo,&process) != FALSE,"could not launch program");
    Handle child{process.hProcess}, thread{process.hThread};
    require(WaitForSingleObject(child.value,INFINITE)==WAIT_OBJECT_0,"wait failed");
    DWORD result = 0;
    require(GetExitCodeProcess(child.value,&result) != FALSE,"missing exit status");
    for (;;) {
        JOBOBJECT_BASIC_ACCOUNTING_INFORMATION info{};
        require(QueryInformationJobObject(group.value,JobObjectBasicAccountingInformation,&info,sizeof(info),nullptr) != FALSE,
                "job accounting");
        if (!info.ActiveProcesses) break;
        Sleep(25);
    }
    return static_cast<int>(result);
}
#else
int runProcess(const Plan& plan) {
    // This executable owns no unrelated children. Adopt orphaned grandchildren, even
    // after setsid(), and keep the shared application lease until the last one exits.
    require(prctl(PR_SET_CHILD_SUBREAPER,1,0,0,0)==0,"subreaper unavailable");
    std::vector<std::string> words{plan.executable.string()};
    words.insert(words.end(),plan.arguments.begin(),plan.arguments.end());
    std::vector<char*> args;
    for (auto& s : words) args.push_back(s.data());
    args.push_back(nullptr);
    // Build an environment for execve only. No global process setting or
    // user configuration is changed. In particular no empty path means cwd.
    std::vector<char*> vars;
    for (auto e=environ; e && *e; ++e) {
        const std::string variable(*e);
        if (variable.rfind("LD_LIBRARY_PATH=",0)==0) continue;
        // A running wizard may use a different Qt and a removable medium.
        // Each application resolves its own plugins through its installed qt.conf.
        if (variable.rfind("QT_PLUGIN_PATH=",0)==0 ||
            variable.rfind("QT_QPA_PLATFORM_PLUGIN_PATH=",0)==0) continue;
        if (!plan.fontConfig.empty() && (variable.rfind("FONTCONFIG_FILE=",0)==0 ||
            variable.rfind("FONTCONFIG_PATH=",0)==0)) continue;
        vars.push_back(*e);
    }
    std::string fonts="FONTCONFIG_FILE="+plan.fontConfig;
    if (!plan.fontConfig.empty()) vars.push_back(fonts.data());
    std::string path="LD_LIBRARY_PATH="+plan.libraries;
    if (!plan.libraries.empty()) vars.push_back(path.data());
    vars.push_back(nullptr);
    auto primary = fork();
    require(primary >= 0,"fork failed");
    if (primary == 0) {
        if (chdir(plan.workingDirectory.c_str()) != 0) _exit(126);
        execve(plan.executable.c_str(),args.data(),vars.data());
        _exit(127);
    }
    bool seen = false;
    int result = 0;
    for (;;) {
        int status = 0;
        auto id = waitpid(-1,&status,0);
        if (id < 0 && errno == EINTR) continue;
        if (id < 0 && errno == ECHILD) break;
        require(id > 0,"wait failed");
        if (id == primary) {
            result = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
            seen = true;
        }
    }
    require(seen,"missing exit status");
    return result;
}
#endif
}
int Prepared::run() const { return runProcess(plan_); }
}
