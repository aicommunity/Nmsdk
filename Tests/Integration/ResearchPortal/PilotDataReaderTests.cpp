#include "PilotDataReader.h"

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTemporaryDir>
#include <QtEndian>

#include <cmath>
#include <cstring>
#include <iostream>
#include <stdexcept>

using NMSDK::portal::PilotArchiveData;
using NMSDK::portal::PilotDataReader;

namespace {
void require(bool ok, const char *why)
{
    if (!ok) throw std::runtime_error(why);
}

QByteArray read(const QString &path)
{
    QFile f(path);
    require(f.open(QIODevice::ReadOnly), "fixture read");
    return f.readAll();
}

void write(const QString &path, const QByteArray &bytes)
{
    QFile f(path);
    require(f.open(QIODevice::WriteOnly | QIODevice::Truncate) && f.write(bytes) == bytes.size(),
            "cannot write fixture");
}

QByteArray digest(const QByteArray &bytes)
{
    return QCryptographicHash::hash(bytes, QCryptographicHash::Sha256).toHex();
}

void negative(const QString &path, const char *reason)
{
    QString message;
    PilotArchiveData data{"old", "old"};
    require(!PilotDataReader::readAll(path, data, message), reason);
    require(data.fig5.isEmpty() && data.iris2022.isEmpty() && !message.isEmpty(),
            "failed read leaked previous data or no error was reported");
    std::cout << "rejected " << reason << '\n';
}

void checkBrowserData(const PilotArchiveData &data, const QDir &dir)
{
    auto fig = QJsonDocument::fromJson(data.fig5).object();
    const auto samples = fig.take("samples").toArray();
    require(fig == QJsonDocument::fromJson(read(dir.filePath("Fig5.json"))).object(),
            "changed Fig5 metadata");
    require(samples.size() == 3200 && fig["hz"].toInt() == 8000, "row count or frequency");
    QByteArray rebuilt;
    for (const QJsonValue sample : samples) {
        const auto row = sample.toArray();
        require(row.size() == 9, "column count");
        for (const QJsonValue field : row) {
            const double v = field.toDouble();
            require(field.isDouble() && std::isfinite(v), "invalid sample");
            quint64 bits;
            std::memcpy(&bits, &v, sizeof(bits));
            bits = qToLittleEndian(bits);
            rebuilt.append(reinterpret_cast<const char *>(&bits), sizeof(bits));
        }
    }
    require(digest(rebuilt) == "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e",
            "JSON round trip changed the 3200 x 9 matrix");
    require(data.iris2022 == read(dir.filePath("Iris2022.json")), "changed Iris2022 data");
    auto iris = QJsonDocument::fromJson(data.iris2022).object();
    const auto records = iris["authorRecords"].toArray();
    const auto errors = iris["publishedErrors"].toArray();
    require(records.size() == 14 && errors.size() == 14, "Iris stage count");
    for (int i = 0; i < 14; ++i) {
        auto record = records.at(i);
        auto bits = record["bits"].toString();
        require(bits.size() == 150 && record["D"].toArray().size() == 5
                && record["S"].toArray().size() == 5, "invalid Iris dimensions");
        int total = 0;
        for (int k = 0; k < 150; ++k)
            total += (bits.at(k) == '1') != (k >= 50 && k < 100);
        require(total == errors.at(i).toInt(), "Iris totals");
    }
    std::cout << "Fig5: 3200 x 9, " << data.fig5.size() << " JSON bytes, Iris2022: 14 x 150\n";
}
} // namespace

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    try {
        require(args.size() == 3 && !args.at(1).isEmpty() && !args.at(2).isEmpty(),
                "usage: PilotDataReaderTests DATA_DIR PilotData.json");
        const QDir input(args.at(1));
        const auto manifest = QJsonDocument::fromJson(read(args.at(2))).object();
        const auto files = manifest["files"].toObject();
        require(manifest["schema"] == 1 && manifest["scope"] == "archived-measurements"
                && files.size() == 3, "manifest scope");
        for (const auto &name : {"Fig5.json", "Fig5.dat", "Iris2022.json"})
            require(digest(read(input.filePath(name))) == files.value(name).toString().toLatin1(),
                    "manifest mismatch");
        PilotArchiveData data;
        QString error = "old";
        require(PilotDataReader::readAll(input.path(), data, error) && error.isEmpty(),
                "approved dataset rejected");
        checkBrowserData(data, input);

        QTemporaryDir tmp(QDir::current().filePath("reader-XXXXXX"));
        require(tmp.isValid(), "scratch directory");
        const QDir scratch(tmp.path());
        require(scratch.mkdir("data"), "create test data directory");
        const QDir copy(scratch.filePath("data"));
        negative(QString(), "empty path");
        negative(copy.filePath("missing"), "absent directory");
        negative(copy.path(), "empty directory");
        for (const auto &name : files.keys())
            write(copy.filePath(name), read(input.filePath(name)));
        for (const auto &name : files.keys()) {
            const auto path = copy.filePath(name);
            const auto good = read(path);
            auto bad = good;
            bad[bad.size()/2] = char(bad.at(bad.size()/2) ^ 1);
            write(path, bad);
            negative(copy.path(), "wrong checksum at same size");
            write(path, good.left(good.size() - 1));
            negative(copy.path(), "truncated file");
            write(path, good + 'x');
            negative(copy.path(), "oversized file");
            require(QFile::remove(path), "cannot remove test file");
            negative(copy.path(), "missing required file");
            write(path, good);
        }
        auto badSize = read(copy.filePath("Fig5.dat"));
        std::memset(badSize.data(), 0xff, 4);
        write(copy.filePath("Fig5.dat"), badSize);
        negative(copy.path(), "oversized decompression header");
        write(copy.filePath("Fig5.dat"), read(input.filePath("Fig5.dat")));
        for (const auto &extra : {"catalog.json", ".private"}) {
            write(copy.filePath(extra), "x");
            negative(copy.path(), "unexpected file");
            require(QFile::remove(copy.filePath(extra)), "extra cleanup");
        }
        require(copy.mkdir("extra"), "cannot add extra directory");
        negative(copy.path(), "unexpected directory");
        require(copy.rmdir("extra"), "extra directory cleanup");
        const auto link = scratch.filePath("directory.lnk");
        require(QFile::link(copy.path(), link), "create test directory link");
        negative(link, "directory link");
        require(QFile::rename(copy.filePath("Fig5.dat"), copy.filePath("scratch.dat")), "rename fixture");
        require(QFile::rename(copy.filePath("scratch.dat"), copy.filePath("fig5.dat")), "change case");
        negative(copy.path(), "wrong case");
        require(QFile::rename(copy.filePath("fig5.dat"), copy.filePath("scratch.dat")), "rename back");
        require(QFile::rename(copy.filePath("scratch.dat"), copy.filePath("Fig5.dat")), "restore case");
        require(PilotDataReader::readAll(copy.path(), data, error), "valid data after rejection");
        return 0;
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
