#pragma once

#include "ComputeProtocol.h"
#include "RunFiles.h"
#include <QFile>
#include <QJsonDocument>
#include <QMap>
#include <QRegularExpression>
#include <cmath>

namespace NMSDK::portal::course {
// Version 1 accepts exactly the model supplied with the course. The digest
// binds file names to SHA-256 over LF bytes. A new fixture requires review.
inline const QString projectId = QStringLiteral("603b8802cb35363f408d7bd70b36b35981555df5f83bb7eca3a47c618d393616");

inline QMap<QString,QByteArray> example()
{
    QMap<QString,QByteArray> data;
    QJsonObject hashes;
    for (const auto* name : {"project.ini", "Interface.xml", "Model_00.xml", "Parameters_00.xml", "README.md"}) {
        QFile resource(":/course13/" + QString::fromLatin1(name));
        if (!resource.open(QIODevice::ReadOnly)) return {};
        const auto bytes = resource.readAll().replace("\r\n","\n");
        data.insert(name, bytes);
        hashes.insert(name, digest(bytes));
    }
    return digest(compact(hashes)) == projectId ? data : QMap<QString,QByteArray>{};
}

inline QJsonObject request(const QString& command, const QString& machine, const QString& member,
                           const QString& engine, bool status = false)
{
    return {{"version",1}, {"command",command}, {"machine",machine}, {"member",member},
            {"engineSha256",engine}, {"projectSha256",projectId}, {"hz",1000}, {"ticks",24},
            {"action",status ? "coursePulseStatus" : "coursePulse"},
            {"parameters",QJsonObject{{"StartTick",2},{"WidthTicks",3},{"PeriodTicks",8},{"Amplitude",.75}}}};
}

inline QString validate(const QJsonObject& input, const QString& machine, const QString& member, const QString& engine)
{
    if (input.value("version") != 1) return "unsupported_version";
    if (!network::validNumber(machine) || !network::validNumber(member) || !network::sha256(engine))
        return "invalid_request";
    const auto command = input.value("command").toString();
    if (!designer::validUuid(command)) return "invalid_request";
    if (input.value("machine") != machine || input.value("member") != member) return "wrong_recipient";
    if (input.value("engineSha256") != engine) return "engine_changed";
    if (input.value("projectSha256") != projectId) return "project_changed";
    if (input != request(command,machine,member,engine,input.value("action")=="coursePulseStatus"))
        return "invalid_request";
    return {};
}

inline QJsonObject refusal(const QString& command, const QString& error)
{
    QJsonObject result{{"version",1},{"command",command},{"ok",false},{"error",error}};
    if (error=="missing_component") result.insert("missing","NCoursePulse");
    return result;
}

inline bool validRefusal(const QJsonObject& response, const QString& command)
{
    static const QSet<QString> codes{"unsupported_version","invalid_request","wrong_recipient","engine_changed",
        "project_changed","unknown_command","command_conflict","busy","outcome_unknown","storage_failed",
        "missing_component","preflight_failed","calculation_failed","console_timeout","invalid_trace"};
    const auto error = response.value("error").toString();
    return codes.contains(error) && response == refusal(command,error);
}

// The GUI and console export time in seconds. Use integer microseconds for
// the wire format only after checking each measured time on the original grid.
inline QJsonArray parse(const QByteArray& trace)
{
    QJsonArray samples;
    for (const auto& row : trace.split('\n')) {
        const auto line = row.simplified();
        if (line.isEmpty()) continue;
        const auto fields = line.split(' ');
        const int tick = samples.size();
        if (tick >= 24 || fields.size()!=3) return {};
        bool indexOk=false, timeOk=false, levelOk=false;
        const int index = fields[0].toInt(&indexOk);
        const auto time = QByteArray(fields[1]).replace(',','.').toDouble(&timeOk);
        const auto level = QByteArray(fields[2]).replace(',','.').toDouble(&levelOk);
        const bool high = tick>=2 && (tick-2)%8<3;
        if (!indexOk || index!=tick || !timeOk || !std::isfinite(time) ||
            std::abs(time-double(tick)/1000.)>1e-12 || !levelOk || level!=(high ? .75 : 0.)) return {};
        samples.append(QJsonArray{index, int(std::llround(time*1000000.)), level});
    }
    return samples.size()==24 ? samples : QJsonArray{};
}

inline QString traceHash(const QJsonArray& rows)
{
    return digest(QJsonDocument(rows).toJson(QJsonDocument::Compact));
}

inline QJsonObject success(const QJsonObject& original, const QJsonArray& samples,
                           const QString& platform, const QString& qt)
{
    auto result = original;
    result.insert("ok",true);
    result.insert("platform",platform);
    result.insert("qt",qt);
    result.insert("samples",samples);
    result.insert("traceSha256",traceHash(samples));
    return result;
}

inline bool validResponse(const QJsonObject& input, const QJsonObject& response)
{
    if (!validate(input,input.value("machine").toString(),input.value("member").toString(),
                  input.value("engineSha256").toString()).isEmpty()) return false;
    if (validRefusal(response,input.value("command").toString())) return true;
    const auto platform = response.value("platform").toString();
    const auto qt = response.value("qt").toString();
    static const QRegularExpression supported("\\A(?:5\\.15|6\\.[0-9]{1,2})\\.[0-9]{1,3}\\z");
    if ((platform!="Windows" && platform!="Linux") || !supported.match(qt).hasMatch()) return false;
    auto original = input;
    original.insert("action","coursePulse");
    QJsonArray expected;
    // Independent edge table, no modulo and no dependence on the server hash.
    for (int tick=0; tick<24; ++tick) {
        const bool high = (tick>=2 && tick<5) || (tick>=10 && tick<13) || (tick>=18 && tick<21);
        expected.append(QJsonArray{tick,1000*tick,high ? .75 : 0.});
    }
    return response == success(original,expected,platform,qt);
}
} // namespace NMSDK::portal::course
