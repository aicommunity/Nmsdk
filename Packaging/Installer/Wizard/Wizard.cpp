#include "Wizard.h"
#include <algorithm>
#include <chrono>
#include <sstream>

namespace nm::setup::wizard {
namespace {
constexpr Operation ops[] = {Operation::install, Operation::developer, Operation::update,
                             Operation::rollback, Operation::check, Operation::verify, Operation::remove};
#ifdef _WIN32
const std::vector<std::string> targets{"win-x64-qt5"};
#else
const std::vector<std::string> targets{"linux-x64-qt5","linux-x64-qt6"};
#endif
const std::vector<std::string> formats{"Full — всё в распакованном архиве", "Lite — загрузить после подтверждения", "Только NeuroModeler — без сети"};
void ensure(bool ok,const char* why) { if (!ok) throw Error(Code::invalid,why); }
fs::path location(const std::string& value) {
    auto p=fs::u8path(value);
    if (!p.has_filename()) p=p.parent_path();
    ensure(p.is_absolute() && p.has_relative_path() && p.lexically_normal()==p &&
           std::none_of(value.begin(),value.end(),[](unsigned char c){ return c<32 || c==127; }),
           "Выберите папку на локальном диске. Укажите полный путь без переходов в родительский каталог.");
    return p;
}
Operation operation(const Form& f) {
    // The standalone wizard omits the Developer action from the visible list.
    const auto index = f.desktopMedium && f.action>0 ? std::size_t(f.action)+1 : std::size_t(f.action);
    ensure(index < std::size(ops),"Выберите действие.");
    return ops[index];
}
Request make(const Form& f) {
    ensure(f.platform>=0 && std::size_t(f.platform)<targets.size() &&
           std::size_t(f.format)<formats.size() && (!f.desktopMedium || f.format==2),"Выберите действие и платформу.");
    Request r;
    r.action=operation(f);
    r.store.target=targets[f.platform];
    std::istringstream input(f.text[Pins]);
    std::string pin;
    while (input>>pin) {
        for (auto& ch : pin) if (ch>='A' && ch<='F') ch=char(ch-'A'+'a');
        r.store.approved.push_back(pin);
    }
    ensure(!r.store.approved.empty(),"Получите у издателя SHA-256 файла layout.json отдельно от архива.");
    if (r.action!=Operation::verify) {
        const auto dir=location(f.text[Destination]);
        r.store.parent=dir.parent_path();
        r.store.folder=dir.filename();
    }
    if (needsMedium(r.action)) {
        r.medium=location(f.text[Medium]);
        if (f.format==2) r.media=Media::standalone;
        if (f.format==1) {
            r.media=Media::lite;
            r.origins.push_back({r.store.approved.front(),f.text[Origin]});
            r.verifyDeveloper=r.action==Operation::verify && f.addon;
            if (!f.text[Scratch].empty()) r.scratch=location(f.text[Scratch]);
        }
    }
    return r;
}
std::string edition(const std::string& version,bool developer) {
    return version+(developer?" с дополнением Developer":" без дополнения")+
           (version.rfind("0.0.0.",0)==0?" (тестовый пакет)":"");
}
std::string summary(const Plan& plan) {
    const auto& r=plan.request();
    const auto& p=plan.preview();
    std::ostringstream s;
    s<<title(r.action)<<"\nПлатформа   "<<r.store.target;
    if (!p.previous.empty()) s<<"\nСейчас   "<<edition(p.previous,p.previousDeveloper);
    if (!p.version.empty()) s<<"\nВыбрано   "<<edition(p.version,p.developer);
    if (!r.store.folder.empty()) s<<"\nПапка программы   "<<(r.store.parent/r.store.folder).u8string();
    if (needsMedium(r.action)) s<<"\nКомплект   "<<(r.media==Media::standalone?"Только NeuroModeler":r.media==Media::lite?"Lite":"Full")<<"   "<<r.medium.u8string();
    if (p.standalone) s<<"\nПроектировщик, консоль, штатная справка и примеры. Установка без сети.";
    if (!p.pin.empty()) s<<"\nSHA-256 файла layout.json\n"<<p.pin;
    s<<"\n\nФайлов по описанию   "<<p.files<<"   ·   "<<quantity(p.fileBytes);
    if (p.candidateBytes) s<<"\nНовая версия   "<<quantity(p.candidateBytes);
    if (p.runtimeBytes) s<<"\nОтдельная копия при первом запуске   около "<<quantity(p.runtimeBytes);
    if (r.media==Media::lite) s<<"\nЗагрузка за одну попытку   "<<quantity(p.downloadBytes)
        <<"\nИсточник   "<<p.origin<<"\nВременная папка   "<<r.scratch.u8string();
    if (r.action==Operation::remove)
        s<<"\n\n"<<(p.resumingRemoval?"Продолжаем начатое удаление. ":"")<<"Версий в списке   "<<p.versions
         <<"\nУдаляются только известные неизменённые файлы. Сохраните нужные копии проектов. "
           "Рабочие копии Launcher, личные данные и посторонние файлы останутся.";
    else if (p.runtimeBytes || p.downloadBytes)
        s<<"\n\nОставьте запас для временных архивов, служебных файлов и личных проектов.";
    if (r.action==Operation::update || r.action==Operation::developer)
        s<<"\nТекущая версия останется доступной для возврата.";
    return s.str();
}
std::string completed(const Plan& plan,const Outcome& outcome) {
    const auto op=plan.request().action;
    if (op==Operation::verify) return "Состав и контрольные суммы выбранного комплекта проверены. Установка не выполнялась.";
    if (op==Operation::check) return "Проверены файлы текущей версии "+outcome.version.version+".";
    if (op==Operation::remove)
        return "Удалено штатных файлов   "+std::to_string(outcome.removal.removed)+
          "\nСохранено изменённых файлов   "+std::to_string(outcome.removal.retained)+
          (outcome.removal.folderRemains?"\nПроверьте оставшееся содержимое папки.":"\nПапка программы удалена.")+
          "\nЛичные папки и рабочие копии Launcher остаются на диске.";
    const auto& s=plan.request().store;
    return "Доступна версия "+edition(outcome.version.version,outcome.version.developer)+".\n"+
        (s.parent/s.folder).u8string()+"\n\nХраните свои проекты и результаты в отдельной личной папке."+
        (op==Operation::install && !plan.preview().standalone?"\nДля дополнения Developer вернитесь к выбору действия и укажите тот же выпуск.":"");
}
}
std::string quantity(std::uint64_t size) {
    const auto mb=size/1048576u;
    return (mb?std::to_string(mb)+" МиБ, ":"")+std::to_string(size)+" байт";
}
const char* confirmation() { return "Сверил параметры и подтверждаю выбранное действие"; }
fs::path selectedFolder(const fs::path& picked,int action,Field which) {
    if (which==Personal) {
        std::error_code ec;
        return fs::is_regular_file(picked/".nm-user-root",ec) ? picked : picked/"NeuroModelerData";
    }
    return which==Destination && action==0 ? picked/"NeuroModeler" : picked;
}
Wizard::Wizard(const fs::path& medium) {
    form.text[Medium]=medium.u8string();
    // Presentation hint only. The installer still requires an independent pin,
    // a matching schema and an exact inventory before trusting the medium.
    std::error_code ec;
    if (!medium.empty() && fs::is_regular_file(fs::symlink_status(medium/"payload"/"designer.zip",ec))) {
        form.desktopMedium=true;
        form.format=2;
    }
}
Wizard::~Wizard() { stop_=true; if (task_.valid()) task_.wait(); }
Page Wizard::page() const {
    Page p;
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::live) {
        const auto desktop=start_->desktop();
        p.header=desktop?"Проектировщик":form.mode==2?"Чтение материалов":"Локальный практикум";
        p.note=desktop?"Для работы открывается отдельное окно.":"Браузер и расчёты автоматически не запускаются.";
        p.details=start_->status()+"\n\nЛичная папка   "+form.text[Personal];
        if (browse()) {
            p.details+="\n\n"+std::string(localUrl)+"\nОткройте этот адрес в том же профиле браузера, чтобы видеть личный журнал.";
            if (browserFailed_) p.details+="\nНе удалось вызвать браузер. Скопируйте этот адрес вручную.";
            p.next="Открыть в браузере";
        }
        if (start_->finished()) p.back="К выбору";
        else if (!desktop) p.back="Завершить сеанс";
        return p;
    }
#endif
    if (stage_==Stage::edit) {
        p.header="Настройка NeuroModeler";
        const auto action=operation(form);
        if (form.desktopMedium) p.header="Только NeuroModeler";
        const bool media=needsMedium(action);
        const bool lite=media && form.format==1;
        p.note=action==Operation::install ?
            "Выберите родительскую папку. Мастер предложит новое имя, которое можно изменить." :
            action==Operation::verify ? "Проверьте распакованный комплект отдельно от установленной программы." :
            "Укажите папку установленной программы. Закройте её окна и дождитесь завершения расчётов.";
        std::vector<std::string> operations;
        for (const auto op:ops)
            if (!form.desktopMedium || op!=Operation::developer) operations.emplace_back(title(op));
        p.fields.push_back({ActionId,"Что сделать",operations});
        if (media && !form.desktopMedium) p.fields.push_back({Format,"Комплект",formats});
        if (targets.size()>1) p.fields.push_back({Platform,"Платформа выпуска",targets});
        if (action!=Operation::verify)
            p.fields.push_back({Destination,action==Operation::install?"Новая личная папка программы":"Установка NeuroModeler",{},true});
        if (media) p.fields.push_back({Medium,"Папка с layout.json и установщиком",{},true});
        p.fields.push_back({Pins,"SHA-256 файла layout.json от издателя, отдельно от архива. Текущий комплект первым, прежние суммы ниже.",{}});
        if (lite) {
            p.fields.push_back({Origin,"Адрес Lite от издателя для первой суммы, https://…/ с завершающей чертой",{}});
            p.fields.push_back({Scratch,action==Operation::verify?"Личная папка для загрузки":"Для загрузки можно оставить пустым. Тогда используется родительская папка программы.",{},true});
            p.showAddon=action==Operation::verify;
        }
        p.next="Показать план";
    } else if (stage_==Stage::review) {
        const auto action=plan_->request().action;
        p.header="Проверьте параметры";
        p.note="Программа ещё не изменена. Сверьте выпуск и путь перед продолжением.";
        p.details=summary(*plan_);
        p.ask=plan_->preview().confirmation;
        p.next=action==Operation::remove?"Удалить":action==Operation::rollback?"Вернуть версию":
               action==Operation::update?"Обновить":action==Operation::developer?"Добавить":
               action==Operation::install?"Установить":"Проверить";
        p.back="Назад";
    } else if (busy()) {
        p.header=stage_==Stage::reading?"Составляем план":title(plan_->request().action);
        p.note="Дождитесь сообщения о результате. Отмена возможна до переключения или начала удаления.";
    } else {
        const bool done=stage_==Stage::done;
        p.header=done?"Готово":"Действие не завершено";
        p.note=done?"Результат выполнения":"Исправьте причину и заново проверьте параметры.";
        p.details=message_;
        p.next=done?"Закрыть":"К параметрам";
        if (done) p.back="Ещё действие";
#ifdef NMSDK_SETUP_LAUNCH
        if (done && activated_) {
            std::vector<std::string> startup{"Завершить работу мастера","Запустить Проектировщик"};
            if (!activated_->preview().standalone) {
                startup.emplace_back("Открыть портал для чтения");
                startup.emplace_back("Открыть портал с локальным практикумом");
            }
            p.fields.push_back({StartMode,"После проверки установки",startup});
            if (form.mode) {
                p.fields.push_back({Personal,"Личная папка данных вне установки. Выберите прежнюю папку или родительскую для новой.",{},true});
                p.note="Приложение запустится только по вашей команде. Сохраните путь к личным данным.";
                p.details+="\n\nПри первом запуске потребуется отдельная копия файлов, около "+quantity(activated_->preview().fileBytes)+".";
                if (form.mode==3) p.details+="\nВключится диспетчер папки Workspace. Расчёт требует отдельной команды.";
                if (form.mode!=1) p.details+="\nПортал откроется только на этом компьютере с адресом "+std::string(localUrl);
                p.next="Запустить";
            }
        }
#endif
    }
    return p;
}

