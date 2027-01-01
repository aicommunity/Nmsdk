#include "LiteDownload.h"
#include "Detail.h"

#include <algorithm>
#include <charconv>
#include <chrono>
#include <exception>
#include <atomic>
#include <thread>
#include <utility>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <winhttp.h>
#else
#include <curl/curl.h>
#ifdef NMSDK_LITE_TEST_CAFILE
#include <cstdlib>
#endif
#endif

namespace nm::setup {
namespace {
using detail::require;
using detail::u64;
using Clock = std::chrono::steady_clock;

struct Origin {
    std::string host, prefix;
    unsigned port = 443;
    bool secure = true;
};

Origin parse(const std::string& url) {
    // Deliberately narrow grammar, shared by both transports. No user info,
    // percent escapes, query strings, fragments, dot segments or relative URLs.
    Origin out;
    require(url.size() <= 1536 && !url.empty() && url.back() == '/', "Неверный корень канала Lite");
    std::size_t start = 8;
    if (url.compare(0, start, "https://") != 0) {
#ifdef NMSDK_LITE_LOOPBACK_TEST
        require(url.compare(0, 7, "http://") == 0, "Недопустимый протокол");
        start = 7;
        out.secure = false;
#else
        throw Error(Code::invalid, "Загрузка Lite требует HTTPS");
#endif
    }
    const auto slash = url.find('/', start);
    require(slash != url.npos && slash > start, "Не указан сервер Lite");
    out.host = url.substr(start, slash - start);
    const auto colon = out.host.find(':');
    if (colon != out.host.npos) {
        const auto* begin = out.host.data() + colon + 1;
        const auto* end = out.host.data() + out.host.size();
        auto n = std::from_chars(begin, end, out.port);
        require(n.ec == std::errc{} && n.ptr == end && *begin != '0' && out.port > 0 && out.port <= 65535,
                "Неверный номер порта");
        out.host.resize(colon);
    }
    require(!out.host.empty() && out.host.size() <= 253 && out.host.back() != '.' &&
            out.host.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-.") ==
                out.host.npos, "Неверное имя сервера Lite");
    for (std::size_t i = 0; i < out.host.size();) {
        const auto j = std::min(out.host.find('.', i), out.host.size());
        require(j > i && j - i <= 63 && out.host[i] != '-' && out.host[j-1] != '-', "Неверное имя сервера Lite");
        i = j + 1;
    }
#ifdef NMSDK_LITE_LOOPBACK_TEST
    // This test-only translation unit cannot open connections outside loopback,
    // even for HTTPS. The production library has no HTTP support.
    require(out.host == "127.0.0.1" && colon != std::string::npos, "Тест разрешён только на loopback");
#endif
    out.prefix = url.substr(slash);
    require(out.prefix.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~/") ==
            out.prefix.npos, "Недопустимый адрес канала Lite");
    for (std::size_t i = 1; i < out.prefix.size();) {
        const auto end = out.prefix.find('/', i);
        const auto segment = out.prefix.substr(i, end - i);
        require(!segment.empty() && segment != "." && segment != "..", "Недопустимая часть адреса Lite");
        i = end + 1;
    }
    return out;
}

struct Interrupted { const char* message; };

void status(long code) {
    if (code == 408 || code == 500 || code == 502 || code == 503 || code == 504)
        throw Interrupted{"Сервер временно недоступен. Повторите загрузку позднее"};
    if (code >= 300 && code < 400)
        throw Error(Code::unavailable, "Перенаправление запрещено. Проверьте утверждённый канал выпуска");
    require(code == 200, "Пакет этого выпуска недоступен на сервере", Code::unavailable);
}

struct Sink {
    const Hooks& hooks;
    const LiteOptions& options;
    TransferProgress progress;
    detail::Stream& file;
    detail::Hash hash;
    Clock::time_point deadline = Clock::now() + std::chrono::hours(1);
    Clock::time_point last{};

