#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QtEndian>

#include <cmath>
#include <cstring>
#include <iostream>
#include <limits>
#include <stdexcept>

namespace {
void require(bool ok, const QString &why)
{
    if (!ok) throw std::runtime_error(why.toStdString());
}

QByteArray read(const QString &path)
{
    QFile file(path);
    const bool opened = file.open(QIODevice::ReadOnly);
    require(opened, path + ": " + file.errorString());
    require(file.size() > 0 && file.size() <= 8 * 1024 * 1024, path + ": unexpected size");
    const auto bytes = file.readAll();
    require(bytes.size() == file.size(), path + ": incomplete read");
    return bytes;
}

QJsonObject json(const QString &path)
{
    auto doc = QJsonDocument::fromJson(read(path));
    require(doc.isObject(), path + ": invalid JSON object");
    return doc.object();
}

QString sha(const QByteArray &bytes)
{
    return QString::fromLatin1(QCryptographicHash::hash(bytes, QCryptographicHash::Sha256).toHex());
}

QJsonObject project(const QJsonObject &catalog, const QString &name)
{
    QJsonObject result;
    for (const QJsonValue entry : catalog["projects"].toArray()) {
        if (entry["name"] != name) continue;
        require(result.isEmpty(), name + ": duplicate project");
        result = entry.toObject();
    }
    require(!result.isEmpty(), name + ": missing project");
    return result;
}

constexpr int rows = 3200, columns = 9, hz = 8000, rawSize = rows * columns * 8;
constexpr auto npzSha = "f259d97ce94dc76ba174f3129fc05199f1aaf2fe2e8868c5be3a12dc305612e3";

QByteArray readFig5(const QString &root)
{
    const auto lab = root + "/Bin/Configs/NeuronLab/";
    const auto info = project(json(lab + "catalog.json"), "Fig5");
    require(info["hz"] == hz && info["ticks"] == rows && info["fixed"] == rows
            && info["kind"] == "archive" && info["path"] == "Article2022/Fig5/project.ini",
            "Fig5: catalog entry");
    require(sha(read(root + "/Docs/Audit/Neuron-Models-Comparison/Reference-Neuron/Signals/Fig5.npz"))
            == npzSha, "Fig5: source NPZ checksum");
    const auto packed = read(lab + "References/Fig5.dat");
    require(packed.size() > 4 && qFromBigEndian<quint32>(packed.constData()) == rawSize,
            "Fig5: qCompress header");
    require(sha(packed) == "e7df9ac4ae9dc050b42a0226b72cf6d489fe98877ef28bfdeae2ee68aaee928f",
            "Fig5: compressed archive checksum");
    return qUncompress(packed);
}

void checkFig5(const QJsonObject &header, const QByteArray &raw)
{
    static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);
    const QJsonArray expected{"t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
                              "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"};
    require(header["kind"] == "archive" && header["version"] == 1 && header["sha"] == npzSha
            && header["hz"] == hz && header["rows"] == rows && header["columns"] == expected,
            "Fig5: metadata or channel order");
    require(raw.size() == rawSize, "Fig5: wrong number of samples");
    const auto at = [&](int row, int col) {
        const auto bits = qFromLittleEndian<quint64>(raw.constData() + 8 * (row * columns + col));
        double value;
        std::memcpy(&value, &bits, sizeof(value));
        return value;
    };
    int csnm = -1, iaf = -1;
    for (int k = 0; k < rows; ++k) {
        for (int c = 0; c < columns; ++c)
            require(std::isfinite(at(k, c)), "Fig5: nonfinite sample");
        require(std::abs(at(k, 0) - double(k) / hz) < 1e-12
                && std::abs(at(k, 1) - double(k + 1) / hz) < 1e-12, "Fig5: t0/t1 grid");
        const bool pulse = (k >= 800 && k < 808) || (k >= 2400 && k < 2408);
        require(at(k, 8) == (pulse ? 1.0 : 0.0), "Fig5: stimulus");
        // Inclusive [105, 200] ms. Select the first maximum on the end-of-tick axis.
        if (k + 1 < 840 || k + 1 > 1600) continue;
        if (csnm < 0 || at(k, 2) > at(csnm, 2)) csnm = k;
        if (iaf < 0 || at(k, 5) > at(iaf, 5)) iaf = k;
    }
    require(csnm == 913 && iaf == 924
            && std::abs(at(csnm, 2) + 0.06337811260261325) < 1e-14
            && std::abs(at(iaf, 5) + 0.06523607170802592) < 1e-14, "Fig5: recovery maxima");
    require(sha(raw) == "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e",
            "Fig5: changed trace outside checked landmarks");
}

