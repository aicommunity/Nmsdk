#include "SetupModel.h"
#include "Detail.h"
#ifdef NMSDK_SETUP_LAUNCH
#include "LaunchCli.h"
#endif
#ifdef NMSDK_SETUP_GUI
#include "Wizard/Wizard.h"
#endif
#include <algorithm>
#include <csignal>
#include <iostream>
#include <set>
#include <sstream>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

namespace {
using namespace nm::setup;
using namespace nm::setup::model;
using Words = std::vector<std::string>;

#ifdef _WIN32
volatile LONG interrupted;
BOOL WINAPI stop(DWORD why) {
    if (why != CTRL_C_EVENT && why != CTRL_BREAK_EVENT) return FALSE;
    InterlockedExchange(&interrupted,1);
    return TRUE;
}
bool cancelled() { return InterlockedCompareExchange(&interrupted,0,0)!=0; }
#else
volatile std::sig_atomic_t interrupted;
void stop(int) { interrupted = 1; }
bool cancelled() { return interrupted!=0; }
#endif

void require(bool ok, const char* text) {
    if (!ok) throw Error(Code::invalid,text);
}

void write(const std::string& text, bool progress=false) {
#ifdef _WIN32
    HANDLE fd = GetStdHandle(progress ? STD_ERROR_HANDLE : STD_OUTPUT_HANDLE);
    DWORD mode = 0;
    if (GetConsoleMode(fd,&mode)) {
        const auto wide = fs::u8path(text).native();
        DWORD count = 0;
        WriteConsoleW(fd,wide.data(),static_cast<DWORD>(wide.size()),&count,nullptr);
        return;
    }
#endif
    (progress ? std::cerr : std::cout) << text << std::flush;
}
std::string read(const std::string& prompt) {
    write(prompt+" ");
    std::string result;
#ifdef _WIN32
    const auto fd = GetStdHandle(STD_INPUT_HANDLE);
    DWORD mode = 0;
    if (GetConsoleMode(fd,&mode)) {
        wchar_t buf[4096];
        DWORD used = 0;
        if (!ReadConsoleW(fd,buf,4096,&used,nullptr) || !used) throw Error(Code::cancelled,"cancelled");
        require(buf[used-1]==L'\n',"Введена слишком длинная строка.");
        result = fs::path(std::wstring(buf,used-1)).u8string();
    } else
#endif
    if (!std::getline(std::cin,result)) throw Error(Code::cancelled,"cancelled");
    if (!result.empty() && result.back()=='\r') result.pop_back();
    if (result=="!" || cancelled()) throw Error(Code::cancelled,"cancelled");
    return result;
}

fs::path executableFolder() {
#ifdef _WIN32
    std::wstring name(32768,L'\0');
    const auto n = GetModuleFileNameW(nullptr,name.data(),static_cast<DWORD>(name.size()));
    require(n && n<name.size(),"Не удалось определить путь установщика. Задайте --medium.");
    name.resize(n);
    return fs::path(name).parent_path();
#else
    return fs::read_symlink("/proc/self/exe").parent_path();
#endif
}

fs::path selectedPath(const std::string& text) {
    require(!text.empty() && std::none_of(text.begin(),text.end(),
            [](unsigned char ch){ return ch<32 || ch==127; }),"Укажите полный путь без управляющих символов.");
    auto p = fs::u8path(text);
    if (!p.has_filename()) p = p.parent_path();
    require(p.is_absolute() && p.has_relative_path() && p.lexically_normal()==p,
            "Укажите абсолютный путь к локальной папке без . и ..");
    return p;
}

std::string quote(const std::string& text) {
    std::string s = "\"";
    for (unsigned char c : text) {
        if (c=='"' || c=='\\') s += '\\';
        if (c>=32) s += static_cast<char>(c);
        else s += ' ';
    }
    return s+'"';
}
const char* jsonBool(bool flag) { return flag ? "true" : "false"; }

constexpr Operation operations[] = {
    Operation::install, Operation::developer, Operation::update,
    Operation::rollback, Operation::remove, Operation::check, Operation::verify, Operation::change
};
const char* help = R"(NeuroModelerSetup   Мастер установки NeuroModeler в личную папку

Для запуска текстового мастера укажите --interactive. Справка выводится по --help.
В командной строке первой укажите одну операцию.
  install    установить базовую версию в новую папку
  developer  добавить средства разработчика к тому же выпуску прежней схемы
  change     изменить состав установки того же выпуска (опись версии 3)
  update     обновить с сохранением прежней версии и набора компонентов
  rollback   обменять текущую и предыдущую версии
  remove     удалить установленные версии, сохранив изменённые файлы
  check      сверить файлы действующей установки
  verify     проверить комплект отдельно от установки