    void poll() const {
        detail::cancel(hooks);
        if (Clock::now() >= deadline) throw Interrupted{"Истекло время загрузки пакета"};
    }
    void report(TransferPhase phase) {
        poll();
        progress.phase = phase;
        if (options.progress) options.progress(progress);
        last = Clock::now();
        poll();
    }
    void bytes(const void* data, std::size_t size) {
        poll();
        require(size <= progress.total - progress.received, "Сервер прислал лишние данные", Code::changed);
        file.write(data, size);
        hash.add(data, size);
        progress.received += size;
        if (progress.received == size || progress.received == progress.total ||
            Clock::now() - last >= std::chrono::milliseconds(100))
            report(TransferPhase::receiving);
    }
    void validate(const std::string& sha) {
        poll();
        if (progress.received < progress.total)
            throw Interrupted{"Получена только часть пакета. Повторите загрузку"};
        require(hash.finish() == sha, "Контрольная сумма SHA-256 пакета отличается от описания выпуска", Code::changed);
        file.sync();
    }
};

#ifdef _WIN32
struct Internet {
    HINTERNET handle;
    explicit Internet(HINTERNET value) : handle(value) {
        require(handle != nullptr, "Не удалось создать запрос WinHTTP", Code::unavailable);
    }
    ~Internet() { WinHttpCloseHandle(handle); }
    Internet(const Internet&) = delete;
    Internet& operator=(const Internet&) = delete;
};
void sent(BOOL ok) {
    if (ok) return;
    switch (GetLastError()) {
    case ERROR_WINHTTP_TIMEOUT:
    case ERROR_WINHTTP_CANNOT_CONNECT:
    case ERROR_WINHTTP_CONNECTION_ERROR:
    case ERROR_WINHTTP_NAME_NOT_RESOLVED:
    case ERROR_WINHTTP_RESEND_REQUEST:
        throw Interrupted{"Соединение с сервером прервано. Проверьте сеть и повторите загрузку"};
    case ERROR_WINHTTP_SECURE_FAILURE:
        throw Error(Code::unavailable, "Не удалось подтвердить сертификат сервера Lite");
    default:
        throw Error(Code::unavailable, "WinHTTP не смог получить пакет по утверждённому адресу");
    }
}
void transfer(const Origin& origin, Sink& sink) {
    const auto resource = origin.prefix + sink.progress.key;
    const std::wstring host(origin.host.begin(), origin.host.end());
    const std::wstring path(resource.begin(), resource.end());
    Internet session(WinHttpOpen(L"NeuroModeler-Lite/1", WINHTTP_ACCESS_TYPE_NO_PROXY,
                                WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0));
    sent(WinHttpSetTimeouts(session.handle, 5000, 5000, 5000, 5000));
    Internet server(WinHttpConnect(session.handle, host.c_str(), static_cast<INTERNET_PORT>(origin.port), 0));
    Internet request(WinHttpOpenRequest(server.handle, L"GET", path.c_str(), nullptr,
        WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES,
        WINHTTP_FLAG_REFRESH | (origin.secure ? WINHTTP_FLAG_SECURE : 0)));
    DWORD disabled = WINHTTP_DISABLE_REDIRECTS | WINHTTP_DISABLE_AUTHENTICATION | WINHTTP_DISABLE_COOKIES;
    sent(WinHttpSetOption(request.handle, WINHTTP_OPTION_DISABLE_FEATURE, &disabled, sizeof disabled));
    sink.poll();
    sent(WinHttpSendRequest(request.handle, L"Accept-Encoding: identity\r\n", DWORD(-1),
                            WINHTTP_NO_REQUEST_DATA, 0, 0, 0));
    sink.poll();
    sent(WinHttpReceiveResponse(request.handle, nullptr));
    DWORD code = 0, count = sizeof code;
    sent(WinHttpQueryHeaders(request.handle, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                              WINHTTP_HEADER_NAME_BY_INDEX, &code, &count, WINHTTP_NO_HEADER_INDEX));
    status(static_cast<long>(code));
    DWORD size = 0;
    count = sizeof size;
    if (WinHttpQueryHeaders(request.handle, WINHTTP_QUERY_CONTENT_LENGTH | WINHTTP_QUERY_FLAG_NUMBER,
                             WINHTTP_HEADER_NAME_BY_INDEX, &size, &count, WINHTTP_NO_HEADER_INDEX)) {
        require(size == sink.progress.total, "Заявленный размер пакета отличается от описания выпуска", Code::changed);
    } else {
        require(GetLastError() == ERROR_WINHTTP_HEADER_NOT_FOUND, "Неверный размер ответа", Code::changed);
    }
    char data[65536];
    for (;;) {
        sink.poll();
        DWORD used = 0;
        sent(WinHttpReadData(request.handle, data, sizeof data, &used));
        if (!used) break;
        sink.bytes(data, used);
    }
}
#else
struct CurlSession {
    CurlSession() {
        require(curl_global_init(CURL_GLOBAL_DEFAULT) == CURLE_OK, "Не удалось запустить libcurl", Code::unavailable);
    }
    ~CurlSession() { curl_global_cleanup(); }
};
struct Callback {
    CURL* curl;
    Sink& sink;
    std::exception_ptr error;
    bool checked = false;

