#include "Detail.h"

#include <algorithm>
#include <limits>
#include <system_error>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <openssl/evp.h>
#include <openssl/rand.h>
#endif

namespace nm::setup::detail {
namespace {
std::string hex(const unsigned char* data, std::size_t n) {
    constexpr char digits[] = "0123456789abcdef";
    std::string result;
    result.reserve(2*n);
    for (std::size_t i = 0; i != n; ++i) {
        result.push_back(digits[data[i] >> 4]);
        result.push_back(digits[data[i] & 15]);
    }
    return result;
}
}

struct Hash::Impl {
#ifdef _WIN32
    BCRYPT_ALG_HANDLE alg = nullptr;
    BCRYPT_HASH_HANDLE ctx = nullptr;
    ~Impl() {
        if (ctx) BCryptDestroyHash(ctx);
        if (alg) BCryptCloseAlgorithmProvider(alg, 0);
    }
#else
    EVP_MD_CTX* ctx = EVP_MD_CTX_new();
    ~Impl() { EVP_MD_CTX_free(ctx); }
#endif
};
Hash::Hash() : data_(std::make_unique<Impl>()) {
#ifdef _WIN32
    require(BCryptOpenAlgorithmProvider(&data_->alg, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >= 0 &&
            BCryptCreateHash(data_->alg, &data_->ctx, nullptr, 0, nullptr, 0, 0) >= 0, "SHA-256 unavailable", Code::io);
#else
    require(data_->ctx && EVP_DigestInit_ex(data_->ctx, EVP_sha256(), nullptr) == 1, "SHA-256 unavailable", Code::io);
#endif
}
Hash::~Hash() = default;
void Hash::add(const void* ptr, std::size_t n) {
#ifdef _WIN32
    require(n <= MAXDWORD && BCryptHashData(data_->ctx, (PUCHAR)ptr, static_cast<ULONG>(n), 0) >= 0, "hash input", Code::io);
#else
    require(EVP_DigestUpdate(data_->ctx, ptr, n) == 1, "hash input", Code::io);
#endif
}
std::string Hash::finish() {
    unsigned char value[32]{};
#ifdef _WIN32
    require(BCryptFinishHash(data_->ctx, value, 32, 0) >= 0, "hash finish", Code::io);
#else
    unsigned n = 0;
    require(EVP_DigestFinal_ex(data_->ctx, value, &n) == 1 && n == 32, "hash finish", Code::io);
#endif
    return hex(value, 32);
}
std::string hashText(const std::string& bytes) {
    Hash hash;
    hash.add(bytes.data(), bytes.size());
    return hash.finish();
}
std::string randomName() {
    unsigned char bytes[16]{};
#ifdef _WIN32
    require(BCryptGenRandom(nullptr, bytes, 16, BCRYPT_USE_SYSTEM_PREFERRED_RNG) >= 0, "temporary name", Code::io);
#else
    require(RAND_bytes(bytes, 16) == 1, "temporary name", Code::io);
#endif
    return ".prepare-" + hex(bytes, 16);
}

struct Stream::Impl {
#ifdef _WIN32
    HANDLE fd = INVALID_HANDLE_VALUE;
    ~Impl() { if (fd != INVALID_HANDLE_VALUE) CloseHandle(fd); }
#else
    int fd = -1;
    ~Impl() { if (fd >= 0) close(fd); }
#endif
};
Stream::Stream(const fs::path& path, Mode mode) : file_(std::make_unique<Impl>()) {
    const bool create = mode == createNew;
    const bool lock = mode == shared || mode == exclusive;
#ifdef _WIN32
    auto& fd = file_->fd;
    fd = CreateFileW(path.c_str(), create ? GENERIC_WRITE : GENERIC_READ,
                     lock ? FILE_SHARE_READ | FILE_SHARE_WRITE : (create ? 0 : FILE_SHARE_READ),
                     nullptr, create ? CREATE_NEW : OPEN_EXISTING,
                     FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT, nullptr);
    require(fd != INVALID_HANDLE_VALUE, "cannot open local file", Code::io);
    BY_HANDLE_FILE_INFORMATION info{};
    require(GetFileType(fd) == FILE_TYPE_DISK && GetFileInformationByHandle(fd, &info) &&
            info.nNumberOfLinks == 1 && !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)),
            "expected one regular file");
    if (lock) {
        OVERLAPPED range{};
        range.Offset = 65536; // beyond the 16 KiB metadata read, including the final EOF read on Windows
        require(LockFileEx(fd, LOCKFILE_FAIL_IMMEDIATELY | (mode == exclusive ? LOCKFILE_EXCLUSIVE_LOCK : 0),
                           0, 1, 0, &range) != 0, "application or installer active", Code::busy);
    }
#else
    const int flags = O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK | (create ? O_CREAT|O_EXCL|O_WRONLY : O_RDONLY);
    auto& fd = file_->fd;
    fd = open(path.c_str(), flags, 0600);
    require(fd >= 0, "cannot open local file", Code::io);
    struct stat status{};
    require(fstat(fd, &status) == 0 && S_ISREG(status.st_mode) && status.st_nlink == 1, "expected one regular file");
    if (lock) require(flock(fd, LOCK_NB | (mode == exclusive ? LOCK_EX : LOCK_SH)) == 0,
                      "application or installer active", Code::busy);
#endif
}
Stream::~Stream() = default;
std::size_t Stream::read(void* data, std::size_t n) {
#ifdef _WIN32
    DWORD done = 0;
    require(n <= MAXDWORD && ReadFile(file_->fd, data, static_cast<DWORD>(n), &done, nullptr), "read failure", Code::io);
#else
    ssize_t done;
    do { done = ::read(file_->fd, data, n); } while (done < 0 && errno == EINTR);
    require(done >= 0, "read failure", Code::io);
#endif
    return static_cast<std::size_t>(done);
}
void Stream::write(const void* data, std::size_t n) {
    auto p = static_cast<const char*>(data);
    while (n) {
#ifdef _WIN32
        DWORD done = 0;
        require(n <= MAXDWORD && WriteFile(file_->fd, p, static_cast<DWORD>(n), &done, nullptr) && done > 0,
                "write failure", Code::io);
#else
        ssize_t done;
        do { done = ::write(file_->fd, p, n); } while (done < 0 && errno == EINTR);
        require(done > 0, "write failure", Code::io);
#endif
        p += done;
        n -= static_cast<std::size_t>(done);
    }
}
void Stream::sync(bool executable) {
#ifdef _WIN32
    (void)executable;
    require(FlushFileBuffers(file_->fd) != 0, "cannot flush file", Code::io);
#else
    require(fchmod(file_->fd, executable ? 0700 : 0600) == 0 && fsync(file_->fd) == 0, "cannot flush file", Code::io);
#endif
}

