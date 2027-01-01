#pragma once

#include "ExperimentRecord.h"
#include <QRegularExpression>

namespace NMSDK::portal {

// Both fingerprints come from the server's approved versions. The separate
// snapshotSha256 binds the actual five files and this complete descriptor.
[[nodiscard]] inline QJsonObject fig5SegmentsSource(int ns, quint64 revision,
                                                   const QString& projectSha256,
                                                   const QString& profileSha256, bool nested = false)
{
    static const QRegularExpression sha(QStringLiteral("\\A[0-9a-f]{64}\\z"));
    if ((ns != 2 && ns != 3) || !revision ||
        !sha.match(projectSha256).hasMatch() || !sha.match(profileSha256).hasMatch()) return {};
    QJsonObject source{{"ns",ns},{"revision",QString::number(revision)},{"projectSha256",projectSha256},
                       {"profileSha256",profileSha256},{"amplitude",1}};
    if (nested) source.insert("layout","nested");
    return source;
}

[[nodiscard]] inline bool validFig5Segments(const ExperimentRecord& record)
{
    const auto& in = record.initial;
    const auto& run = record.run;
    if (in.experiment != "project:variant:Fig5Segments" || !in.publication.isEmpty() ||
        !in.lesson.isEmpty() || !in.skill.isEmpty() || in.seed || run.project.projectId != 5 ||
        run.execution != Execution::Background || run.mode != ExperimentMode::Fixed || run.replayOf ||
        record.channels.size() != 1 || !record.changes.empty()) return false;
    const auto& channel = record.channels.front();
    if (channel.channelId != 1 || channel.frequencyHz != 8000 || channel.targetTicks != 3200 ||
        !channel.controls.empty()) return false;
    const auto& source = in.source;
    const auto expected = fig5SegmentsSource(source.value("ns").toInt(), run.project.revision,
        source.value("projectSha256").toString(), source.value("profileSha256").toString(),
        source.value("layout") == "nested");
    return !expected.isEmpty() && source.value("amplitude").toDouble() == 1.0 && source == expected;
}

// Only use on pinned Fig5 XML, or reverse this edit before checking its complete
// digest. IaF also has Ns, but that value must remain 1. The Type spelling in
// the live RDK serialization is toolchain-specific.
[[nodiscard]] inline bool replaceFig5SomaCount(QByteArray& xml, int from, int to)
{
    const QByteArray node = "<CSNM Class=\"NArticleNeuron\">";
    const auto begin = xml.indexOf(node);
    if (begin < 0 || xml.count(node) != 1) return false;
    const auto end = xml.indexOf("</CSNM>", begin);
    const auto field = xml.indexOf("<Ns ", begin);
    if (field < 0 || field >= end) return false;
    const auto tagEnd = xml.indexOf('>', field);
    const auto close = xml.indexOf("</Ns>", field);
    const auto expected = QByteArray::number(from);
    if (tagEnd < 0 || close >= end || close != tagEnd + 1 + expected.size() ||
        xml.mid(tagEnd + 1, expected.size()) != expected) return false;
    xml.replace(tagEnd + 1, expected.size(), QByteArray::number(to));
    return true;
}

} // namespace NMSDK::portal