    void headers() {
        if (checked) return;
        long response = 0;
        curl_off_t size = -1;
        require(curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &response) == CURLE_OK &&
                curl_easy_getinfo(curl, CURLINFO_CONTENT_LENGTH_DOWNLOAD_T, &size) == CURLE_OK,
                "Не удалось прочитать ответ сервера", Code::unavailable);
        status(response);
        require(size < 0 || static_cast<u64>(size) == sink.progress.total,
                "Заявленный размер пакета отличается от описания выпуска", Code::changed);
        checked = true;
    }
    static std::size_t write(char* data, std::size_t size, std::size_t count, void* context) noexcept {
        auto& self = *static_cast<Callback*>(context);
        try {
            self.headers();
            self.sink.bytes(data, size * count);
            return size * count;
        } catch (...) {
            self.error = std::current_exception();
            return 0;
        }
    }
    static int tick(void* context, curl_off_t, curl_off_t, curl_off_t, curl_off_t) noexcept {
        auto& self = *static_cast<Callback*>(context);
        if (self.error) return 1;
        try {
            self.sink.poll();
            return 0;
        } catch (...) {
            self.error = std::current_exception();
            return 1;
        }
    }
};

void transfer(const Origin& origin, Sink& sink) {
    static CurlSession global;
    std::unique_ptr<CURL,decltype(&curl_easy_cleanup)> handle(curl_easy_init(), curl_easy_cleanup);
    require(bool(handle), "Не удалось подготовить загрузку", Code::unavailable);
    const std::string url = std::string(origin.secure ? "https://" : "http://") + origin.host + ":" +
                            std::to_string(origin.port) + origin.prefix + sink.progress.key;
    Callback handler{handle.get(), sink, {}, false};
    auto set = [&](CURLoption key, auto value) {
        require(curl_easy_setopt(handle.get(), key, value) == CURLE_OK,
                "Не удалось настроить загрузку", Code::unavailable);
    };
    set(CURLOPT_URL, url.c_str());
    set(CURLOPT_PROXY, "");
    set(CURLOPT_FOLLOWLOCATION, 0L);
    set(CURLOPT_SSL_VERIFYPEER, 1L);
    set(CURLOPT_SSL_VERIFYHOST, 2L);
#ifdef NMSDK_LITE_TEST_CAFILE
    // Dedicated Linux test image. Its network requests cannot leave loopback.
    require(origin.secure && origin.host == "127.0.0.1", "Only HTTPS loopback is allowed");
    if (const char* ca = std::getenv("NMSDK_TEST_ROOT_CA")) {
        const auto pem = fs::path(ca);
        require(pem.is_absolute() && detail::ordinary(pem,false), "Expected absolute local test CA file");
        set(CURLOPT_CAINFO, ca);
    }
#endif
    set(CURLOPT_NOSIGNAL, 1L);
    set(CURLOPT_CONNECTTIMEOUT, 5L);
    set(CURLOPT_LOW_SPEED_LIMIT, 1L);
    set(CURLOPT_LOW_SPEED_TIME, 5L);
    set(CURLOPT_TIMEOUT, 3600L);
    set(CURLOPT_WRITEFUNCTION, &Callback::write);
    set(CURLOPT_WRITEDATA, &handler);
    set(CURLOPT_NOPROGRESS, 0L);
    set(CURLOPT_XFERINFOFUNCTION, &Callback::tick);
    set(CURLOPT_XFERINFODATA, &handler);
    const CURLcode result = curl_easy_perform(handle.get());
    if (handler.error) std::rethrow_exception(handler.error);
    sink.poll();
    if (result == CURLE_PARTIAL_FILE || result == CURLE_RECV_ERROR || result == CURLE_OPERATION_TIMEDOUT ||
        result == CURLE_COULDNT_CONNECT || result == CURLE_COULDNT_RESOLVE_HOST || result == CURLE_GOT_NOTHING)
        throw Interrupted{"Соединение с сервером прервано. Проверьте сеть и повторите загрузку"};
    require(result != CURLE_PEER_FAILED_VERIFICATION, "Не удалось подтвердить сертификат сервера Lite", Code::unavailable);
    require(result == CURLE_OK, "Не удалось получить пакет по утверждённому адресу", Code::unavailable);
    handler.headers();
}
#endif

// An attempt owns exactly one new directory and one file. No recursive cleanup:
// unrelated items, including anything added after creation, are never traversed.
struct Spool {
    fs::path directory, path;
    bool created = false;

