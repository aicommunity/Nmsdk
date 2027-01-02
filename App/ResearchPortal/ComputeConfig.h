#pragma once

#include "ComputeTransport.h"
#include <QJsonObject>

namespace NMSDK::portal::network {

struct Peer {
    Destination destination;
    QString machine;
    QString member;
    QString engine;
};

struct Service {
    Identity identity;
    QHostAddress address;
    quint16 port = 0;
    QString machine;
    QHash<QByteArray,QString> members;
};

bool clientSettings(const QString& path, Identity& identity, QHash<QString,Peer>& peers, QJsonObject& directory);
bool serverSettings(const QString& path, Service& settings);
QJsonObject projectBundle(const QString& folder);
QJsonObject inspectProfile(const QString& program, const QString& workspace);
QJsonObject inspection(const QJsonObject& query, const QJsonObject& profile, const QString& member,
                       const QString& machine, const QString& project, const QString& workspaceId);
} // namespace NMSDK::portal::network
