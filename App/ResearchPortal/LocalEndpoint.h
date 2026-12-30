#pragma once
#include <QString>
#ifdef Q_OS_LINUX
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <sys/un.h>
#endif

namespace NMSDK::portal {

// On Linux Qt resolves a relative local socket name beneath TMPDIR. Some
// versions refuse even a 107-byte path. Count encoded bytes, including the
// directory and separator, before listening and before connecting. Retain
// the existing names wherever possible and never leave the chosen directory.
inline QString localEndpoint(const QString& name)
{
#ifdef Q_OS_LINUX
    const auto path=QFile::encodeName(QDir::temp().filePath(name));
    if (size_t(path.size())+2>sizeof(sockaddr_un::sun_path)) {
        const auto key=QCryptographicHash::hash(name.toUtf8(),QCryptographicHash::Sha256).left(16);
        return QStringLiteral("nm-")+QString::fromLatin1(
            key.toBase64(QByteArray::Base64UrlEncoding | QByteArray::OmitTrailingEquals));
    }
#endif
    return name;
}

} // namespace NMSDK::portal