Progress Wizard::progress() const {
    std::lock_guard<std::mutex> hold(guard_);
    return stop_?Progress{"Запрошена отмена. Ждём безопасного завершения.",-1}:progress_;
}
bool Wizard::browse() const {
#ifdef NMSDK_SETUP_LAUNCH
    return stage_==Stage::live && start_->canBrowse();
#else
    return false;
#endif
}
void Wizard::browseFailed() {
#ifdef NMSDK_SETUP_LAUNCH
    browserFailed_=true;
#endif
}
bool Wizard::closeRequested() {
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::live && !start_->desktop() && !start_->finished()) {
        start_->stop();
        return false;
    }
#endif
    return true;
}
void Wizard::back() {
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::live) {
        if (start_->finished()) {start_.reset();stage_=Stage::done;}
        else start_->stop();
        return;
    }
    activated_.reset();
    form.mode=0;
#endif
    if (busy()) return;
    stage_=Stage::edit;
    plan_.reset();
}
void Wizard::cancel() { if (busy()) stop_=true; }
bool Wizard::advance(bool confirmed) {
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::done && activated_ && form.mode) {
        try {
            browserFailed_=false;
            start_=std::make_unique<Start>(*activated_,location(form.text[Personal]),DestinationKind(form.mode));
            stage_=Stage::live;
        } catch (const Error& e) { message_=explain(e); }
        catch (...) { message_="Не удалось начать сеанс. Проверьте путь программы и личной папки."; }
        return false;
    }
