#pragma once

#include "../../../Rdk/Core/Utilities/USupport.h"
#include <QFile>
#include <QSaveFile>
#include <QStringList>
#include <QXmlStreamReader>
#include <charconv>
#include <cmath>

namespace IntervalTuner {

// Preserve all bytes except the first column of the two interval matrices.
inline bool scaleMatrix(const QByteArray& text, int rows, int cols, double scale, QByteArray& result)
{
    if (rows <= 0 || cols <= 0 || !std::isfinite(scale) || scale <= 0)
        return false;
    const auto space = [](char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; };
    QByteArray updated;
    int pos = 0, kept = 0;
    for (int i = 0; i < rows; ++i) {
        for (int j = 0; j < cols; ++j) {
            while (pos < text.size() && space(text[pos])) ++pos;
            const int start = pos;
            while (pos < text.size() && !space(text[pos])) ++pos;
            double v{};
            if (start == pos || !RDK::ParseXmlNumber(text.mid(start, pos-start).toStdString(), v))
                return false;
            if (j != 0 || scale == 1.) continue;
            const double scaled = v * scale;
            if (!std::isfinite(scaled) || (v != 0 && scaled == 0)) return false;
            char token[64];
            const auto end = std::to_chars(token, token+sizeof(token), scaled, std::chars_format::general);
            if (end.ec != std::errc{}) return false;
            updated.append(text.constData()+kept, start-kept);
            updated.append(token, int(end.ptr-token));
            kept = pos;
        }
    }
    for (int k = pos; k < text.size(); ++k)
        if (!space(text[k])) return false;
    updated.append(text.constData()+kept, text.size()-kept);
    result = updated;
    return true;
}

inline bool scaleDocument(const QByteArray& input, double scale, QByteArray& output)
{
    // One code unit per byte keeps XML offsets valid for legacy Windows text.
    const int bom = input.startsWith("\xEF\xBB\xBF") ? 3 : 0;
    QXmlStreamReader xml(QString::fromLatin1(input.constData()+bom, input.size()-bom));
    QStringList path;
    QByteArray updated;
    int kept = 0, seen = 0, owner = 0;
    while (!xml.atEnd()) {
        xml.readNext();
        if (xml.isDTD()) return false;
        if (xml.isEndElement()) {
            if (path.size() == 4) owner = 0;
            path.removeLast();
        }
        if (!xml.isStartElement()) continue;
        path.append(xml.qualifiedName().toString());
        if (path.size() == 4 && path[0] == "SaveProperties" && path[1] == "Model" && path[2] == "Components") {
            if (path[3] == "NeuronLearner") owner = 1;
            if (path[3] == "NeuronTrainer") owner = 2;
            if (owner && xml.attributes().value("Class").toString() != "N"+path[3]) return false;
        }
        if (!owner || path.size()!=6 || path[4]!="Parameters" || path[5]!="InputPattern") continue;
        const auto attrs = xml.attributes();
        if ((seen & owner) || attrs.value("Type").toString() != QStringLiteral("MDMatrix<double>")) return false;
        const int start = int(xml.characterOffset())+bom;
        if (start <= kept || start >= input.size() || input[start-1] != '>') return false;
        const int end = input.indexOf('<', start);
        if (end < 0 || !input.mid(end,14).startsWith("</InputPattern")) return false;
        QByteArray matrix;
        if (!scaleMatrix(input.mid(start,end-start), attrs.value("Rows").toInt(),
                         attrs.value("Cols").toInt(), scale, matrix)) return false;
        updated.append(input.constData()+kept,start-kept);
        updated.append(matrix);
        kept = end;
        seen |= owner;
    }
    if (xml.hasError() || seen != 3) return false;
    updated.append(input.constData()+kept,input.size()-kept);
    output = updated;
    return true;
}

inline bool scaleFile(const QString& path, double scale)
{
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly)) return false;
    const QByteArray input = file.readAll();
    if (file.error() != QFileDevice::NoError) return false;
    file.close();
    QByteArray output;
    if (!scaleDocument(input, scale, output)) return false;
    if (input == output) return true;
    QSaveFile replacement(path);
    return replacement.open(QIODevice::WriteOnly) && replacement.write(output)==output.size()
        && replacement.commit();
}

} // namespace IntervalTuner
