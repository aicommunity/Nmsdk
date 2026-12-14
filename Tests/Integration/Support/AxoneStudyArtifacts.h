#pragma once
#include <QByteArray>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <memory>
#include "AxoneFramedArtifact.h"

namespace NmsdkTests {
// Keep every actual sample while bounding resident memory to one window.
// qCompress stores a four-byte big-endian uncompressed length followed by a
// standard zlib stream. A reader verifies BOTH stored and uncompressed hashes.
// No lossy reduction, omitted epochs, data-dependent thinning or Git outputs.
class AxoneStudyArtifacts {
    QString directory;
    QJsonArray records;
    static void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
    static QString Sha(const QByteArray& raw){return QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());}
public:
    explicit AxoneStudyArtifacts(const std::string& scope){
        const auto root=std::getenv("TIMELEARNER_EXECUTION_OUTPUT");Need(root && *root,"axone_study_requires_external_output");
        Need(!scope.empty() && scope.find("..") == std::string::npos && scope.front()!='/' && scope.find('\\')==std::string::npos,
            "axone_study_invalid_scope");
        directory=QDir(QString::fromLocal8Bit(root)).filePath(QString::fromStdString(scope));
        Need(!QDir(directory).exists() && QDir().mkpath(directory),"axone_study_fresh_output_required");
    }
    QJsonObject Write(const std::string& name,const QByteArray& raw,bool compressed=true){
        Need(!name.empty() && name.find('/')==std::string::npos && name.find('\\')==std::string::npos &&
            name.find("..") == std::string::npos && raw.size()<=512*1024*1024,"axone_study_artifact_bounds");
        const QString fileName=QString::fromStdString(name)+(compressed?".zlib":"");
        const auto stored=compressed?qCompress(raw,6):raw;Need(!compressed || stored.size()>4,"axone_study_compression_failed");
        QFile file(QDir(directory).filePath(fileName));
        Need(file.open(QIODevice::WriteOnly|QIODevice::NewOnly) && file.write(stored)==stored.size() && file.flush(),"axone_study_artifact_write");
        QJsonObject record{{"path",fileName},{"stored_bytes",double(stored.size())},{"stored_sha256",Sha(stored)},
            {"raw_bytes",double(raw.size())},{"raw_sha256",Sha(raw)},
            {"encoding",compressed?"qt-qcompress-zlib-v1":"identity"}};records.append(record);return record;
    }
    QJsonObject Json(const std::string& name,const QJsonObject& value,bool compressed=true){return Write(name,QJsonDocument(value).toJson(),compressed);}
    std::unique_ptr<AxoneFramedArtifact> BeginFramed(const std::string& name,std::uint64_t maximumRawBytes){
        return std::make_unique<AxoneFramedArtifact>(QDir(directory),name,maximumRawBytes);
    }
    QJsonObject FinishFramed(AxoneFramedArtifact& writer){
        Need(writer.Directory()==QDir(directory).absolutePath(),"axone_study_foreign_stream");
        const auto record=writer.Finish();records.append(record);return record;
    }
    void Finish(QJsonObject summary){
        Need(!summary.contains("artifacts"),"axone_study_summary_artifacts_reserved");summary["artifacts"]=records;
        Json("study.json",summary,false);
    }
};
}