#endif
    if (stage_==Stage::done) return true;
    if (stage_==Stage::failed) back();
    else if (stage_==Stage::edit || (stage_==Stage::review && (!plan_->preview().confirmation || confirmed))) start();
    return false;
}
void Wizard::start() {
    const auto approved=plan_;
    stop_=false;
    progress_={"Подготовка",-1};
    stage_=approved?Stage::working:Stage::reading;
    try {
        task_=std::async(std::launch::async,[this,approved,values=form] {
            Result r;
            Callbacks cb;
            cb.hooks.cancelled=[this]{return stop_.load();};
            cb.hooks.phase=[this](const std::string& name){
                std::lock_guard<std::mutex> hold(guard_);
                progress_={phaseText(name),-1};
            };
            cb.transfer=[this](const TransferProgress& t){
                std::lock_guard<std::mutex> hold(guard_);
                progress_={(t.phase==TransferPhase::retrying ?
                                (t.received ? "Запрос продолжения после  " : "Повторная загрузка  ") : "Получено  ")+
                    quantity(t.received)+" из "+quantity(t.total)+"   ·   попытка "+std::to_string(t.attempt),
                    t.total?int(100*t.received/t.total):-1};
            };
            try {
                if (approved) {
                    auto outcome=approved->execute(true,cb);
                    r.message=completed(*approved,outcome);
                } else {
                    r.plan=std::make_shared<Plan>(make(values),cb);
                    if (stop_) throw Error(Code::cancelled,"cancelled");
                }
                r.success=true;
            } catch (const Error& e) {
                r.message=std::string(e.what())=="choose a shorter private installation directory" ?
                    "Путь слишком длинный для Windows. Выберите более короткое имя или папку ближе к корню диска." : explain(e);
            } catch (...) {
                r.message="Не удалось обработать файлы. Проверьте права на папку, длину пути и свободное место.";
            }
            return r;
        });
    } catch (...) { stage_=Stage::failed; message_="Не удалось подготовить рабочий поток. Закройте мастер и попробуйте снова."; }
}
bool Wizard::poll() {
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::live) return start_->poll();
#endif
    if (!busy() || task_.wait_for(std::chrono::milliseconds(0))!=std::future_status::ready) return false;
    try {
        auto result=task_.get();
#ifdef NMSDK_SETUP_LAUNCH
        if (result.success && plan_ && !result.plan && plan_->request().action!=Operation::remove &&
            plan_->request().action!=Operation::verify) {
            activated_=plan_;
            form.mode=0;
            if (form.text[Personal].empty()) form.text[Personal]=(plan_->request().store.parent/"NeuroModelerData").u8string();
        }
#endif
        plan_=result.plan;
        message_=std::move(result.message);
        if (stop_ && plan_) { plan_.reset(); message_="Проверка отменена."; stage_=Stage::failed; }
        else stage_=result.success?(plan_?Stage::review:Stage::done):Stage::failed;
    } catch (...) { stage_=Stage::failed; message_="Не удалось получить результат. Проверьте установку перед повтором."; }
    return true;
}
} // namespace nm::setup::wizard