void checkInputs(const QString &root, const QJsonArray &iris, const QJsonObject &profile,
                 const QJsonObject &run)
{
    const auto path = root + "/Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022/";
    auto input = read(path + "input_data.txt").replace("\r\n", "\n");
    require(sha(input) == profile["files"]["input_data.txt"].toString()
            && sha(QByteArray(input).replace("\n", "\r\n")) == run["inputSHA256"].toString(),
            "Iris2022: input checksum (catalog LF, recorded run CRLF)");
    const auto lines = input.trimmed().split('\n');
    require(lines.size() == 150 && iris.size() == 150, "Iris2022: input count");
    for (int i = 0; i < 150; ++i) {
        const auto fields = lines.at(i).simplified().split(' ');
        const auto pattern = iris.at(i)["pattern"].toArray();
        require(iris.at(i)["id"] == i + 1 && iris.at(i)["class"] == i / 50 + 1
                && pattern.size() == 5 && fields.size() == 5, "Iris2022: object order or dimension");
        for (int j = 0; j < 5; ++j) {
            bool ok;
            const auto v = fields.at(j).toDouble(&ok);
            require(ok && pattern.at(j).isDouble() && std::abs(v - pattern.at(j).toDouble()) < 1e-14,
                    "Iris2022: input vector");
        }
    }
}

void checkIris(const QJsonObject &profile, const QJsonObject &run)
{
    const QJsonArray table{28, 20, 13, 12, 12, 8, 10, 18, 26, 37, 43, 49, 50, 43};
    const auto author = profile["recorded"].toArray();
    const auto stages = run["stages"].toArray();
    require(profile["protocol"] == 4 && profile["compatibility"] == 2 && profile["fromUnit"] == true
            && profile["target"] == "51" && profile["additional"] == "61"
            && profile["path"] == "StructuralTraining/Catalog/Profiles/Iris2022/project.ini"
            && run["profile"] == "Iris2022", "Iris2022: protocol");
    require(profile["stages"] == 14 && author.size() == 14 && stages.size() == 14,
            "Iris2022: stage count");
    bool paper = false;
    for (const QJsonValue ref : profile["references"].toArray()) {
        if (ref["kind"] != "paper") continue;
        for (const QJsonValue value : ref["values"].toArray())
            if (value["key"] == "series") paper = value["value"] == table;
    }
    require(paper, "Iris2022: table 1");
    QByteArray canonical;
    for (int i = 0; i < 14; ++i) {
        const auto src = author.at(i), obs = stages.at(i);
        const auto label = QString("Iris2022 stage %1: ").arg(i + 1);
        require(obs["stage"] == i + 1, label + "order");
        for (const auto key : {"D", "S"}) {
            auto values = src[key].toArray();
            require(values.size() == 5 && obs[key] == values, label + "structure");
            for (int j = 0; j < 5; ++j) {
                require(values.at(j).toInt() > 0, label + "invalid structure");
                if (j) canonical += ',';
                canonical += QByteArray::number(values.at(j).toInt());
            }
            canonical += '|';
        }
        const auto bits = obs["bits"].toString().toLatin1();
        require(bits.size() == 150 && obs["bits"] == src["bits"], label + "individual responses");
        canonical += bits + '\n';
        int fp = 0, fn = 0;
        for (int j = 0; j < 150; ++j) {
            require(bits[j] == '0' || bits[j] == '1', label + "nonbinary response");
            const bool positive = (j >= 50 && j < 100);
            fp += !positive && bits[j] == '1';
            fn += positive && bits[j] == '0';
        }
        require(obs["fp"] == fp && obs["fn"] == fn && table.at(i) == fp + fn, label + "errors");
        require(bits[50] == (i < 8 ? '1' : '0') && bits[60] == (i >= 5 ? '1' : '0'),
                label + "response to objects 51 and 61");
    }
    require(sha(canonical) == "79d93a191938afe9701306d75a9bb81fcd8c520249f149037dd83c675d310b31",
            "Iris2022: changed author protocol");
}

