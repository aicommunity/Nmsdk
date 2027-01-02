// The probe is not part of the installed payload. No registry export is written.
#ifndef NMSDK_PUBLIC_PROFILE
#error Missing public registration profile on the consumer
#endif

#ifdef NMSDK_DEVELOPER_EXAMPLE
#include "../../../Developer/PulseExample/Factory.h"
#endif
#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMap>
#include <QSettings>
#include <QTemporaryDir>
#include <cstdio>
#include <string>
#include <vector>

#include "rdk_cpp_initdll.h"
#include "../../../Rdk/Core/Application/UAppCore.h"
#include "../../../Rdk/Core/Application/UEngineControl.h"
#include "../../../Rdk/Core/Application/UServerTransportTcp.h"
#include "../../../Rdk/Core/Application/UProjectDeployer.h"
#include "../../../Rdk/Core/Engine/UStorage.h"

namespace {
QByteArray bytes(const QString& path)
{
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly)) return {};
    return file.readAll();
}

bool same(const QString& path,const QString& resource)
{
    const auto data=bytes(path);
    return !data.isEmpty() && data==bytes(resource);
}
}

int checkPublicStdp();

int main(int argc,char **argv)
{
    QCoreApplication app(argc,argv);
    if (argc!=2) return 2;
    const auto root=app.arguments().at(1);
    if (root=="--check-stdp") return checkPublicStdp();
    const auto guide=root+"/Bin/Help/ru/components/";
    if (!same(root+"/Bin/ClDesc/PulseLibrary/Naming.json",":/rdk/palette/components.json") ||
        !same(guide+"ComponentGuide.json",":/portal/components/ComponentGuide.json") ||
        !same(guide+"properties.json",":/portal/components/properties.json") ||
        !same(root+"/App/ResearchPortal/web/components.js",":/portal/components.js")) return 3;
    const auto docs=QJsonDocument::fromJson(bytes(guide+"ComponentGuide.json")).object()["components"].toArray();
    const auto props=QJsonDocument::fromJson(bytes(guide+"properties.json")).object()["components"].toArray();
    if (docs.size()!=324 || props.size()!=docs.size()) return 4;
    QMap<QString,QString> expected;
    int count=0;
    for (int i=0;i<docs.size();++i) {
        const auto row=docs.at(i).toObject();
        const auto group=props.at(i).toObject();
        const auto name=row["registered"].toString();
        const auto library=row["library"].toString();
        if (name.isEmpty() || library.isEmpty() || group["registered"].toString()!=name ||
            group["library"].toString()!=library || expected.contains(name)) return 5;
        count+=int(group["properties"].toArray().size());
#ifdef Q_OS_WIN
        if (!row["windows"].toBool()) return 6;
#else
        if (!row["linux"].toBool()) continue;
#endif
        expected[name]=library;
    }
    if (count!=9648) return 7;
#ifdef Q_OS_WIN
    if (expected.size()!=324) return 8;
#else
    if (expected.size()!=321) return 8;
#endif
#ifdef NMSDK_DEVELOPER_EXAMPLE
    expected["NCoursePulse"]="DeveloperLibrary";
#endif
    QTemporaryDir run;
    struct RestoreDirectory {
        QString initial=QDir::currentPath();
        ~RestoreDirectory() { QDir::setCurrent(initial); }
    } restore;
    if (!run.isValid() || !QDir::setCurrent(run.path())) return 9;
    QSettings::setDefaultFormat(QSettings::IniFormat);
    QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,run.path());
    using namespace RDK;
    UAppCore<UApplication,UEngineControl,UProject,UServerControl,UTestManager,
             URpcDispatcher,URpcDecoderInternal,URpcDecoderCommon,UServerTransportTcp,UProjectDeployer> core;
    const auto bin=app.applicationFilePath().toLocal8Bit();
    const auto logs=(run.path()+"/").toLocal8Bit();
    const auto ini=run.filePath("PublicCheck.ini").toLocal8Bit();
    char *args[]={argv[0],nullptr};
    int n=1;
    if (core.Init(bin.constData(),ini.constData(),logs.constData(),"PublicCheck",n,args)) return 10;
    core.PostInit();
    auto storage=GetStorageLock();
    if (!storage) return 11;
    std::vector<std::string> names;
    storage->GetClassNameList(names);
    if (names.size()!=size_t(expected.size())) return 12;
    for (const auto& name:names) {
        const auto library=storage->FindCollection(name);
        if (!library || expected.take(QString::fromStdString(name))!=QString::fromStdString(library->GetName()))
            return 13;
#ifdef NMSDK_DEVELOPER_EXAMPLE
        if (name=="NCoursePulse" && &*library!=&LocalCourse::library()) return 15;
#endif
    }
    if (!expected.isEmpty()) return 14;
    std::printf("Verified %d classes, 324 guide rows, %d property bindings and Qt resources\n",
                int(names.size()),count);
    return 0;
}
