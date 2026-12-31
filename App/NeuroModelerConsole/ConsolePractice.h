#pragma once

#include <QCoreApplication>
#include <QCryptographicHash>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QStringList>
#include <cmath>
#include <iostream>

namespace console_practice {

// The two optional lines are local checks against accidental mix-ups, not signatures.
// No state on disk. A request is issued by an explicit action in the course tab.
inline QByteArray sha(const QByteArray& b)
{
    return QCryptographicHash::hash(b,QCryptographicHash::Sha256).toHex();
}

inline QByteArray read(const QString& path, int limit)
{
    const QFileInfo info(path);
    QFile file(path);
    if (!info.isFile() || info.isSymLink() || info.size() <= 0 || info.size() > limit ||
        !file.open(QIODevice::ReadOnly)) return {};
    const auto bytes=file.read(limit+1);
    return bytes.size()==info.size() && file.atEnd() ? bytes : QByteArray();
}

inline bool inputs(const QDir& job, bool finished)
{
    const QStringList names{"project.ini","Interface.xml","Model_00.xml","Parameters_00.xml","README.md"};
    const auto items=job.entryInfoList(QDir::AllEntries|QDir::Hidden|QDir::System|QDir::NoDotAndDotDot);
    for (const auto& item: items) {
        const auto n=item.fileName();
        if (item.isSymLink()) return false;
        if (item.isDir() && (n=="EventsLog" || (finished && n=="StatisticLog"))) continue;
        if (!names.contains(n) || !item.isFile()) return false;
    }
    QByteArray joined;
    for (const auto& name: names) {
        auto bytes=read(job.filePath(name),65536);
        if (bytes.isEmpty()) return false;
        if (!joined.isEmpty()) joined+='\0';
        joined+=bytes.replace("\r\n","\n");
    }
    return sha(joined)=="6ae8f745d61263b27e94cf99ee22c2eab8d77f25432377aed0a6223d68d1c4d5";
}

inline bool signalRows(const QByteArray& bytes, int index)
{
    // Match all 3,200 early times, generator values and binary markers. The
    // potential and in-step offset fingerprints use the archived 10^-6 grid.
    QByteArray normalized;
    int tick=0;
    for (const auto& raw: bytes.split('\n')) {
        auto line=raw.simplified();
        if (line.isEmpty()) continue;
        const auto fields=line.replace(',','.').split(' ');
        if (tick>=3200 || fields.size()!=(index==0 ? 3 : 5)) return false;
        double v[5]{};
        for (int i=0;i<fields.size();++i) {
            bool ok=false;
            v[i]=fields.at(i).toDouble(&ok);
            if (!ok || !std::isfinite(v[i])) return false;
        }
        if (v[0]!=tick || std::abs(v[1]-tick/8000.)>1e-12) return false;
        if (!index) {
            if (v[2]!=((tick%1600>=800 && tick%1600<808) ? 1 : 0)) return false;
        } else {
            const bool spike=tick%1600==(index==1 ? 817 : 820);
            if (std::abs(v[2])>1 || v[3]!=(spike ? 1 : 0) ||
                (spike ? (v[4]<0 || v[4]>1./8000) : v[4]!=-1)) return false;
            normalized+=QByteArray::number(std::llround(v[2]*1e6))+','+
                        QByteArray::number(std::llround(v[4]*1e6))+'\n';
        }
        ++tick;
    }
    return tick==3200 && (!index || sha(normalized)==(index==1 ?
        "6e18d38f8ef93b2509bf70134ff92e672cbb4b7796ed7e135be3eb1ab7e1f7db" :
        "594b4dabdc354fcecad5baf37b677ac68a31d37f8c188b60e66ce853470a6414"));
}

class DirectFig5 {
    QByteArray challenge_, binding_;
    QString folder_;
    qint64 started_=0;
    bool validation_=false, success_=false;

public:
    DirectFig5()
    {
        const auto code=qgetenv("NMSDK_COURSE_REQUEST");
        if (code.size()!=32 || QByteArray::fromHex(code).toHex()!=code || code==QByteArray(32,'0')) return;
        const auto args=QCoreApplication::arguments().mid(1);
        if (args.size()<2) return;
        const auto path=args.at(1);
        validation_=(args==QStringList{"--check-config",path});
        if (!validation_ && args!=QStringList{"--config",path,"--start-calc","--calc-time","0.4","--exit-after-calc"})
            return;
        const QFileInfo ini(path);
        if (!ini.isAbsolute() || ini.fileName()!="project.ini" || ini.isSymLink() ||
            ini.dir().dirName()!="Fig5" || QFileInfo(ini.absolutePath()).isSymLink() ||
            !ini.isFile() || !inputs(ini.dir(),false)) return;
        // A queue validator works in validation-<uuid>/project.ini. Lab, network,
        // queue and replay workers enter via separate arguments, never this pair.
        folder_=ini.dir().canonicalPath();
        QFile binary(QCoreApplication::applicationFilePath());
        QCryptographicHash engine(QCryptographicHash::Sha256);
        if (folder_.isEmpty() || !binary.open(QIODevice::ReadOnly) || !engine.addData(&binary)) return;
        challenge_=code;
        binding_=sha(code+'\n'+engine.result().toHex()+'\n'+folder_.toUtf8());
        started_=QDateTime::currentMSecsSinceEpoch();
    }

    bool running() const { return !challenge_.isEmpty() && !validation_; }
    void validated() { success_=validation_; }
    void calculated() { success_=running(); }

    // Declared before AppCore. Wait for project destruction to flush the three files.
    ~DirectFig5()
    {
        if (!success_ || challenge_.isEmpty()) return;
        const QDir job(folder_);
        if (!inputs(job,!validation_)) return;
        QByteArray line;
        if (validation_) {
            line="NM08-C1."+QByteArray::number(QDateTime::currentMSecsSinceEpoch())+'.'+binding_;
        } else {
            QByteArray hashes;
            int index=0;
            for (const auto* name: {"PGenerator","CSNM","IaF"}) {
                const auto bytes=read(job.filePath("StatisticLog/"+QString::fromLatin1(name)+".Output.txt"),1024*1024);
                if (!signalRows(bytes,index++)) return;
                hashes+=sha(bytes);
            }
            line="NM08-R1."+QByteArray::number(started_)+'.'+
                 QByteArray::number(QDateTime::currentMSecsSinceEpoch())+'.'+sha(hashes);
        }
        line+='.'+sha(challenge_+'\n'+binding_+'\n'+line);
        std::cout << '\n' << line.constData() << std::endl;
    }
};

} // namespace console_practice