  --target ABI      win-x64-qt5 или linux-x64-qt5, linux-x64-qt6
  --approved SHA256 одобренная сумма layout.json, повторите для прежних выпусков
  --root DIR        полный путь установки. Для verify не указывается
  --mode full|lite|standalone  для install, update, verify (developer и change только full и lite)
  --preset NAME     desktop, researcher, reading, server или complete
  --components LIST вместо набора укажите имена через запятую без пробелов
                    designer,console,examples,course,publications,control,compute,developer
  Для описи версии 3 укажите набор или список при install, change или verify.
  Без выбора verify Full проверяет все архивы. При update прежний состав сохраняется.
  --medium DIR      папка распакованного носителя, по умолчанию рядом с установщиком
  --origin SHA256=HTTPS_ROOT   утверждённые сумма и адрес Lite с завершающей /
  --scratch DIR     личная папка временных файлов Lite, обязательна для verify
  --verify-developer  для verify Lite проверить также дополнение
  --plan            показать объём без установки, проверки пакетов и загрузки
  --yes             подтвердить изменения или сетевую загрузку
  --json            итоговый JSON в stdout, сообщения о ходе работы в stderr

Каждое изменение и обращение к сети требует --yes. Для прерывания нажмите Ctrl+C.
До запуска проверьте установщик. Суммы и адрес получите отдельно у издателя.
Папка родителя должна существовать. Не выбирайте системную или общую папку.
)";

