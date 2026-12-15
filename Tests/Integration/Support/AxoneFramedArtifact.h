#pragma once
#include <QByteArray>
#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QJsonObject>
#include <QRegularExpression>
#include <QtEndian>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>

namespace NmsdkTests {
// Lossless bounded-buffer transport, independent of the neuron model.
// Wire: AXQCF001, then [u32be stored length, ordinary qCompress payload]*.
// A manifest binds both the complete stored file and the concatenated raw
// bytes. No result record exists until Finish closes the complete stream.
class AxoneFramedArtifact {
public:
    static constexpr unsigned FrameRawLimit=65536;
    static constexpr std::uint64_t HardMaximumRawBytes=512ull*1024*1024;
private:
    QString directory,name;
    QFile file;
    QByteArray pending=QByteArray(int(FrameRawLimit),'\0');
    QCryptographicHash rawHash{QCryptographicHash::Sha256},storedHash{QCryptographicHash::Sha256};
    std::uint64_t maximumRawBytes=0,rawBytes=0,storedBytes=0;
    unsigned frames=0,pendingSize=0,peakPendingBytes=0;
    bool finished=false,failed=false;
    void Check(bool value,const char* reason){if(!value){failed=true;throw std::runtime_error(reason);}}
    void Store(const QByteArray& bytes){
        Check(file.write(bytes)==bytes.size(),"axone_framed_artifact_write_failed");
        storedHash.addData(bytes);storedBytes+=std::uint64_t(bytes.size());
    }
    void Frame(){
        Check(pendingSize>0 && pendingSize<=FrameRawLimit,"axone_framed_artifact_invalid_frame");
        const auto compressed=qCompress(QByteArray::fromRawData(pending.constData(),int(pendingSize)),6);
        Check(compressed.size()>4 && compressed.size()<=int(FrameRawLimit+1024),"axone_framed_artifact_compression_failed");
        QByteArray size(4,'\0');qToBigEndian<quint32>(quint32(compressed.size()),reinterpret_cast<uchar*>(size.data()));
        Store(size);Store(compressed);++frames;pendingSize=0;
    }
public:
    AxoneFramedArtifact(const QDir& root,const std::string& baseName,std::uint64_t maximum):
        directory(root.absolutePath()),name(QString::fromStdString(baseName)+".qcf"),maximumRawBytes(maximum){
        Check(root.exists() && QRegularExpression("^[A-Za-z0-9][A-Za-z0-9_.-]*$").match(QString::fromStdString(baseName)).hasMatch() &&
            baseName.find("..") == std::string::npos,"axone_framed_artifact_path_invalid");
        Check(maximum>0 && maximum<=HardMaximumRawBytes,"axone_framed_artifact_budget_invalid");
        file.setFileName(root.filePath(name));
        Check(file.open(QIODevice::WriteOnly|QIODevice::NewOnly),"axone_framed_artifact_fresh_file_required");
        Store(QByteArray("AXQCF001",8));
    }
    AxoneFramedArtifact(const AxoneFramedArtifact&)=delete;
    AxoneFramedArtifact& operator=(const AxoneFramedArtifact&)=delete;
    QString Directory()const{return directory;}
    unsigned PeakPendingRawBytes()const{return peakPendingBytes;}
    void Append(const QByteArray& bytes){
        Check(!failed && !finished,"axone_framed_artifact_not_open");
        Check(bytes.size()<=int(FrameRawLimit) && rawBytes+std::uint64_t(bytes.size())<=maximumRawBytes,
              "axone_framed_artifact_raw_budget_exceeded");
        rawHash.addData(bytes);rawBytes+=std::uint64_t(bytes.size());
        int offset=0;
        while(offset<bytes.size()){
            // Append checked bytes.size() against FrameRawLimit before narrowing.
            const int count=std::min(int(bytes.size())-offset,int(FrameRawLimit-pendingSize));
            std::memcpy(pending.data()+pendingSize,bytes.constData()+offset,std::size_t(count));
            pendingSize+=unsigned(count);offset+=count;
            peakPendingBytes=std::max(peakPendingBytes,pendingSize);
            if(pendingSize==FrameRawLimit)Frame();
        }
    }
    QJsonObject Finish(){
        Check(!failed && !finished && rawBytes>0,"axone_framed_artifact_not_complete");
        if(pendingSize)Frame();
        Check(frames==(rawBytes+FrameRawLimit-1)/FrameRawLimit && file.flush(),"axone_framed_artifact_close_failed");
        file.close();finished=true;
        return QJsonObject{{"path",name},{"encoding","qt-qcompress-frames-v1"},
            {"frame_raw_limit",int(FrameRawLimit)},{"frame_count",int(frames)},
            {"raw_bytes",double(rawBytes)},{"raw_sha256",QString::fromLatin1(rawHash.result().toHex())},
            {"stored_bytes",double(storedBytes)},{"stored_sha256",QString::fromLatin1(storedHash.result().toHex())}};
    }
};
}