    explicit Spool(const fs::path& parent)
        : directory(parent / ("nm-lite-" + detail::randomName())), path(directory / "download.part") {
        detail::folder(parent);
        detail::mkdirNew(directory);
    }
    ~Spool() {
        try {
            detail::folder(directory);
            std::error_code ec;
            if (created && detail::ordinary(path, false)) fs::remove(path, ec);
            fs::remove(directory, ec);
        } catch (...) {} // Best effort, leave an inaccessible workspace alone.
    }
    Spool(const Spool&) = delete;
    Spool& operator=(const Spool&) = delete;
};

struct Download {
    Store store;
    fs::path medium, scratch;
    std::string pin;
    Origin origin;
    Hooks hooks;
    LiteOptions options;
    std::map<std::string, std::unique_ptr<Spool>> cache;
    std::atomic_flag active = ATOMIC_FLAG_INIT;

    fs::path acquire(const std::string& key, u64 size, const std::string& sha) {
        require(!active.test_and_set(), "Загрузка уже выполняется", Code::busy);
        struct Release { std::atomic_flag& flag; ~Release() { flag.clear(); } } release{active};
        detail::cancel(hooks);
        require(key == "payload/base.zip" || key == "payload/developer.zip", "Неизвестный пакет Lite");
        const auto layout = detail::load(store, medium / "layout.json", pin);
        const auto& expected = key == "payload/base.zip" ? layout.base : layout.developer;
        require(expected.size == size && expected.sha == sha, "Пакет не соответствует выбранному выпуску", Code::changed);
        auto& existing = cache[key];
        if (existing) {
            detail::folder(existing->directory);
            if (!detail::matches(existing->path, expected, hooks)) {
                existing->created = false; // no longer ours
                existing.reset();
                throw Error(Code::changed, "Временный файл изменён. Повторите загрузку");
            }
            return existing->path;
        }
        for (unsigned attempt = 1;; ++attempt) {
            detail::cancel(hooks);
            try {
                auto spool = std::make_unique<Spool>(scratch);
                {
                    detail::Stream output(spool->path, detail::Stream::createNew);
                    spool->created = true;
                    Sink sink{hooks, options, {key, attempt, 0, size, TransferPhase::starting}, output, {}};
                    sink.report(TransferPhase::starting);
                    transfer(origin, sink);
                    sink.validate(sha);
                }
                auto finished = spool->directory / (key == "payload/base.zip" ? "base.zip" : "developer.zip");
                detail::cancel(hooks);
                detail::publish(spool->path, finished, false);
                spool->path.swap(finished);
                if (options.progress) options.progress({key, attempt, size, size, TransferPhase::verified});
                detail::cancel(hooks);
                existing = std::move(spool);
                return existing->path;
            } catch (const Interrupted& error) {
                detail::cancel(hooks);
                if (attempt > options.retries) throw Error(Code::unavailable, error.message);
                if (options.progress) options.progress({key, attempt, 0, size, TransferPhase::retrying});
                for (unsigned i = 0; i < 5 * attempt; ++i) {
                    detail::cancel(hooks);
                    std::this_thread::sleep_for(std::chrono::milliseconds(50));
                }
            }
        }
    }
};

bool below(const fs::path& dir, const fs::path& tree) {
    for (auto current = dir;; current = current.parent_path()) {
        std::error_code ec;
        if (fs::equivalent(current, tree, ec) && !ec) return true;
        if (current == current.root_path()) return false;
    }
}
} // namespace

Source liteSource(const Store& store, const fs::path& medium, const std::string& pin,
                  const std::vector<LiteOrigin>& origins, const fs::path& scratchParent,
                  const Hooks& hooks, const LiteOptions& options) {
    detail::cancel(hooks);
    require(detail::isDigest(pin) && std::find(store.approved.begin(), store.approved.end(), pin) != store.approved.end(),
            "Выпуск не включён в доверенный список", Code::unavailable);
    const LiteOrigin* selected = nullptr;
    for (const auto& entry : origins) {
        if (entry.pin != pin) continue;
        require(selected == nullptr, "Для выпуска задано несколько каналов");
        selected = &entry;
    }
    require(selected, "Для выпуска нет разрешённого канала Lite", Code::unavailable);
    require(options.retries <= 2, "Допустимы не более двух повторных попыток");
    detail::folder(medium);
    detail::folder(scratchParent);
    require(!below(scratchParent, medium) && !below(scratchParent, store.parent / store.folder),
            "Для загрузки нужен отдельный временный каталог");
    auto state = std::make_shared<Download>();
    state->origin = parse(selected->root);
    state->store = store;
    state->medium = medium;
    state->scratch = scratchParent;
    state->pin = pin;
    state->hooks.cancelled = hooks.cancelled;
    state->options = options;
    return {medium, pin, Media::lite, [state](const std::string& key, u64 size, const std::string& sha) {
        return state->acquire(key, size, sha);
    }};
}
} // namespace nm::setup