struct Options {
    Request request;
    bool plan=false, yes=false, json=false;
};
Options parse(const Words& args) {
    Options flags;
    auto& r = flags.request;
    auto& store = r.store;
    bool selected=false;
    for (auto op : operations) if (args.front()==command(op)) {
        r.action=op;
        selected=true;
    }
    require(selected,"Неизвестное действие. Откройте --help.");
    std::set<std::string> seen;
    for (std::size_t i=1;i<args.size();++i) {
        const auto& k = args[i];
        require(seen.insert(k).second || k=="--approved","Параметр передан дважды.");
        if (k=="--yes") flags.yes=true;
        else if (k=="--plan") flags.plan=true;
        else if (k=="--json") flags.json=true;
        else if (k=="--verify-developer") r.verifyDeveloper=true;
        else {
            require(i+1<args.size() && args[i+1].rfind("--",0)!=0,"Не указано значение параметра.");
            const auto& v = args[++i];
            if (k=="--root") {
                const auto root=selectedPath(v);
                store.parent=root.parent_path();
                store.folder=root.filename();
            } else if (k=="--target") store.target=v;
            else if (k=="--approved") store.approved.push_back(v);
            else if (k=="--preset" || k=="--components") {
                require(r.requested.none(),"Укажите либо набор, либо перечень компонентов.");
                try { r.requested=selection::parse(v,k=="--preset"); }
                catch (const std::invalid_argument&) {
                    throw Error(Code::invalid,"Проверьте название набора или список компонентов без повторов.");
                }
            } else if (k=="--mode") {
                require(v=="full" || v=="lite" || v=="standalone","Укажите вариант full, lite или standalone.");
                r.media = v=="standalone" ? Media::standalone : v=="full" ? Media::full : Media::lite;
            } else if (k=="--medium") r.medium=selectedPath(v);
            else if (k=="--scratch") r.scratch=selectedPath(v);
            else if (k=="--origin") {
                const auto at = v.find('=');
                require(at==64 && v.size()>65, "Задайте утверждённый канал в формате SHA256=HTTPS_ROOT.");
                r.origins.push_back({v.substr(0,at),v.substr(at+1)});
            } else throw Error(Code::invalid,"Неизвестный параметр. Откройте --help.");
        }
    }
    require(!flags.yes || !flags.plan,"Укажите только один вариант подтверждения.");
    if (r.action!=Operation::verify) require(!store.folder.empty(),"Укажите папку установки через --root.");
    if (needsMedium(r.action)) {
        require(seen.count("--mode")!=0,"Выберите тип поставки через --mode full, --mode lite или --mode standalone.");
        if (r.medium.empty()) r.medium=executableFolder();
    } else require(!seen.count("--mode"),"Для работы с установленной версией носитель не используется.");
    return flags;
}
std::string choice(const std::string& prompt, const std::string& allowed) {
    for (;;) {
        auto text = read(prompt);
        if (text.size()==1 && allowed.find(text[0])!=allowed.npos) return text;
        write("Введите один из предложенных номеров или ! для выхода.\n");
    }
}
bool yes(const std::string& text) {
    return text=="ДА" || text=="Да" || text=="да" || text=="YES" || text=="yes";
}
Options wizard() {
    write("\nNeuroModeler   Установка в личную папку\n"
          "Сохраните проекты и закройте программы перед изменениями.\n"
          "Только NeuroModeler устанавливает Проектировщик, консоль и примеры без сети.\n"
          "Full содержит все части. Его можно использовать без сети.\n"
          "Lite получает нужные архивы по утверждённому адресу HTTPS.\n"
          "Для выпуска с выбором компонентов можно изменить состав после установки.\n"
          "Если у вас архив ZIP, сначала распакуйте его целиком в отдельную папку.\n"
          "Знак ! завершает ввод. Во время операции для отмены нажмите Ctrl+C.\n\n");
    unsigned index=0;
    for (auto op : operations) write(std::to_string(++index)+". "+title(op)+"\n");
    const auto op = operations[choice("Выберите действие [1–8]","12345678")[0]-'1'];
    Words args{command(op),"--target"};
#ifdef _WIN32
    args.push_back("win-x64-qt5");
#else
    args.push_back(choice("Какой комплект Linux выбран?  5. Qt 5.15.3   6. Qt 6.2.4","56")=="5"
                   ? "linux-x64-qt5" : "linux-x64-qt6");
#endif
    if (op!=Operation::verify) {
        if (op==Operation::install)
            write("Укажите новое имя в личной папке. Родительская папка должна существовать.\n");
        args.insert(args.end(),{"--root",read("Полный путь папки установки")});
    }
    write("Потребуется SHA-256 файла layout.json из независимо проверенного сообщения издателя.\n"
          "Не берите контрольную сумму из загруженного комплекта.\n");
    if (op!=Operation::install && op!=Operation::verify)
        write("Добавьте суммы прежних и нового выпусков через пробел. При удалении нужны все версии.\n");
    std::istringstream pins(read("Одобренные суммы SHA-256, 64 знака 0–9 и a–f каждая"));
    for (std::string pin; pins>>pin;) args.insert(args.end(),{"--approved",pin});
    if (needsMedium(op)) {
        auto path=read("Папка распакованного комплекта [Enter — рядом с установщиком]");
        if (!path.empty()) args.insert(args.end(),{"--medium",path});
        const auto format=choice("Какой комплект получен?  1. Full   2. Lite   3. Только NeuroModeler","123");
        const bool lite=format=="2";
        args.insert(args.end(),{"--mode",lite ? "lite" : format=="3" ? "standalone" : "full"});
        bool selectable=false;
        if (format!="3" && (op==Operation::install || op==Operation::change || op==Operation::verify)) {
            const auto directory=path.empty() ? executableFolder() : selectedPath(path);
            // Presentation hint only. Plan authenticates the complete medium.
            selectable=detail::readText(directory/"layout.json",16u*1024u*1024u)
                            .rfind("{\"distribution\":\"components\",",0)==0;
        }
        if (selectable) {
            write("1. Только NeuroModeler   2. Рабочее место исследователя\n"
                  "3. Курс и публикации    4. Вычислительный узел    5. Все компоненты\n");
            auto preset=choice("Начальный набор [1–5]","12345")[0]-'1';
            auto initial=selection::preset(static_cast<selection::Preset>(preset));
            write("Начальный выбор   "+selection::list(initial)+"\n"
                  "Доступны designer,console,examples,course,publications,control,compute,developer\n");
            const auto list=read("Измените список целиком или нажмите Enter, чтобы оставить выбранный набор");
            args.insert(args.end(),{"--components",list.empty()?selection::list(initial):list});
        }
        if (lite) {
            write("Используйте только адрес для выбранного выпуска из того же сообщения издателя.\n");
            args.insert(args.end(),{"--origin",read("Сумма и адрес в формате SHA256=https://сервер/папка/")});
            if (op==Operation::verify) {
                args.insert(args.end(),{"--scratch",read("Личная папка для временных архивов")});
                if (!selectable && choice("Что проверить?  1. База   2. База и дополнение","12")=="2")
                    args.push_back("--verify-developer");
            }
        }
    }
    return parse(args);
}

