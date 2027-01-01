#include "Start.h"
#include "LaunchCli.h"

#include <array>
#include <chrono>
#include <utility>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <spawn.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace nm::setup::wizard {
namespace {
using Words=std::vector<std::string>;
using Clock=std::chrono::steady_clock;
void check(bool valid) {
    if (!valid) throw Error(Code::io,"Не удалось подготовить процесс. Проверьте путь программы и права запуска.");
}
fs::path self() {
#ifdef _WIN32
    std::wstring name(32768,L'\0');
    auto n=GetModuleFileNameW(nullptr,name.data(),DWORD(name.size()));
    check(n && n<name.size());
    name.resize(n);
    auto path=fs::path(name);
#else
    auto path=fs::path("/proc/self/exe");
#endif
#ifdef NM_START_TEST
    // The test-only GUI driver is a sibling, never a new entry in SetupMain.
    return fs::canonical(path).parent_path() /
#ifdef _WIN32
        "NeuroModelerSetup.exe";
#else
        "NeuroModelerSetup";
#endif
#else
    return path;
#endif
}

#ifdef _WIN32
struct Handle {
    HANDLE value=nullptr;
    ~Handle() { if (value && value!=INVALID_HANDLE_VALUE) CloseHandle(value); }
};
struct Attributes {
    LPPROC_THREAD_ATTRIBUTE_LIST value=nullptr;
    ~Attributes(){ if (value) DeleteProcThreadAttributeList(value); }
};
#else
struct Socket {
    int value=-1;
    ~Socket(){ if (value>=0) ::close(value); }
};
struct Mapping {
    posix_spawn_file_actions_t actions;
    Mapping(){check(posix_spawn_file_actions_init(&actions)==0);}
    ~Mapping(){posix_spawn_file_actions_destroy(&actions);}
};
#endif
class Process final {
    std::string buffered_;
    bool running_=false;
    int exit_=0;
#ifdef _WIN32
    Handle process_,reader_,writer_;
#else
    Socket channel_;
    pid_t pid_=-1;
#endif
public:
    void spawn(const fs::path& program,Words args,bool gui=false) {
#ifdef _WIN32
        auto line=nm::launcher::quote(program.native());
        for (auto& arg:args) line+=L" "+nm::launcher::quote(fs::u8path(arg).native());
        check(line.size()<32767);
        SECURITY_ATTRIBUTES inherit{sizeof(SECURITY_ATTRIBUTES),nullptr,TRUE};
        Handle in,out,err;
        err.value=CreateFileW(L"NUL",GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,&inherit,
                              OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        check(err.value!=INVALID_HANDLE_VALUE);
        if (!gui) {
            check(CreatePipe(&in.value,&writer_.value,&inherit,0)!=FALSE);
            check(SetHandleInformation(writer_.value,HANDLE_FLAG_INHERIT,0)!=FALSE);
            check(CreatePipe(&reader_.value,&out.value,&inherit,0)!=FALSE);
            check(SetHandleInformation(reader_.value,HANDLE_FLAG_INHERIT,0)!=FALSE);
        }
        SIZE_T size=0;
        InitializeProcThreadAttributeList(nullptr,1,0,&size);
        std::vector<unsigned char> bytes(size);
        auto list=reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(bytes.data());
        check(InitializeProcThreadAttributeList(list,1,0,&size)!=FALSE);
        Attributes attributes{list};
        HANDLE pass[]={err.value,in.value,out.value};
        check(UpdateProcThreadAttribute(list,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,pass,
                 gui?sizeof(HANDLE):sizeof(pass),nullptr,nullptr)!=FALSE);
        STARTUPINFOEXW si{};
        si.StartupInfo.cb=sizeof(si);
        si.StartupInfo.dwFlags=STARTF_USESTDHANDLES;
        si.StartupInfo.hStdInput=gui?err.value:in.value;
        si.StartupInfo.hStdOutput=gui?err.value:out.value;
        si.StartupInfo.hStdError=err.value;
        si.lpAttributeList=list;
        PROCESS_INFORMATION pi{};
        check(CreateProcessW(program.c_str(),line.data(),nullptr,nullptr,TRUE,
                EXTENDED_STARTUPINFO_PRESENT|CREATE_NO_WINDOW,nullptr,nullptr,&si.StartupInfo,&pi)!=FALSE);
        process_.value=pi.hProcess;
        CloseHandle(pi.hThread);
#else
        Mapping mapping;
        auto& m=mapping.actions;
        Socket child;
        if (gui) {
            check(posix_spawn_file_actions_addopen(&m,STDIN_FILENO,"/dev/null",O_RDONLY,0)==0);
            check(posix_spawn_file_actions_addopen(&m,STDOUT_FILENO,"/dev/null",O_WRONLY,0)==0);
        } else {
            int pair[2];
            check(socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,pair)==0);
            channel_.value=pair[0]; child.value=pair[1];
            check(posix_spawn_file_actions_adddup2(&m,child.value,STDIN_FILENO)==0);
            check(posix_spawn_file_actions_adddup2(&m,child.value,STDOUT_FILENO)==0);
        }
        check(posix_spawn_file_actions_addopen(&m,STDERR_FILENO,"/dev/null",O_WRONLY,0)==0);
        args.insert(args.begin(),program.string());
        std::vector<char*> raw;
        for (auto& arg : args) raw.push_back(arg.data());
        raw.push_back(nullptr);
        check(posix_spawn(&pid_,program.c_str(),&m,nullptr,raw.data(),environ)==0);
#endif
        running_=true;
    }
    bool alive() {
        if (!running_) return false;
#ifdef _WIN32
        if (WaitForSingleObject(process_.value,0)==WAIT_TIMEOUT) return true;
        DWORD code{};
        exit_=GetExitCodeProcess(process_.value,&code)?int(code):74;
#else
        int status=0;
        auto waited=waitpid(pid_,&status,WNOHANG);
        if (waited==0 || (waited<0 && errno==EINTR)) return true;
        exit_=waited==pid_ && WIFEXITED(status)?WEXITSTATUS(status):74;
#endif
        running_=false;
        return false;
    }
    int result() const { return exit_; }
    std::string read() {
        char bytes[384];
#ifdef _WIN32
        DWORD n=0;
        if (reader_.value && PeekNamedPipe(reader_.value,nullptr,0,nullptr,&n,nullptr) && n &&
            ReadFile(reader_.value,bytes,sizeof(bytes),&n,nullptr)) buffered_.append(bytes,n);
#else
        if (channel_.value>=0) {
            auto n=recv(channel_.value,bytes,sizeof bytes,MSG_DONTWAIT);
            if (n>0) buffered_.append(bytes,std::size_t(n));
        }
#endif
        const auto end=buffered_.find('\n');
        if (end==std::string::npos && buffered_.size()<384) return {};
        if (end==std::string::npos || end>200) { buffered_.clear(); return "INVALID"; }
        auto line=buffered_.substr(0,end);
        buffered_.erase(0,end+1);
        if (!line.empty() && line.back()=='\r') line.pop_back();
        return line.empty()?"INVALID":line;
    }
    bool ask() {
        if (!alive()) return false;
#ifdef _WIN32
        DWORD n=0;
        return writer_.value && WriteFile(writer_.value,"S",1,&n,nullptr) && n==1;
#else
        return channel_.value>=0 && send(channel_.value,"S",1,MSG_DONTWAIT|MSG_NOSIGNAL)==1;
#endif
    }
};
}
struct Start::Data {
    DestinationKind mode;
    Process dispatcher,portal,gui;
    Words common;
    bool dispatched=false,online=false,closing=false,agreed=false,done=false,waiting=false;
    Clock::time_point deadline{};
    bool offlineBusy=false,readyAddress=false;
    std::string text,failure;
    explicit Data(DestinationKind choice):mode(choice){}
    void set(const std::string& msg) { text=msg; }
    void startPortal() {
        auto args=common;
        args.insert(args.end(),{"portal","--","--port","18724","--setup-session"});
        if (mode==DestinationKind::practice) args.insert(args.end(),{"--workspace","@default"});
        portal.spawn(self(),args);
        deadline=Clock::now()+std::chrono::minutes(3);
        if (!closing) set("Проверяем файлы и ждём локальный адрес портала…");
    }
    void requestStop() {
        if (done || closing) return;
        closing=true;
        online=false;
        if (dispatcher.alive()) dispatcher.ask();
        else portal.ask();
        deadline=Clock::now()+std::chrono::seconds(30);
        set("Запрошено завершение локального сеанса. Дождитесь ответа.");
    }
    void failedStart(const std::string& reason) {
        if (failure.empty()) failure=reason;
        requestStop();
        set(failure);
    }
    void tick() {
        if (done) return;
        if (mode==DestinationKind::designer) {
            if (gui.alive()) return;
            done=true;
            set(gui.result()==0?"Окно и его дочерние процессы завершили работу.":
                "Окно завершилось с ошибкой. Проверьте выбранную папку, выпуск и свободное место.");
            return;
        }
        const bool practice=mode==DestinationKind::practice;
        const auto d=dispatcher.read();
        if (d=="QUEUE_PENDING") {
            closing=true;
            set("В личной очереди остались задания. Мастер их не запускает. Для осознанного продолжения "
                "запустите диспетчер из терминала с тем же каталогом Workspace.");
        } else if (d=="READY" && !dispatched) {
            dispatched=true;
            if (!closing && dispatcher.alive()) {
                try { startPortal(); }
                catch (...) { failedStart("Не удалось запустить портал. Проверьте файлы поставки."); }
            }
        } else if (d=="STOPPING" && closing) {
            agreed=true;
            portal.ask();
            waiting=true;
            set("Закройте открытые из практикума окна. Мастер дождётся завершения дочерних процессов.");
        } else if (d=="BUSY" && closing) {
            closing=false;
            online=dispatched && portal.alive() && readyAddress;
            offlineBusy=!online;
            if (offlineBusy)
                set("Есть активная операция. Портал недоступен. Диспетчер продолжает работу. Дождитесь окончания "
                    "или подключитесь к этой папке Workspace из терминала, затем снова выберите «Завершить сеанс».");
            else
                set("Есть активная операция или результат ещё не подтверждён. Дождитесь окончания либо отмените "
                    "расчёт в практикуме, затем снова выберите «Завершить сеанс».");
        } else if (!d.empty()) {
            failedStart("Диспетчер не подтвердил готовность. Проверьте выпуск.");
        }
        const auto reply=portal.read();
        if (reply==localUrl && !closing && !readyAddress) {
            if (portal.alive() && (!practice || (dispatched && dispatcher.alive()))) {
                readyAddress=online=true;
                set(practice?"Практикум готов. Расчёт запускается отдельно по вашей команде.":
                             "Доступно чтение материалов без подключения к диспетчеру.");
            }
        } else if (reply=="STOPPING" && closing) {
            waiting=true;
        } else if (!reply.empty() && !(reply==localUrl && closing)) {
            failedStart("Портал не подтвердил ожидаемый локальный адрес. Переход запрещён.");
        }
        const bool haveDispatcher=dispatcher.alive(), havePortal=portal.alive();
        if (!closing && ((practice && !haveDispatcher) ||
            ((!practice || dispatched) && !havePortal && !offlineBusy))) {
            failedStart(practice && !haveDispatcher?
                "Диспетчер недоступен. Проверьте выпуск и убедитесь, что папку Workspace не использует другой процесс.":
                "Не удалось открыть выбранный локальный адрес. Закройте другой портал и проверьте установку.");
        }
        if (!online && !closing && !offlineBusy && Clock::now()>=deadline) {
            failedStart("Ответа нет. Запрошено завершение. Проверьте доступ к файлам.");
        }
        if (closing && !havePortal && !haveDispatcher) {
            done=true;
            if (!failure.empty()) set(failure);
            else if (waiting && (!practice || agreed)) set("Локальный сеанс завершён. Личные данные остаются в выбранной папке.");
        } else if (closing && !waiting && Clock::now()>=deadline) {
            set("Ожидаем завершения процесса. Данные не удаляются, принудительная остановка не выполняется.");
        }
    }
};
Start::Start(const model::Plan& plan,const fs::path& data,DestinationKind choice)
  : data_(new Data(choice)) {
    const auto& store=plan.request().store;
    const auto& p=plan.preview();
    check(!p.pin.empty() && !store.folder.empty() && (!p.standalone || choice==DestinationKind::designer));
    auto& d=*data_;
    d.common={"--launch","--root",(store.parent/store.folder).u8string(),"--data",data.u8string(),
              "--target",store.target,"--approved",p.pin,"--edition",p.developer?"developer":"base"};
    // A concurrent change can keep the same release pin and Developer flag.
    // Bind both child launches to the exact component set shown by the wizard.
    if (p.requested.any()) {
        check(!p.activation.empty());
        d.common.insert(d.common.end(),{"--activation",p.activation});
    }
    d.deadline=Clock::now()+std::chrono::minutes(3);
    auto args=d.common;
    if (choice==DestinationKind::designer) {
        args.insert(args.end(),{"gui","--","--scenario","designer"});
        d.gui.spawn(self(),args,true);
        d.set("Запуск Проектировщика. Закройте окно приложения, когда закончите работу. "
              "Мастер можно закрыть, блокировка обновления сохранится до выхода из программы.");
    } else if (choice==DestinationKind::reader) d.startPortal();
    else {
        check(choice==DestinationKind::practice);
        args.insert(args.end(),{"dispatcher","--","--workspace","@default","--console","@default"});
        if (p.requested.none() || selection::resolve(p.requested).installed.test(
                    static_cast<std::size_t>(selection::Component::designer)))
            args.insert(args.end(),{"--gui","@default"});
        args.insert(args.end(),{"--fig5","@default","--iris2022","@default","--setup-session"});
        d.dispatcher.spawn(self(),args);
        d.set("Проверяем рабочую копию и ждём подтверждения диспетчера…");
    }
}
Start::~Start()=default;
bool Start::poll() {
    auto before=data_->text;
    auto ready=data_->online;
    auto done=data_->done;
    data_->tick();
    return before!=data_->text || ready!=data_->online || done!=data_->done;
}
bool Start::desktop() const {return data_->mode==DestinationKind::designer;}
bool Start::finished() const {return data_->done;}
void Start::stop() { if (!desktop()) data_->requestStop(); }
bool Start::canBrowse() const {
    return data_->online && data_->portal.alive() &&
           (data_->mode!=DestinationKind::practice || data_->dispatcher.alive());
}
std::string Start::status() const { return data_->text; }
} // namespace nm::setup::wizard
