#pragma once

#include <QByteArray>
#include <QString>

namespace NMSDK::portal {

struct PilotArchiveData {
    QByteArray fig5;     // Fig5 metadata plus samples[row][column]. t0 and t1 are seconds.
    QByteArray iris2022; // The approved archive JSON, including authorRecords and publishedErrors.
};

class PilotDataReader final {
public:
    // The local directory is supplied by the application, never by a browser request.
    // On failure both outputs are empty. No paths or file handles survive a successful load.
    static bool readAll(const QString &directory, PilotArchiveData &data, QString &error);
};

} // namespace NMSDK::portal