std::string edition(const std::string& version, bool developer) {
    return version + (developer ? " со средствами разработчика" : " без дополнения") +
        (version.rfind("0.0.0.",0)==0 ? " (тестовый пакет)" : "");
}
void show(const Plan& plan) {
    const auto& p = plan.preview();
    const auto& r = plan.request();
    const auto op = r.action;
    write("\n"+std::string(title(op))+"   "+r.store.target+"\n");
    if (op!=Operation::verify) write("Папка установки   "+(r.store.parent/r.store.folder).u8string()+"\n");
    if (!p.previous.empty()) write("Установлено   "+edition(p.previous,p.previousDeveloper)+"\n");
    if (needsMedium(op))
        write(std::string("Комплект   ")+(r.media==Media::standalone ? "Только NeuroModeler " : r.media==Media::lite ? "Lite " : "Full ")+r.medium.u8string()+"\n");
    if (op!=Operation::check && !p.version.empty()) write("Выбрано   "+edition(p.version,p.developer)+"\n");
    if (p.standalone || p.previousStandalone) write("Отдельная установка NeuroModeler с консолью и примерами.\n");
    if (p.requested.any()) {
        const auto choice=selection::resolve(p.requested);
        write("Явный выбор   "+selection::list(choice.requested)+"\n");
        if (choice.automatic().any()) write("По зависимостям   "+selection::list(choice.automatic())+"\n");
        if (choice.portal) write("Для выбранных разделов добавляется общая веб-программа.\n");
    }
    if (!p.pin.empty()) write("SHA-256 описания   "+p.pin+"\n");
    if (op==Operation::remove) {
        if (p.resumingRemoval) write("Ранее начатое удаление будет продолжено.\n");
        write("Версий в списке   "+std::to_string(p.versions)+"\n"
              "Удаляются только известные файлы с совпадающими данными.\n"
              "Изменённые и посторонние файлы сохраняются. Откат после удаления невозможен.\n");
    } else if (op==Operation::verify) {
        write("Сверка архива не создаёт постоянную установку.\n");
    } else if (op==Operation::rollback) {
        write("Предыдущая версия станет активной. Текущая сохранится для возврата.\n");
    }
    write("По перечню   "+std::to_string(p.files)+" файлов, "+std::to_string(p.fileBytes)+" байт\n");
    if (p.candidateBytes)
        write("Для новой версии потребуется ещё не менее "+std::to_string(p.candidateBytes)+" байт.\n");
    if (p.runtimeBytes)
        write("При первом запуске для отдельной рабочей копии потребуется около "+
              std::to_string(p.runtimeBytes)+" байт и место для данных.\n");
    if (p.downloadBytes)
        write("Сервер   "+p.origin+"\nВременная папка   "+r.scratch.u8string()+
              "\nЗагрузка без повторов   "+std::to_string(p.downloadBytes)+" байт\n");
}
std::string summary(const Plan& plan, bool planned, const Outcome& done) {
    const auto& p = plan.preview();
    const auto& r = plan.request();
    std::ostringstream s;
    s << "{\"ok\":true,\"operation\":" << quote(command(r.action))
      << ",\"status\":" << quote(planned ? "plan" : "done")
      << ",\"target\":" << quote(r.store.target)
      << ",\"mode\":" << quote(!needsMedium(r.action) ? "installed" :
            (r.media==Media::standalone ? "standalone" : r.media==Media::full ? "full" : "lite"))
      << ",\"confirmation\":" << jsonBool(p.confirmation)
      << ",\"resumingRemoval\":" << jsonBool(p.resumingRemoval)
      << ",\"previous\":" << quote(p.previous)
      << ",\"previousDeveloper\":" << jsonBool(p.previousDeveloper)
      << ",\"version\":" << quote(p.version) << ",\"developer\":" << jsonBool(p.developer)
      << ",\"testPackage\":" << jsonBool(p.version.rfind("0.0.0.",0)==0)
      << ",\"pin\":" << quote(p.pin) << ",\"versionsBefore\":" << p.versions
      << ",\"files\":" << p.files << ",\"fileBytes\":" << p.fileBytes
      << ",\"candidateBytes\":" << p.candidateBytes << ",\"runtimeBytes\":" << p.runtimeBytes
      << ",\"downloadBytes\":" << p.downloadBytes;
    if (p.standalone || p.previousStandalone) s << ",\"standalone\":true";
    if (p.requested.any()) {
        const auto choice=selection::resolve(p.requested);
        s << ",\"activation\":" << quote(p.activation)
          << ",\"requested\":" << quote(selection::list(p.requested))
          << ",\"installed\":" << quote(selection::list(choice.installed))
          << ",\"automatic\":" << quote(selection::list(choice.automatic()))
          << ",\"portal\":" << jsonBool(choice.portal);
    }
    if (!planned && r.action==Operation::remove)
        s << ",\"removed\":" << done.removal.removed << ",\"retained\":" << done.removal.retained
          << ",\"folderRemains\":" << jsonBool(done.removal.folderRemains);
    return s.str()+"}\n";
}