template<class Check>
void reject(const char *reason, Check check)
{
    try { check(); }
    catch (const std::runtime_error &error) {
        if (QString::fromUtf8(error.what()).endsWith(reason)) {
            std::cout << "Rejected: " << error.what() << '\n';
            return;
        }
        throw;
    }
    throw std::runtime_error(std::string("Mutation accepted: ") + reason);
}

void mutations(QJsonObject header, const QByteArray &raw, QJsonObject profile, QJsonObject run)
{
    auto changed = raw;
    auto cols = header["columns"].toArray();
    cols[2] = "CSNM.Output[1]";
    auto badHeader = header;
    badHeader["columns"] = cols;
    reject("channel order", [&] { checkFig5(badHeader, raw); });
    reject("number of samples", [&] { checkFig5(header, raw.left(raw.size() - 8)); });
    auto zero = [&](int row, int col) {
        std::memset(changed.data() + 8 * (row * columns + col), 0, 8);
    };
    zero(800, 1);
    reject("t0/t1 grid", [&] { checkFig5(header, changed); });
    changed = raw;
    zero(2400, 8);
    reject("stimulus", [&] { checkFig5(header, changed); });
    changed = raw;
    zero(900, 2);
    reject("maxima", [&] { checkFig5(header, changed); });
    changed = raw;
    zero(3100, 2);
    reject("landmarks", [&] { checkFig5(header, changed); });

    auto stages = run["stages"].toArray();
    const auto altered = [&](const char *key, QJsonValue value) {
        auto copy = run;
        auto stageCopies = stages;
        auto last = stageCopies.last().toObject();
        last[key] = value;
        stageCopies[13] = last;
        copy["stages"] = stageCopies;
        return copy;
    };
    reject("structure", [&] { checkIris(profile, altered("S", QJsonArray{28, 32, 24, 26, 1})); });
    reject("errors", [&] { checkIris(profile, altered("fn", 14)); });
    auto bits = stages.last()["bits"].toString();
    require(bits[61] != bits[95], "Iris2022: swap would be ineffective");
    const auto other = bits.at(61);
    bits[61] = bits.at(95);
    bits[95] = other;
    auto swapped = altered("bits", bits);
    reject("individual responses", [&] { checkIris(profile, swapped); });
    auto author = profile["recorded"].toArray();
    auto last = author.last().toObject();
    last["bits"] = bits;
    author[13] = last;
    profile["recorded"] = author;
    reject("changed author protocol", [&] { checkIris(profile, swapped); });
    stages.removeLast();
    run["stages"] = stages;
    reject("stage count", [&] { checkIris(profile, run); });
}
} // namespace

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    const auto args = app.arguments();
    if (args.size() != 2 && !(args.size() == 3 && args[2] == "--self-test")) {
        std::cerr << "Usage: NeuroModelerArchiveCheck NMSDK_SOURCE_ROOT [--self-test]\n";
        return 2;
    }
    try {
        const auto root = QDir(args.at(1)).absolutePath();
        auto header = json(root + "/Bin/Configs/NeuronLab/References/Fig5.json");
        auto raw = readFig5(root);
        checkFig5(header, raw);
        std::cout << "Fig5 OK: 3200 rows, t1 peaks 114.250 / 115.625 ms; delta 1.375 ms\n";
        auto catalog = json(root + "/Bin/Configs/StructuralTraining/Catalog/catalog.json");
        auto profile = project(catalog, "Iris2022");
        auto run = json(root + "/Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json");
        checkInputs(root, catalog["iris"].toArray(), profile, run);
        checkIris(profile, run);
        std::cout << "Iris2022 OK: 14 totals, 140 structure values and 2100 responses\n";
        if (args.size() == 3) mutations(header, raw, profile, run);
        return 0;
    } catch (const std::exception &error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
