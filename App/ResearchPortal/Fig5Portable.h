#pragma once

#include <QCryptographicHash>
#include <QJsonDocument>
#include <QJsonObject>

namespace NMSDK::portal {

// Canonical compact JSON of the five named, LF-normalized, base64-encoded
// Fig5 files. The nested layout additionally rewrites three references in project.ini.
// Independently reconstructed from the fixture in network_shared.py.
inline QString fig5FileDigest(int ns, bool nested = false)
{
    if (nested) {
        if (ns == 2) return QStringLiteral("c9f38e8f753610f26d94f91ebc3dbfc077f1657da7925a3d51e47d0d45519f62");
        if (ns == 3) return QStringLiteral("b5f10fc9d534bbbdb366b4da6bb75e73fb44700e7fd09af8a8053f3a88237619");
        return {};
    }
    if (ns == 2) return QStringLiteral("0d11e78547d488bdfdd90018edf4da903fc3224a77911a32f45fd471b6648c9f");
    if (ns == 3) return QStringLiteral("508700eb4c456c8bc7b6ee3735ffa950f84b762ff9e98316f7d462e851e30fb3");
    return {};
}

inline bool approvedFig5Files(const QJsonObject& files, int ns, bool nested = false)
{
    if (files.size() != 5 || (ns != 2 && ns != 3)) return false;
    const auto json = QJsonDocument(files).toJson(QJsonDocument::Compact);
    return QString::fromLatin1(QCryptographicHash::hash(json,QCryptographicHash::Sha256).toHex())
           == fig5FileDigest(ns,nested);
}

} // namespace NMSDK::portal