Callbacks progress(bool json) {
    Callbacks cb;
    cb.hooks.cancelled = cancelled;
    cb.hooks.phase = [json](const std::string& key){
        write(json ? "{\"phase\":"+quote(key)+"}\n" : std::string(phaseText(key))+"…\n",true);
    };
    cb.transfer = [json](const TransferProgress& p){
        const auto attempt=std::to_string(p.attempt);
        const auto now=std::to_string(p.received);
        const auto all=std::to_string(p.total);
        const auto stage=p.phase==TransferPhase::starting ? "starting" :
            p.phase==TransferPhase::receiving ? "receiving" :
            p.phase==TransferPhase::retrying ? "retrying" : "verified";
        if (json)
            write("{\"phase\":"+quote(stage)+",\"package\":"+quote(p.key)+",\"attempt\":"+attempt+
                  ",\"received\":"+now+",\"total\":"+all+"}\n",true);
        else if (p.phase==TransferPhase::retrying)
            write(p.received ? "Связь прервана. Запросим продолжение после " + now + " байт.\n"
                             : "Связь прервана. Загрузка начнётся заново.\n",true);
        else if (p.phase==TransferPhase::verified)
            write("Размер и контрольная сумма архива подтверждены.\n",true);
        else
            write("Попытка "+attempt+"   "+now+" из "+all+" байт\n",true);
    };
    return cb;
}
int run(const Options& flags, bool interactive) {
    auto cb=progress(flags.json);
    Plan plan(flags.request,cb);
    if (!flags.json) show(plan);
    if (flags.plan) {
        write(flags.json ? summary(plan,true,{}) : "Показан план. Действие не выполнялось.\n");
        return 0;
    }
    bool confirmed=flags.yes;
    if (plan.preview().confirmation) {
        if (interactive) {
            if (!yes(read("Чтобы выполнить это действие, введите ДА. Любой другой ответ отменяет его.")))
                throw Error(Code::cancelled,"cancelled");
            confirmed=true;
        } else if (!confirmed) {
            throw Error(Code::invalid,"Сначала просмотрите --plan. Для выполнения требуется --yes.");
        }
    }
    const auto done = plan.execute(confirmed,cb);
    if (flags.json) write(summary(plan,false,done));
    else switch (flags.request.action) {
    case Operation::check: write("Файлы текущей версии совпадают с описанием выпуска.\n"); break;
    case Operation::verify: write("Выбранные архивы прошли проверку.\n"); break;
    case Operation::remove:
        write("Удалено файлов   "+std::to_string(done.removal.removed)+
              "\nИзменённых штатных файлов сохранено   "+std::to_string(done.removal.retained)+"\n");
        if (done.removal.folderRemains) write("Содержимое папки сохранено частично. Проверьте оставшиеся данные.\n");
        break;
    default:
        write("Активная версия   "+edition(done.version.version,done.version.developer)+"\n");
        write("Файлы программы   "+done.version.program.u8string()+"\n");
        break;
    }
    return 0;
}

