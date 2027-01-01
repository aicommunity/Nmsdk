#include "LiteDownload.h"
#include "Detail.h"

#include <algorithm>
#include <charconv>
#include <chrono>
#include <exception>
#include <atomic>
#include <thread>
#include <string_view>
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
    require(code == 200 || code == 206, "Пакет этого выпуска недоступен на сервере", Code::unavailable);
}

// One private directory per representation, including its validated continuations.
// Unrelated items, including anything added after creation, are never traversed.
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

// Do not parse a weak, ambiguous, or non-ASCII validator into a request header.
// An unrecognised tag still allows an ordinary full download.
struct Field {
    unsigned count = 0;
    std::string value;
    void put(std::string_view item) {
        while (!item.empty() && (item.front()==' ' || item.front()=='\t')) item.remove_prefix(1);
        while (!item.empty() && (item.back()==' ' || item.back()=='\t')) item.remove_suffix(1);
        if (++count == 1) value.assign(item);
    }
    bool is(const std::string& expected) const { return count == 1 && value == expected; }
    std::string strongTag() const {
        if (count != 1 || value.size()<2 || value.size()>256 ||
            value.front()!='"' || value.back()!='"') return {};
        for (auto it=value.begin()+1; it!=value.end()-1; ++it)
            if (*it < '!' || *it > '~' || *it == '"') return {};
        return value;
    }
};

std::string lower(std::string_view text) {
    std::string value(text);
    for (auto& ch : value) if (ch>='A' && ch<='Z') ch=static_cast<char>(ch-'A'+'a');
    return value;
}

struct Headers {
    Field tag, range, size, encoding, transfer, type;
    void line(std::string_view text) {
        while (!text.empty() && (text.back()=='\r' || text.back()=='\n')) text.remove_suffix(1);
        // Only the final block supplies response metadata (e.g. after 103).
        if (text.substr(0,5) == "HTTP/") {
            *this = {};
            return;
        }
        if (text.empty()) return;
        require(text.front()!=' ' && text.front()!='\t', "Неверная строка заголовка ответа", Code::changed);
        const auto colon = text.find(':');
        if (colon == text.npos) return;
        const auto name = lower(text.substr(0, colon));
        const auto value = text.substr(colon+1);
        if (name == "etag") tag.put(value);
        else if (name == "content-range") range.put(value);
        else if (name == "content-length") size.put(value);
        else if (name == "content-encoding") encoding.put(value);
        else if (name == "transfer-encoding") transfer.put(value);
        else if (name == "content-type") type.put(value);
    }
};

// A pending representation is never looked up by file name. Keep the same
// open stream and SHA state until success, a full replacement, or cancellation.
struct Pending {
    std::unique_ptr<Spool> spool;
    detail::Hash hash;
    detail::Stream file;
    explicit Pending(const fs::path& scratch)
        : spool(std::make_unique<Spool>(scratch)), file(spool->path, detail::Stream::createNew) {
        spool->created = true;
    }
};

