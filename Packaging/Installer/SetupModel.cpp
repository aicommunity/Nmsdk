#include "SetupModel.h"
#include "Detail.h"

#include <algorithm>
#include <set>
#include <utility>

namespace nm::setup::model {
using detail::require;

bool needsMedium(Operation op) {
    return op == Operation::install || op == Operation::change || op == Operation::developer ||
           op == Operation::update || op == Operation::verify;
}

const char* command(Operation op) {
    switch (op) {
    case Operation::install: return "install";
    case Operation::change: return "change";
    case Operation::developer: return "developer";
    case Operation::update: return "update";
    case Operation::rollback: return "rollback";
    case Operation::remove: return "remove";
    case Operation::check: return "check";
    case Operation::verify: return "verify";
    }
    throw Error(Code::invalid, "Неверная операция");
}

const char* title(Operation op) {
    switch (op) {
    case Operation::install: return "Установка базовой версии";
    case Operation::change: return "Изменение состава установки";
    case Operation::developer: return "Добавление средств разработчика";
    case Operation::update: return "Обновление с сохранением прежней версии";
    case Operation::rollback: return "Возврат к предыдущей версии";
    case Operation::remove: return "Удаление всех установленных версий";
    case Operation::check: return "Проверка текущей установки";
    case Operation::verify: return "Проверка комплекта поставки";
    }
    return "Неизвестная операция";
}

const char* phaseText(const std::string& phase) {
    if (phase=="inspect") return "Проверяем параметры и описание выпуска";
    if (phase=="index") return "Проверяем состав носителя и установщик";
    if (phase=="console") return "Проверяем консоль и её библиотеки";
    if (phase=="designer") return "Проверяем Проектировщик и справку";
    if (phase=="examples") return "Проверяем примеры и исходные данные";
    if (phase=="common") return "Проверяем общие файлы выпуска";
    if (phase=="portal") return "Проверяем общую веб-программу";
    if (phase=="control") return "Проверяем управление расчётами";
    if (phase=="compute") return "Проверяем вычислительный сервер";
    if (phase=="course") return "Проверяем материалы курса";
    if (phase=="publications") return "Проверяем разборы публикаций";
    if (phase=="base") return "Получаем и проверяем базовые файлы";
    if (phase=="developer") return "Получаем и проверяем дополнение разработчика";
    if (phase=="prepared") return "Сверяем подготовленные файлы";
    if (phase=="installed") return "Сверяем файлы текущей установки";
    if (phase=="before-switch") return "Повторно сверяем файлы перед переключением";
    if (phase=="before-remove") return "Проверяем перечень перед удалением";
    return "Сверяем состояние установки";
}

std::string explain(const Error& e) {
    const std::string reason = e.what();
    // Errors owned by the UI and transport use Russian text without filenames.
    if (!reason.empty() && static_cast<unsigned char>(reason.front())>=128) return reason;
    if (reason=="component medium required")
        return "Выбор отдельных компонентов требует комплекта Lite или Full с описью версии 3.";
    if (reason=="different distribution")
        return "Проверьте тип комплекта. Для отдельной установки NeuroModeler нужен её автономный архив. Добавление Developer здесь недоступно.";
    if (reason=="release not approved" || reason=="unexpected layout digest")
        return "Не совпала независимая сумма выпуска. Сверьте SHA-256 файла layout.json с данными издателя.";
    if (reason=="different installation target" || reason=="wrong Windows target" || reason=="wrong Linux target")
        return "Комплект не соответствует выбранной платформе и версии Qt.";
    if (reason=="missing package" || reason=="missing files" || reason=="setup changed")
        return "Проверьте, что полный архив распакован в отдельную папку, а файлы не изменены.";
    if (reason=="unexpected directory" || reason=="unexpected file or link")
        return "Обнаружены посторонние файлы, ссылки или каталоги. Сохраните свои данные отдельно.";
    if (reason=="private parent directory required" || reason=="choose a private user folder" ||
        reason=="system directory" || reason=="choose a single new directory in user storage")
        return "Укажите личную папку в существующем каталоге пользователя. Общие и системные папки не подходят.";
    if (reason=="directory missing or linked" || reason=="absolute local directory required" ||
        reason=="local drive required" || reason=="unsupported folder")
        return "Проверьте абсолютный путь и наличие родительской папки на локальном диске. Ссылки не допускаются.";
    if (reason=="unknown installation" || reason=="unknown activation record")
        return "Папка не распознана как установка NeuroModeler.";
    if (reason=="choose a shorter private installation directory")
        return "Путь к одному из файлов слишком длинный для Windows. Выберите более короткое имя или путь установки.";
    if (reason=="finish pending removal") return "Сначала завершите начатое удаление.";
    if (reason=="installation folder occupied")
        return "Папка уже существует. Выберите новое имя либо действие для имеющейся установки.";
    if (reason=="no previous release") return "В этой установке нет предыдущей версии.";
    switch (e.code) {
    case Code::busy: return "Закройте активные окна, остановите расчёты и дождитесь завершения другой установки.";
    case Code::cancelled: return "Операция отменена.";
    case Code::changed: return "Состав или содержимое файлов изменились. Сверьте выпуск и сохраните собственные изменения.";
    case Code::io: return "Проверьте доступ к локальным файлам, права на запись и свободное место.";
    case Code::unavailable: return "Проверьте комплект, разрешения на выпуск и доступность источника.";
    case Code::invalid: return "Неверные параметры или состав комплекта. Проверьте вариант поставки и путь.";
    }
    return "Ошибка установки.";
}

namespace {
void account(Preview& p, const detail::Layout& layout, bool developer) {
    for (const auto& pair : layout.files) {
        const auto& file = pair.second;
        if (!file.developer || developer) {
            ++p.files;
            p.fileBytes += file.size;
        }
    }
}

Source source(const Request& r, const std::string& pin, const Callbacks& callbacks) {
    if (r.media != Media::lite) return {r.medium,pin,r.media,{},r.requested};
    LiteOptions options;
    options.progress = callbacks.transfer;
    auto src = liteSource(r.store, r.medium, pin, r.origins, r.scratch, callbacks.hooks, options);
    src.requested = r.requested;
    return src;
}

fs::path slot(const Store& store, const std::string& id) {
    const auto dir = store.parent / store.folder / "versions" / id;
    detail::folder(dir);
    return dir;
}

detail::Layout loadSlot(const Store& store, const std::string& id) {
    return detail::installed(store,slot(store,id),id);
}

std::string generation(const Store& store, bool resuming) {
    const auto path = store.parent/store.folder/(resuming ? ".removing" : "current");
    return detail::hashText(detail::readText(path,32768));
}

void authorize(const Store& store) {
#ifdef _WIN32
    require(store.target == "win-x64-qt5", "В Windows выберите win-x64-qt5.");
#else
    require(store.target == "linux-x64-qt5" || store.target == "linux-x64-qt6",
            "В Linux выберите linux-x64-qt5 или linux-x64-qt6.");
#endif
    require(!store.approved.empty() && store.approved.size()<=256, "Укажите одобренные суммы выпусков.");
    std::set<std::string> seen;
    for (const auto& item : store.approved)
        require(detail::isDigest(item) && seen.insert(item).second, "Проверьте формат и отсутствие повторов SHA-256.");
}
} // namespace

Plan::Plan(Request request, const Callbacks& callbacks) : input_(std::move(request)) {
    const auto& hooks = callbacks.hooks;
    detail::phase(hooks,"inspect");
    const auto op = input_.action;
    const auto& store = input_.store;
    authorize(store);
    const bool verifying = op == Operation::verify;
    const bool lite = input_.media == Media::lite;
    require(input_.requested.none() || verifying || op==Operation::install || op==Operation::change,
            "Новый состав можно выбрать только при установке, изменении или проверке носителя.");
    require(lite || input_.media == Media::full || input_.media == Media::standalone, "Неизвестный тип поставки.");
    require(!input_.verifyDeveloper || (verifying && lite),
            "Отдельный выбор проверки дополнения доступен только для Lite.");
    require(lite || (input_.origins.empty() && input_.scratch.empty()), "Для автономного комплекта адрес загрузки не нужен.");
    require(needsMedium(op) || (!lite && input_.medium.empty()), "Для этого действия носитель не используется.");
    require(!verifying || (store.parent.empty() && store.folder.empty()),
            "Для проверки носителя не требуется путь установки.");
    auto& p = shown_;
    p.confirmation = (op != Operation::check && !verifying) || lite;
    std::vector<std::string> versions;
    detail::Layout previous;
    if (op == Operation::install) {
        detail::prepareCreate(store);
    } else if (!verifying) {
        const auto active = detail::activeVersions(store,op == Operation::remove);
        p.resumingRemoval = active.removing;
        generation_ = active.digest;
        versions = active.versions;
        p.versions = versions.size();
        if (!active.removing) {
            previous = loadSlot(store,versions.front());
            p.previous = previous.version;
            p.previousStandalone = previous.standalone;
            p.previousRequested = previous.requested;
            p.previousDeveloper = versions.front().back() == 'd';
        }
    }

    if (op == Operation::remove) {
        for (const auto& id : versions) {
            detail::cancel(hooks);
            const auto directory = store.parent / store.folder / "versions" / id;
            if (p.resumingRemoval) {
                if (!detail::existsRaw(directory)) continue;
                detail::folder(directory);
                if (!detail::existsRaw(directory/"layout.json")) continue;
            }
            account(p,loadSlot(store,id),id.back() == 'd');
        }
        return;
    }
    if (op == Operation::check || op == Operation::rollback) {
        if (op==Operation::rollback)
            require(versions.size()>1, "no previous release",Code::unavailable);
        const auto& id = versions[op==Operation::rollback ? 1 : 0];
        auto selected = loadSlot(store,id);
        require(selected.standalone==previous.standalone, "different distribution");
        p.activation = id;
        p.requested = selected.requested;
        p.hasProfiles = selected.parts.count("profiles")!=0;
        p.version = selected.version;
        p.standalone = selected.standalone;
        p.pin = selected.pin;
        p.developer = id.back() == 'd';
        account(p,selected,p.developer);
        if (op == Operation::rollback) p.runtimeBytes = p.fileBytes;
        return;
    }

    require(needsMedium(op), "Неизвестная операция.");
    detail::folder(input_.medium);
    if (lite && input_.scratch.empty()) input_.scratch = store.parent;
    if (lite) require(!input_.scratch.empty(), "Укажите личный каталог для временных архивов Lite.");
    // Compute only a lookup key. detail::medium separately checks membership in
    // Store::approved and validates the index, platform, setup and medium tree.
    p.pin = detail::hashText(detail::readText(input_.medium/"layout.json",16u*1024u*1024u));
    auto selected = detail::medium(store,source(input_,p.pin,callbacks),hooks);
    p.version = selected.version;
    p.standalone = selected.standalone;
    if (op==Operation::developer || op==Operation::update || op==Operation::change)
        require(previous.standalone == p.standalone && !(p.standalone && op==Operation::developer),
                "different distribution", Code::changed);
    if (selected.components) {
        require(op!=Operation::developer && !input_.verifyDeveloper,
                "Выберите Developer в составе установки или используйте изменение состава.");
        if (op==Operation::change)
            require(previous.components && previous.pin==p.pin && previous.requested!=input_.requested,
                    "Для изменения состава нужен тот же выпуск и другой набор компонентов.",Code::changed);
        if (verifying && !lite && input_.requested.none()) input_.requested=selection::preset(selection::Preset::complete);
        p.requested = op==Operation::update ?
            (previous.components ? previous.requested : selection::legacy(p.previousDeveloper)) : input_.requested;
        require(p.requested.any(),"Укажите набор или хотя бы один компонент установки.");
        detail::selectParts(selected,p.requested);
        p.hasProfiles = selected.parts.count("profiles")!=0;
    } else {
        require(op!=Operation::change && !previous.components, "component medium required");
    }
    if (op == Operation::developer)
        require(previous.pin == p.pin && !p.previousDeveloper,
                "Для дополнения нужна базовая установка того же выпуска без средств разработчика.",Code::changed);
    if (op == Operation::update)
        require(selected.number > previous.number, "Для обновления выберите более новую версию.", Code::changed);
    p.developer = selected.components ? selected.parts.count("developer")!=0 : verifying ? (!p.standalone && (!lite || input_.verifyDeveloper)) :
                  (op==Operation::developer || p.previousDeveloper);
    account(p,selected,p.developer);
    const auto id = detail::activationId(selected,p.developer);
    p.activation = id;
    const bool known = std::find(versions.begin(),versions.end(),id) != versions.end();
    if (!verifying) {
        p.runtimeBytes = p.fileBytes;
        if (!known) p.candidateBytes = p.fileBytes;
        if (op==Operation::install && detail::launcher(selected))
            p.candidateBytes += detail::launcher(selected)->size;
    }
    if (lite) {
        for (const auto& item : input_.origins) if (item.pin == p.pin) p.origin = item.root;
        if (selected.components) {
            for (const auto& pair : selected.parts)
                if (op!=Operation::change || (!known && !previous.parts.count(pair.first)))
                    p.downloadBytes+=pair.second.size;
        } else {
            if (op != Operation::developer || known) p.downloadBytes += selected.base.size;
            if (p.developer) p.downloadBytes += selected.developer.size;
        }
    }
}

Outcome Plan::execute(bool confirmed, const Callbacks& callbacks) const {
    const auto& store = input_.store;
    const auto op = input_.action;
    require(confirmed || !shown_.confirmation, "Подтверждение не получено.",Code::cancelled);
    auto hooks = callbacks.hooks;
    detail::cancel(hooks);
    const auto sameActivation = [&] {
        require(generation(store,shown_.resumingRemoval) == generation_ &&
                detail::existsRaw(store.parent/store.folder/".removing") == shown_.resumingRemoval,
                "Установка изменилась после просмотра. Получите новый план и подтвердите его заново.",Code::changed);
    };
    hooks.phase = [&](const std::string& stage) {
        // Called by the core under its exclusive lock, before any recovery.
        if (stage=="locked") sameActivation();
        if (callbacks.hooks.phase) callbacks.hooks.phase(stage);
    };
    Outcome done;
    if (op==Operation::remove) {
        done.removal = uninstall(store,hooks);
    } else if (op==Operation::rollback) {
        done.version = rollback(store,hooks);
    } else if (op==Operation::check) {
        Session use(store);
        sameActivation();
        detail::phase(hooks,"installed");
        done.version = use.version();
        const auto directory=done.version.program.parent_path();
        const auto layout=detail::installed(store,directory,directory.filename().string());
        detail::verifyTree(layout,done.version.program,done.version.developer,hooks);
        detail::cancel(hooks);
    } else {
        const auto src = source(input_,shown_.pin,callbacks);
        if (op == Operation::verify) {
            verifyMedium(store,src,shown_.developer,hooks);
        } else {
            const auto action = op == Operation::install ? Action::create :
                                op == Operation::change ? Action::change :
                                op == Operation::developer ? Action::addDeveloper : Action::update;
            done.version = install(store,src,action,hooks);
        }
    }
    return done;
}
} // namespace nm::setup::model