bool existsRaw(const fs::path& path) {
    std::error_code ec;
    auto status = fs::symlink_status(path, ec);
    require(!ec || ec == std::errc::no_such_file_or_directory, "cannot examine path", Code::io);
    return status.type() != fs::file_type::not_found;
}
bool ordinary(const fs::path& path, bool directory) {
    std::error_code ec;
    auto status = fs::symlink_status(path, ec);
    if (ec || status.type() != (directory ? fs::file_type::directory : fs::file_type::regular)) return false;
#ifdef _WIN32
    const DWORD attrs = GetFileAttributesW(path.c_str());
    if (attrs == INVALID_FILE_ATTRIBUTES || (attrs & FILE_ATTRIBUTE_REPARSE_POINT)) return false;
#endif
    return directory || (fs::hard_link_count(path, ec) == 1 && !ec);
}
void folder(const fs::path& path) {
    require(path.is_absolute() && path.lexically_normal() == path, "absolute local directory required");
#ifdef _WIN32
    require(path.root_name().native().size() == 2 && path.root_name().native()[1] == L':' &&
            GetDriveTypeW(path.root_path().c_str()) == DRIVE_FIXED, "local drive required");
#endif
    auto parent = path.root_path();
    for (const auto& step : path.relative_path()) {
        require(step != "." && step != "..", "bad directory segment");
        parent /= step;
        require(ordinary(parent, true), "directory missing or linked");
    }
}
void mkdirNew(const fs::path& path) {
#ifdef _WIN32
    require(CreateDirectoryW(path.c_str(), nullptr) != 0, "directory occupied", Code::changed);
#else
    require(mkdir(path.c_str(), 0700) == 0, "directory occupied", Code::changed);
#endif
}
void publish(const fs::path& from, const fs::path& to, bool replace) {
#ifdef _WIN32
    require(MoveFileExW(from.c_str(), to.c_str(), MOVEFILE_WRITE_THROUGH | (replace ? MOVEFILE_REPLACE_EXISTING : 0)),
            "atomic activation failed", Code::io);
#else
    int rc = replace ? ::rename(from.c_str(), to.c_str()) :
        static_cast<int>(syscall(SYS_renameat2, AT_FDCWD, from.c_str(), AT_FDCWD, to.c_str(), 1 /* RENAME_NOREPLACE */));
    require(rc == 0, "atomic activation failed", Code::io);
    // The visible commit has happened. A failed directory sync cannot make it disappear in this process.
    int d = open(to.parent_path().c_str(), O_DIRECTORY | O_RDONLY | O_CLOEXEC);
    if (d >= 0) { (void)fsync(d); close(d); }
#endif
}
std::string readText(const fs::path& path, std::size_t limit) {
    Stream input(path, Stream::readOnly);
    std::string bytes;
    char data[16384];
    while (const auto n = input.read(data, sizeof data)) {
        require(bytes.size() + n <= limit, "metadata too large");
        bytes.append(data, n);
    }
    return bytes;
}
void writeNew(const fs::path& path, const std::string& bytes) {
    Stream file(path, Stream::createNew);
    file.write(bytes.data(), bytes.size());
    file.sync();
}
bool matches(const fs::path& path, const Blob& expected, const Hooks& hooks) {
    if (!ordinary(path, false)) return false;
    Stream input(path, Stream::readOnly);
    Hash hash;
    char data[65536];
    u64 size = 0;
    while (const auto n = input.read(data, sizeof data)) {
        cancel(hooks);
        size += n;
        if (size > expected.size) return false;
        hash.add(data, n);
    }
    return size == expected.size && hash.finish() == expected.sha;
}
bool matchesFile(const fs::path& path, const FileInfo& expected, const Hooks& hooks) {
#ifndef _WIN32
    std::error_code ec;
    const auto perms = fs::symlink_status(path, ec).permissions();
    if (ec || perms != (expected.executable ? fs::perms::owner_all :
                         fs::perms::owner_read | fs::perms::owner_write)) return false;
#endif
    return matches(path, expected, hooks);
}
}
