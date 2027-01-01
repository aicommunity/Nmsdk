#include "Wizard.h"
#include "../Detail.h"
#include <algorithm>
#include <chrono>
#include <sstream>
#include <string_view>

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
const std::vector<std::string> presets{"Только NeuroModeler", "Рабочее место исследователя",
                                       "Чтение материалов", "Вычислительный узел", "Полный состав", "Свой набор"};
void ensure(bool ok,const char* why) { if (!ok) throw Error(Code::invalid,why); }
// Presentation only. Never take a pin, an origin or a platform from this file.
// Plan checks the complete medium against independently approved digests.
struct MediumHint { bool components; int format; };
MediumHint mediumHint(const fs::path& medium) {
    detail::folder(medium);
    detail::Stream input(medium/"layout.json",detail::Stream::readOnly);
    char text[32]{};
    const std::string_view header(text,input.read(text,sizeof text));
    if (header.rfind("{\"distribution\":\"standalone\",",0)==0) return {false,2};
    const bool components=header.rfind("{\"distribution\":\"components\",",0)==0;
    ensure(components || header.rfind("{\"files\":{",0)==0,"Неизвестный формат файла layout.json.");
    return {components,detail::ordinary(medium/"payload",true)?0:1};
}
bool chooseParts(Operation op) {
    return op==Operation::install || op==Operation::change || op==Operation::verify;
}
std::string names(selection::Choices set) {
    std::string result;
    for (std::size_t i=0;i<componentLabels.size();++i) if (set.test(i)) {
        if (!result.empty()) result+=", ";
        result+=componentLabels[i];
    }
    return result;
}
std::string selectionText(selection::Choices requested) {
    if (requested.none()) return "Выберите хотя бы один компонент.";
    const auto resolved=selection::resolve(requested);
    std::string text="Ваш выбор — "+names(requested)+".";
    if (resolved.automatic().any()) text+="\nМастер добавит автоматически — "+names(resolved.automatic())+".";
    if (resolved.portal) text+="\nДля выбранных разделов установится одна общая программа портала.";
    if (resolved.dispatcher) text+="\nУправление расчётами включает диспетчер.";
    return text;
}
#ifdef NMSDK_SETUP_LAUNCH
// The combo index is not a DestinationKind when some actions are unavailable.
std::vector<DestinationKind> destinations(const Preview& preview) {
    using D=DestinationKind;
    using C=selection::Component;
    if (preview.standalone) return {D::designer};
    if (preview.requested.none()) return {D::designer,D::reader,D::practice};
    const auto selected=selection::resolve(preview.requested);
    auto has=[&](C c){return selected.installed.test(static_cast<std::size_t>(c));};
    std::vector<D> result;
    if (has(C::designer)) result.push_back(D::designer);
    if (has(C::course) || has(C::publications)) result.push_back(D::reader);
    if (selected.dispatcher && (preview.hasProfiles || (has(C::designer) && has(C::examples))))
        result.push_back(D::practice);
    return result;
}
DestinationKind destination(const Preview& preview,int index) {
    const auto list=destinations(preview);
    ensure(index>0 && std::size_t(index)<=list.size(),"Выберите доступное действие.");
    return list[std::size_t(index)-1];
}
#endif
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
    return f.componentMedium && ops[index]==Operation::developer ? Operation::change : ops[index];
}
Request make(const Form& f,bool readCurrent) {
    ensure(f.platform>=0 && std::size_t(f.platform)<targets.size() &&
           std::size_t(f.format)<formats.size() && (!f.desktopMedium || f.format==2),"Выберите действие и платформу.");
    Request r;
    r.action=readCurrent ? Operation::check : operation(f);
    if (f.componentMedium && chooseParts(r.action)) {
        ensure(f.requested.any(),"Выберите хотя бы один компонент.");
        r.requested=f.requested;
    }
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
            r.verifyDeveloper=!f.componentMedium && r.action==Operation::verify && f.addon;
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
    if (p.previousRequested.any()) s<<"\nПрежний выбор — "<<names(p.previousRequested)<<".";
    if (!p.version.empty()) s<<"\nВыбрано   "<<edition(p.version,p.developer);
    if (p.requested.any()) s<<"\n"<<selectionText(p.requested);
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
    if (r.action==Operation::update || r.action==Operation::developer || r.action==Operation::change)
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
        (op==Operation::install && !plan.preview().standalone && plan.preview().requested.none()?
            "\nДля дополнения Developer вернитесь к выбору действия и укажите тот же выпуск.":"");
}
}
void Form::choosePreset(int index) {
    if (index<0 || std::size_t(index)>=presets.size()) return;
    preset=index;
    if (std::size_t(index)<selection::presets.size())
        requested=selection::preset(static_cast<selection::Preset>(index));
}
void Form::chooseComponent(std::size_t index,bool enabled) {
    requested.set(index,enabled);
    preset=int(selection::presets.size());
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
    if (medium.empty()) return;
    try {
        const auto hint=mediumHint(medium);
        form.componentMedium=hint.components;
        form.desktopMedium=hint.format==2;
        if (form.componentMedium || form.desktopMedium) form.format=hint.format;
        displayedMedium_=form.text[Medium];
    } catch (const Error&) {
        // Check, rollback and removal are available even without a medium.
    }
}
bool Wizard::refreshMedium() {
    if (form.action<0) return false;
    mediumChanged_=false;
    const auto op=operation(form);
    if (!needsMedium(op) || displayedMedium_==form.text[Medium]) return true;
    try {
        const auto hint=mediumHint(location(form.text[Medium]));
        displayedMedium_=form.text[Medium];
        const bool desktop=hint.format==2;
        const bool different=desktop!=form.desktopMedium || hint.components!=form.componentMedium;
        if (!different && form.format==hint.format) return true;
        // Standalone omits row 1. In Full and Lite this row can mean either
        // "add Developer" or "change selection". Never convert one to the other.
        if (different && (op==Operation::developer || op==Operation::change)) form.action=-1;
        else if (form.action>0) form.action+=int(form.desktopMedium)-int(desktop);
        form.componentMedium=hint.components;
        form.desktopMedium=desktop;
        form.format=hint.format;
        form.addon=false;
        mediumChanged_=true;
    } catch (const Error& e) {
        stage_=Stage::failed;
        message_="Не удалось определить тип комплекта. Проверьте путь к папке с layout.json. "+explain(e);
    } catch (...) {
        stage_=Stage::failed;
        message_="Проверьте путь к папке с layout.json на локальном диске.";
    }
    return false; // Show the new fields before collecting a request.
}
Wizard::~Wizard() { stop_=true; if (task_.valid()) task_.wait(); }
Page Wizard::page() const {
    Page p;
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::live) {
        const auto desktop=start_->desktop();
        p.header=desktop?"Проектировщик":destination(activated_->preview(),form.mode)==DestinationKind::reader?
                 "Чтение материалов":"Локальный практикум";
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
        if (form.desktopMedium) p.header="Только NeuroModeler";
        std::vector<std::string> operations;
        for (const auto op:ops) {
            if (form.desktopMedium && op==Operation::developer) continue;
            if (form.componentMedium && op==Operation::developer) operations.emplace_back(title(Operation::change));
            else if (form.componentMedium && op==Operation::install) operations.emplace_back("Установка с выбором компонентов");
            else operations.emplace_back(title(op));
        }
        p.fields.push_back({ActionId,"Что сделать",operations});
        if (form.action<0) {
            p.note="Тип комплекта изменился. Прежнее действие недоступно. Выберите другое действие.";
            p.next="Продолжить";
            p.canAdvance=false;
            return p;
        }
        const auto action=operation(form);
        const bool media=needsMedium(action);
        const bool lite=media && form.format==1;
        p.note=mediumChanged_ && media ? "Тип комплекта изменился. Сверьте его параметры и SHA-256 по данным издателя." :
            action==Operation::install ?
            "Выберите родительскую папку. Мастер предложит новое имя, которое можно изменить." :
            action==Operation::verify ? "Проверьте распакованный комплект отдельно от установленной программы." :
            "Укажите папку установленной программы. Закройте её окна и дождитесь завершения расчётов.";
        if (media && !form.desktopMedium) {
            auto options=formats;
            if (form.componentMedium) options.pop_back();
            p.fields.push_back({Format,"Комплект",options});
        }
        if (targets.size()>1) p.fields.push_back({Platform,"Платформа выпуска",targets});
        if (action!=Operation::verify)
            p.fields.push_back({Destination,action==Operation::install?"Новая личная папка программы":"Установка NeuroModeler",{},true});
        if (media) p.fields.push_back({Medium,"Папка с layout.json и установщиком",{},true});
        p.fields.push_back({Pins,"SHA-256 файла layout.json от издателя, отдельно от архива. Текущий комплект первым, прежние суммы ниже.",{}});
        if (lite) {
            p.fields.push_back({Origin,"Адрес Lite от издателя для первой суммы, https://…/ с завершающей чертой",{}});
            p.fields.push_back({Scratch,action==Operation::verify?"Личная папка для загрузки":"Для загрузки можно оставить пустым. Тогда используется родительская папка программы.",{},true});
            p.showAddon=!form.componentMedium && action==Operation::verify;
        }
        p.next=form.componentMedium && chooseParts(action)?"Выбрать состав":"Показать план";
    } else if (stage_==Stage::components) {
        const auto action=operation(form);
        p.header=action==Operation::verify?"Что проверить":action==Operation::change?"Изменение состава":"Состав установки";
        p.note="Выберите готовый набор и измените его флажками. Обязательные зависимости мастер добавит сам.";
        p.fields.push_back({PresetId,"Набор компонентов",presets});
        p.details=selectionText(form.requested);
        p.details+="\n\nПроектировщик, управление расчётами и вычислительный узел требуют консоль. "
                   "Средства разработчика требуют Проектировщик.";
        p.details+="\nДля локального практикума выберите управление расчётами. Для работы в графическом окне добавьте Проектировщик.";
        p.canAdvance=form.requested.any();
        if (action==Operation::change && form.requested==form.previous) {
            p.details+="\n\nОтмечен текущий состав. Измените выбор для продолжения.";
            p.canAdvance=false;
        }
        p.next="Показать план";
        p.back="Назад";
    } else if (stage_==Stage::review) {
        const auto action=plan_->request().action;
        p.header="Проверьте параметры";
        p.note="Программа ещё не изменена. Сверьте выпуск и путь перед продолжением.";
        p.details=summary(*plan_);
        p.ask=plan_->preview().confirmation;
        p.next=action==Operation::remove?"Удалить":action==Operation::rollback?"Вернуть версию":
               action==Operation::update?"Обновить":action==Operation::developer?"Добавить":
               action==Operation::change?"Изменить состав":action==Operation::install?"Установить":"Проверить";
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
            const auto& preview=activated_->preview();
            std::vector<std::string> startup{"Завершить работу мастера"};
            for (auto dest:destinations(preview))
                startup.emplace_back(dest==DestinationKind::designer?"Запустить Проектировщик":
                                     dest==DestinationKind::reader?"Открыть портал для чтения":
                                     "Открыть портал с локальным практикумом");
            p.fields.push_back({StartMode,"После проверки установки",startup});
            if (preview.requested.any()) p.details+="\n\n"+selectionText(preview.requested);
            if (form.mode) {
                const auto kind=destination(preview,form.mode);
                p.fields.push_back({Personal,"Личная папка данных вне установки. Выберите прежнюю папку или родительскую для новой.",{},true});
                p.note="Приложение запустится только по вашей команде. Сохраните путь к личным данным.";
                p.details+="\n\nПри первом запуске потребуется отдельная копия файлов, около "+quantity(activated_->preview().fileBytes)+".";
                if (kind==DestinationKind::practice) {
                    p.details+="\nВключится диспетчер папки Workspace. Расчёт требует отдельной команды.";
                    if (preview.hasProfiles)
                        p.details+="\nПроекты Fig5 и Iris2022 доступны независимо от установки остальных примеров.";
                }
                if (kind!=DestinationKind::designer) p.details+="\nПортал откроется только на этом компьютере с адресом "+std::string(localUrl);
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
    stage_=stage_==Stage::review && form.componentMedium && chooseParts(operation(form))?
           Stage::components:Stage::edit;
    plan_.reset();
}
void Wizard::cancel() { if (busy()) stop_=true; }
bool Wizard::advance(bool confirmed) {
#ifdef NMSDK_SETUP_LAUNCH
    if (stage_==Stage::done && activated_ && form.mode) {
        try {
            browserFailed_=false;
            start_=std::make_unique<Start>(*activated_,location(form.text[Personal]),destination(activated_->preview(),form.mode));
            stage_=Stage::live;
        } catch (const Error& e) { message_=explain(e); }
        catch (...) { message_="Не удалось начать сеанс. Проверьте путь программы и личной папки."; }
        return false;
    }
#endif
    if (stage_==Stage::done) return true;
    if (stage_==Stage::edit && !refreshMedium()) return false;
    if (stage_==Stage::failed) back();
    else if (stage_==Stage::edit && form.componentMedium && chooseParts(operation(form))) {
        if (operation(form)==Operation::change) start(true);
        else stage_=Stage::components;
    } else if (stage_==Stage::edit || (stage_==Stage::components && page().canAdvance) ||
               (stage_==Stage::review && (!plan_->preview().confirmation || confirmed))) start();
    return false;
}
void Wizard::start(bool readCurrent) {
    const auto approved=plan_;
    stop_=false;
    progress_={"Подготовка",-1};
    stage_=approved?Stage::working:Stage::reading;
    try {
        task_=std::async(std::launch::async,[this,approved,values=form,readCurrent] {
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
                    r.plan=std::make_shared<Plan>(make(values,readCurrent),cb);
                    if (readCurrent) {
                        ensure(r.plan->preview().requested.any(),"Установленный комплект не поддерживает выбор компонентов.");
                        r.current=true;
                    } else if (r.plan->request().action==Operation::change &&
                               r.plan->preview().previousRequested!=values.previous) {
                        throw Error(Code::changed,"selection changed");
                    }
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
        if (result.success && result.current && !stop_) {
            form.requested=form.previous=result.plan->preview().requested;
            form.preset=int(selection::presets.size());
            for (std::size_t i=0;i<selection::presets.size();++i)
                if (form.requested==selection::preset(static_cast<selection::Preset>(i))) form.preset=int(i);
            stage_=Stage::components;
            return true;
        }
        plan_=result.success?result.plan:nullptr;
        message_=std::move(result.message);
        if (stop_ && plan_) { plan_.reset(); message_="Проверка отменена."; stage_=Stage::failed; }
        else stage_=result.success?(plan_?Stage::review:Stage::done):Stage::failed;
    } catch (...) { stage_=Stage::failed; message_="Не удалось получить результат. Проверьте установку перед повтором."; }
    return true;
}
} // namespace nm::setup::wizard