struct Sink {
    const Hooks& hooks;
    const LiteOptions& options;
    TransferProgress progress;
    const fs::path& scratch;
    std::unique_ptr<Pending> pending;
    std::string tag;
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
    void discard() {
        pending.reset();
        progress.received = 0;
        tag.clear();
    }
    std::vector<std::string> request() const {
        std::vector<std::string> lines{"Accept-Encoding: identity"};
        if (progress.received) {
            lines.push_back("Range: bytes=" + std::to_string(progress.received) + "-");
            lines.push_back("If-Range: " + tag);
        }
        return lines;
    }
    void headers(long code, const Headers& h) {
        status(code);
        require(!h.encoding.count || (h.encoding.count == 1 && lower(h.encoding.value) == "identity"),
                "Неожиданная кодировка архива", Code::changed);
        const auto n = progress.received, total = progress.total;
        if (code == 206) {
            require(n > 0 && n < total && !tag.empty() && h.tag.is(tag),
                    "Версия части архива не подтверждена", Code::changed);
            const auto range = "bytes " + std::to_string(n) + "-" +
                               std::to_string(total-1) + "/" + std::to_string(total);
            require(h.range.count == 1 && lower(h.range.value) == range &&
                    h.size.is(std::to_string(total-n)) && !h.transfer.count &&
                    h.type.count <= 1 && lower(h.type.value).find("multipart/") != 0,
                    "Неверный диапазон или размер части архива", Code::changed);
            return;
        }
        require(!h.range.count && (!h.size.count || (!h.transfer.count && h.size.is(std::to_string(total)))),
                "Заявленный размер пакета отличается от описания выпуска", Code::changed);
        // A 200 in response to If-Range replaces the entire representation.
        // Never append it or retain the old hash, even for an unchanged tag.
        if (n) {
            discard();
            report(TransferPhase::starting);
        }
        tag = h.tag.strongTag();
        pending = std::make_unique<Pending>(scratch);
    }
    void bytes(const void* data, std::size_t size) {
        poll();
        require(size <= progress.total - progress.received, "Сервер прислал лишние данные", Code::changed);
        pending->file.write(data, size);
        pending->hash.add(data, size);
        progress.received += size;
        if (progress.phase == TransferPhase::starting || progress.received == progress.total ||
            Clock::now() - last >= std::chrono::milliseconds(100))
            report(TransferPhase::receiving);
    }
    std::unique_ptr<Spool> validate(const std::string& sha) {
        poll();
        if (progress.received < progress.total)
            throw Interrupted{"Получена только часть пакета. Повторите загрузку"};
        require(pending && pending->hash.finish() == sha, "Контрольная сумма SHA-256 пакета отличается от описания выпуска", Code::changed);
        pending->file.sync();
        auto spool = std::move(pending->spool);
        pending.reset();
        return spool;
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
    std::wstring lines;
    for (const auto& line : sink.request()) {
        lines.append(line.begin(), line.end());
        lines += L"\r\n";
    }
    sent(WinHttpSendRequest(request.handle, lines.c_str(), DWORD(-1),
                            WINHTTP_NO_REQUEST_DATA, 0, 0, 0));
    sink.poll();
    sent(WinHttpReceiveResponse(request.handle, nullptr));
    DWORD code = 0, count = sizeof code;
    sent(WinHttpQueryHeaders(request.handle, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                              WINHTTP_HEADER_NAME_BY_INDEX, &code, &count, WINHTTP_NO_HEADER_INDEX));
    count = 0;
    require(!WinHttpQueryHeaders(request.handle, WINHTTP_QUERY_RAW_HEADERS_CRLF,
                WINHTTP_HEADER_NAME_BY_INDEX, nullptr, &count, WINHTTP_NO_HEADER_INDEX) &&
            GetLastError() == ERROR_INSUFFICIENT_BUFFER && count <= 256 * 1024,
            "Не удалось получить заголовки ответа", Code::unavailable);
    std::vector<wchar_t> raw(count / sizeof(wchar_t) + 1);
    sent(WinHttpQueryHeaders(request.handle, WINHTTP_QUERY_RAW_HEADERS_CRLF,
            WINHTTP_HEADER_NAME_BY_INDEX, raw.data(), &count, WINHTTP_NO_HEADER_INDEX));
    Headers headers;
    std::string field;
    for (const auto ch : raw) {
        if (ch == L'\n' || ch == 0) {
            headers.line(field);
            field.clear();
            if (!ch) break;
        } else {
            field += ch <= 127 ? static_cast<char>(ch) : '\x7f';
        }
    }
    sink.headers(code, headers);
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
    Headers response;
    bool checked = false;

    static std::size_t header(char* data, std::size_t size, std::size_t count, void* context) noexcept {
        auto& self = *static_cast<Callback*>(context);
        if (self.error) return 0;
        try {
            const std::string_view text(data, size*count);
            if (!self.checked) {
                if (text=="\r\n" || text=="\n") {
                    long code = 0;
                    require(curl_easy_getinfo(self.curl, CURLINFO_RESPONSE_CODE, &code) == CURLE_OK,
                            "Не удалось прочитать ответ сервера", Code::unavailable);
                    if (code >= 200) {
                        // Reject a bad range even if the body is empty or interrupted.
                        self.sink.headers(code, self.response);
                        self.checked = true;
                    }
                } else self.response.line(text);
            }
            return text.size();
        } catch (...) {
            self.error = std::current_exception();
            return 0;
        }
    }
    static std::size_t write(char* data, std::size_t size, std::size_t count, void* context) noexcept {
        auto& self = *static_cast<Callback*>(context);
        if (self.error) return 0;
        try {
            require(self.checked, "Получены данные без заголовков ответа", Code::unavailable);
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
    Callback handler{nullptr, sink, {}, {}};
    std::unique_ptr<curl_slist,decltype(&curl_slist_free_all)> lines(nullptr, curl_slist_free_all);
    std::unique_ptr<CURL,decltype(&curl_easy_cleanup)> handle(curl_easy_init(), curl_easy_cleanup);
    require(bool(handle), "Не удалось подготовить загрузку", Code::unavailable);
    const std::string url = std::string(origin.secure ? "https://" : "http://") + origin.host + ":" +
                            std::to_string(origin.port) + origin.prefix + sink.progress.key;
    handler.curl = handle.get();
    for (const auto& line : sink.request()) {
        auto* next = curl_slist_append(lines.get(), line.c_str());
        require(next != nullptr, "Не удалось подготовить заголовки запроса", Code::unavailable);
        lines.release();
        lines.reset(next);
    }
    auto set = [&](CURLoption key, auto value) {
        require(curl_easy_setopt(handle.get(), key, value) == CURLE_OK,
                "Не удалось настроить загрузку", Code::unavailable);
    };
    set(CURLOPT_URL, url.c_str());
    set(CURLOPT_HTTPHEADER, lines.get());
    set(CURLOPT_HEADERFUNCTION, &Callback::header);
    set(CURLOPT_HEADERDATA, &handler);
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
    require(handler.checked, "Не удалось прочитать ответ сервера", Code::unavailable);
}
#endif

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
        const auto layout = detail::load(store, medium / "layout.json", pin);
        const detail::Blob* part = nullptr;
        if (layout.components) {
            for (const auto& pair : layout.parts)
                if (key=="payload/"+pair.first+".zip") part=&pair.second;
        } else if (!layout.standalone) {
            if (key=="payload/base.zip") part=&layout.base;
            if (key=="payload/developer.zip") part=&layout.developer;
        }
        require(part!=nullptr, "Неизвестный пакет Lite");
        const auto& expected = *part;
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
        Sink sink{hooks, options, {key, 0, 0, size, TransferPhase::starting}, scratch, {}, {}};
        for (unsigned attempt = 1;; ++attempt) {
            detail::cancel(hooks);
            try {
                sink.progress.attempt = attempt;
                sink.deadline = Clock::now() + std::chrono::hours(1);
                sink.report(TransferPhase::starting);
                transfer(origin, sink);
                auto spool = sink.validate(sha);
                auto finished = spool->directory / fs::path(key).filename();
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
                const auto n = sink.progress.received;
                if (!n || n >= size || sink.tag.empty()) sink.discard();
                if (options.progress)
                    options.progress({key, attempt, sink.progress.received, size, TransferPhase::retrying});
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
