#include "PortalContent.h"

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMap>
#ifdef Q_OS_WIN
#include <qt_windows.h>
#endif

namespace NMSDK::portal {
namespace {

struct Entry {
    const char* path;
    const char* type; // Empty for private fragments.
    int bytes;
    const char* digest;
};
constexpr Entry index[] = {
#include "PortalContent.inc"
};
constexpr int maxFile = 8 * 1024 * 1024;
using Files = QMap<QByteArray, QByteArray>;

QByteArray digest(const QByteArray& data)
{
    return QCryptographicHash::hash(data, QCryptographicHash::Sha256).toHex();
}

bool ordinary(const QFileInfo& item, bool directory)
{
    if (!item.exists() || item.isSymLink() || !(directory ? item.isDir() : item.isFile())) return false;
#ifdef Q_OS_WIN
    const auto flags = GetFileAttributesW(reinterpret_cast<LPCWSTR>(item.absoluteFilePath().utf16()));
    if (flags == INVALID_FILE_ATTRIBUTES || (flags & FILE_ATTRIBUTE_REPARSE_POINT)) return false;
#endif
    return true;
}

QByteArray read(const QString& path, int limit)
{
    const QFileInfo item(path);
    QFile file(path);
    if (!ordinary(item, false) || item.size() <= 0 || item.size() > limit ||
        !file.open(QIODevice::ReadOnly)) return {};
    auto bytes = file.read(limit + 1);
    if (bytes.size() != item.size() || file.error() != QFileDevice::NoError) return {};
    return bytes;
}

// Launcher authenticates the publisher layout and prepares a private Runtime.
// Bind the loaded directories to that exact choice, even if a whole directory
// has disappeared or a different, otherwise valid, group has been added.
bool selection(const QDir& platform, const QSet<QString>& parts)
{
    QDir root(QDir::cleanPath(platform.absoluteFilePath("../..")));
    const auto marker = root.filePath(".nm-runtime");
    const auto layout = root.filePath("layout.json");
    if (platform.dirName() != "Win" && platform.dirName() != "Linux" &&
        !QFileInfo::exists(marker) && !QFileInfo::exists(layout))
        return true; // CMake build tree (portal/Release, portal/Debug).
    const auto id = root.dirName().toLatin1();
    if (id.size() != 65 || read(marker, 128) != "NeuroModeler.Runtime.1\n" + id + "\n") return false;
    const auto bytes = read(layout, 16 * 1024 * 1024);
    if (bytes.isEmpty() || digest(bytes) != id.left(64)) return false;
    const auto doc = QJsonDocument::fromJson(bytes).object();
    const auto bits = doc.value("choices").toString().toLatin1();
    const auto base = doc.value("layout").toObject();
    if (doc.size() != 2 || bits.size() != 8 || bits.count('0') + bits.count('1') != 8 ||
        !bytes.startsWith("{\"choices\":\"" + bits + "\",\"layout\":{") ||
        base.value("schema") != 3 || base.value("distribution") != "components" ||
        id.back() != (bits.at(0) == '1' ? 'd' : 'b')) return false;
    // selection::Choices writes the most significant bit first.
    return parts.contains("course") == (bits.at(4) == '1') &&
           parts.contains("publications") == (bits.at(3) == '1') &&
           parts.contains("control") == (bits.at(2) == '1');
}

bool exactFiles(const QDir& base, const QString& prefix, QSet<QString>& files, QSet<QString>& folders)
{
    const QDir folder(base.filePath(prefix));
    if (!ordinary(QFileInfo(folder.absolutePath()), true) || !folder.isReadable()) return false;
    for (const auto& entry : folder.entryInfoList(QDir::AllEntries | QDir::Hidden | QDir::System | QDir::NoDotAndDotDot)) {
        const auto key = prefix.isEmpty() ? entry.fileName() : prefix + '/' + entry.fileName();
        if (folders.remove(key)) {
            if (!exactFiles(base, key, files, folders)) return false;
        } else if (!files.remove(key) || !ordinary(entry, false)) return false;
    }
    return true;
}

// The build verifies every token for each of the seven possible selections.
// Expand only approved bytes in memory. Fragment names never become URL paths.
bool expand(const Files& files, const QByteArray& input, QByteArray& output, int depth = 0)
{
    if (depth > 4) return false;
    int start = 0;
    for (;;) {
        const int match = input.indexOf("@@NM(", start);
        const int end = match < 0 ? int(input.size()) : match;
        if (output.size() + end - start > maxFile) return false;
        output.append(input.constData() + start, end - start);
        if (match < 0) return true;
        const int stop = input.indexOf(")@@", match + 5);
        if (stop < 0) return false;
        const auto name = input.mid(match + 5, stop - match - 5);
        const auto part = files.constFind(name);
        if (part != files.cend() && !expand(files, part.value(), output, depth + 1)) return false;
        start = stop + 3;
    }
}

} // namespace

bool loadContent(QHash<QByteArray, Resource>& resources, bool workspace)
{
    const QDir platform(QCoreApplication::applicationDirPath());
    const QDir content(QDir::cleanPath(platform.absoluteFilePath("../Content")));
    if (!ordinary(QFileInfo(content.absolutePath()), true)) return false;
    QSet<QString> parts{"portal"};
    for (const auto* part : {"course", "publications", "control"}) {
        if (content.exists(part)) parts.insert(part);
    }
    if (parts.size() < 2 || (workspace && !parts.contains("control")) ||
        !selection(platform, parts)) return false;

    QSet<QString> names, folders;
    for (const auto& item : index) {
        const auto key = QString::fromLatin1(item.path);
        if (!parts.contains(key.section('/', 0, 0))) continue;
        names.insert(key);
        for (int i = key.indexOf('/'); i >= 0; i = key.indexOf('/', i + 1))
            folders.insert(key.left(i));
    }
    auto expected = names;
    if (!exactFiles(content, {}, expected, folders) || !expected.isEmpty() || !folders.isEmpty()) return false;
    Files files;
    for (const auto& item : index) {
        const auto key = QString::fromLatin1(item.path);
        if (!names.contains(key)) continue;
        auto body = read(content.filePath(key), item.bytes);
        if (body.size() != item.bytes || digest(body) != item.digest) return false;
        files.insert(item.path, body);
    }
    for (const auto& item : index) {
        if (!*item.type || !files.contains(item.path)) continue;
        const QByteArray key(item.path);
        const auto route = key.mid(key.indexOf('/'));
        if (!workspace && route == "/dispatch.js") continue;
        QByteArray body;
        if (!expand(files, files.value(key), body) || body.isEmpty()) return false;
        if (route == "/index.html" && workspace) {
            if (body.count("data-dispatch=\"off\"") != 1) return false;
            body.replace("data-dispatch=\"off\"", "data-dispatch=\"on\"");
        }
        resources.insert(route, Resource{item.type, body});
    }
    return resources.contains("/index.html");
}

} // namespace NMSDK::portal
