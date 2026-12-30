#include "PilotDataReader.h"

#include <QCryptographicHash>
#include <QDirIterator>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QtEndian>
#include <zlib.h>

#include <cmath>
#include <cstring>
#include <limits>

namespace NMSDK::portal {
namespace {
// This list is part of the executable. A file in the data directory cannot extend it.
// Tests compare it to Docs/ResearchPortal/PilotData.json at build time.
struct Resource {
    const char *name;
    int size;
    const char *digest;
};
constexpr Resource allowed[] = {
    {"Fig5.json", 267, "503f91e82da5d13a3af512d93aa7b77015d6a25a829276c726b01ed00204f6c9"},
    {"Fig5.dat", 61280, "e7df9ac4ae9dc050b42a0226b72cf6d489fe98877ef28bfdeae2ee68aaee928f"},
    {"Iris2022.json", 2962, "fd4f6df3e8fceaaf2bc37eb3372c5e001a8d87f0ae4a00b6d84c801e987c383e"}
};
constexpr int rows = 3200, columns = 9, rawSize = rows * columns * 8;

bool isLink(const QFileInfo &info)
{
    return info.isSymbolicLink() || info.isShortcut() || info.isJunction();
}

bool approvedDirectory(const QString &path)
{
    if (path.isEmpty() || QDir::fromNativeSeparators(path).startsWith(QStringLiteral("//")))
        return false;
    QFileInfo current(QDir(path).absolutePath());
    if (!current.isNativePath() || !current.isDir()) return false;
    while (!current.isRoot()) {
        if (isLink(current)) return false;
        const QString parent = current.absolutePath();
        if (parent == current.absoluteFilePath()) return false;
        current = QFileInfo(parent);
    }
    // Iterate once without following links, including hidden files and directories.
    QDirIterator entries(path, QDir::AllEntries | QDir::Hidden | QDir::System | QDir::NoDotAndDotDot);
    QStringList expected;
    for (const Resource &file : allowed) expected.append(QLatin1String(file.name));
    while (entries.hasNext()) {
        entries.next();
        const auto info = entries.fileInfo();
        if (isLink(info) || !info.isFile() || !expected.removeOne(info.fileName())) return false;
    }
    return expected.isEmpty();
}

QByteArray verified(const QDir &dir, const Resource &item)
{
    QFile file(dir.filePath(QLatin1String(item.name)));
    if (!file.open(QIODevice::ReadOnly) || file.size() != item.size) return {};
    const auto bytes = file.read(item.size + 1);
    if (file.error() != QFileDevice::NoError || bytes.size() != item.size
            || QCryptographicHash::hash(bytes, QCryptographicHash::Sha256).toHex() != item.digest)
        return {};
    return bytes;
}

QByteArray fig5Json(const QByteArray &meta, const QByteArray &packed)
{
    static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);
    if (packed.size() <= 4 || qFromBigEndian<quint32>(packed.constData()) != rawSize) return {};

    // qCompress stores a big-endian size followed by a zlib stream. Allocate exactly
    // the approved output size, without resizing if the stream produces more bytes.
    QByteArray raw(rawSize, Qt::Uninitialized);
    uLongf dst = rawSize;
    uLong src = static_cast<uLong>(packed.size() - 4);
    if (uncompress2(reinterpret_cast<Bytef *>(raw.data()), &dst,
                    reinterpret_cast<const Bytef *>(packed.constData() + 4), &src) != Z_OK
            || dst != rawSize || src != static_cast<uLong>(packed.size() - 4)) return {};

    auto header = QJsonDocument::fromJson(meta).object();
    if (header.value(QStringLiteral("rows")).toInt() != rows
            || header.value(QStringLiteral("columns")).toArray().size() != columns) return {};
    QJsonArray samples;
    for (int r = 0; r < rows; ++r) {
        QJsonArray row;
        for (int c = 0; c < columns; ++c) {
            const auto bits = qFromLittleEndian<quint64>(raw.constData() + 8 * (r * columns + c));
            double value;
            std::memcpy(&value, &bits, sizeof(value));
            if (!std::isfinite(value)) return {};
            row.append(value);
        }
        samples.append(row);
    }
    header.insert(QStringLiteral("samples"), samples);
    return QJsonDocument(header).toJson(QJsonDocument::Compact);
}
} // namespace

bool PilotDataReader::readAll(const QString &directory, PilotArchiveData &data, QString &error)
{
    data = {};
    error.clear();
    if (!approvedDirectory(directory)) {
        error = QStringLiteral("Unexpected pilot data directory or file type");
        return false;
    }
    const QDir root(directory);
    const auto meta = verified(root, allowed[0]);
    const auto packed = verified(root, allowed[1]);
    const auto iris = verified(root, allowed[2]);
    if (meta.isEmpty() || packed.isEmpty() || iris.isEmpty()) {
        error = QStringLiteral("Pilot data read, size or checksum failed");
        return false;
    }
    const auto fig = fig5Json(meta, packed);
    if (fig.isEmpty() || !QJsonDocument::fromJson(iris).isObject()) {
        error = QStringLiteral("Invalid pilot archive");
        return false;
    }
    data = {fig, iris};
    return true;
}
} // namespace NMSDK::portal