struct Failure { int exit; const char* name; };
Failure code(Code c) {
    switch (c) {
    case Code::invalid: return {64,"invalid"};
    case Code::changed: return {65,"changed"};
    case Code::unavailable: return {69,"unavailable"};
    case Code::io: return {74,"io"};
    case Code::busy: return {75,"busy"};
    case Code::cancelled: return {130,"cancelled"};
    }
    return {74,"io"};
}

int entry(const Words& args) {
#ifdef NMSDK_SETUP_LAUNCH
    if (!args.empty() && args.front()=="--launch")
        return nm::launcher::launch(Words(args.begin()+1,args.end()));
    if (args==Words{"--help"})
        write("Запуск установленной программы   --launch --help\n");
#endif
#ifdef NMSDK_SETUP_GUI
    if (args.empty() || args==Words{"--wizard"}) return nm::setup::wizard::run(executableFolder());
    if (args==Words{"--help"}) write("Запуск без параметров или --wizard открывает графический мастер.\n");
#endif
    if (args==Words{"--help"}) { write(help); return 0; }
    const bool interactive=args.empty() || args==Words{"--interactive"};
    const bool json=std::find(args.begin(),args.end(),"--json")!=args.end();
    for (;;) {
        Failure f{74,"io"};
        std::string text;
        try {
            return run(interactive ? wizard() : parse(args),interactive);
        } catch (const Error& e) {
            text=explain(e);
            f=code(e.code);
        } catch (const std::exception&) {
            text="Проверьте путь, права доступа и свободное место.";
        }
        if (json) write("{\"ok\":false,\"error\":"+quote(f.name)+",\"message\":"+quote(text)+"}\n");
        else write(text+"\n",true);
        if (!interactive || f.exit==130 || cancelled() ||
            !yes(read("Чтобы вернуться к выбору действия и повторить, введите ДА."))) return f.exit;
    }
}
} // namespace

#ifdef _WIN32
int wmain(int argc, wchar_t** argv) try {
    SetConsoleCtrlHandler(stop,TRUE);
    Words args;
    for (int i=1;i<argc;++i) args.push_back(fs::path(argv[i]).u8string());
#else
int main(int argc, char** argv) try {
    std::signal(SIGINT,stop);
    std::signal(SIGTERM,stop);
    Words args(argv+1,argv+argc);
#endif
    return entry(args);
} catch (const nm::setup::Error& e) {
    write(nm::setup::model::explain(e)+"\n",true);
    return code(e.code).exit;
} catch (...) {
    return 74;
}
