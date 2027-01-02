// Developer-only probe. The unfiltered inventory must never be shipped as course material.
#include <QCoreApplication>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTemporaryDir>
#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

#include "rdk_cpp_initdll.h"
#include "../../../Rdk/Core/Application/UAppCore.h"
#include "../../../Rdk/Core/Application/UEngineControl.h"
#include "../../../Rdk/Core/Application/UServerTransportTcp.h"
#include "../../../Rdk/Core/Application/UProjectDeployer.h"
#include "../../../Rdk/Core/Engine/UStorage.h"

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    if (argc != 2) {
        std::cerr << "Usage: PortalComponentInventory OUTPUT.json\n";
        return 2;
    }
    const auto output = app.arguments().at(1);
    QTemporaryDir run;
    if (!run.isValid()) return 3;
    using namespace RDK;
    UAppCore<UApplication, UEngineControl, UProject, UServerControl, UTestManager,
             URpcDispatcher, URpcDecoderInternal, URpcDecoderCommon, UServerTransportTcp,
             UProjectDeployer> core;
    const auto bin = app.applicationFilePath().toLocal8Bit();
    const auto logs = (run.path() + "/").toLocal8Bit();
    const auto ini = run.filePath("Inventory.ini").toLocal8Bit();
    char *args[] = {argv[0], nullptr};
    int count = 1;
    if (core.Init(bin.constData(), ini.constData(), logs.constData(), "Inventory", count, args))
        return 4;
    core.PostInit();
    auto storage = GetStorageLock();
    if (!storage) return 5;
    std::vector<std::string> names;
    storage->GetClassNameList(names);
    std::sort(names.begin(), names.end());
    if (names.empty() || std::adjacent_find(names.begin(), names.end()) != names.end())
        return 6;
    QJsonArray rows;
    for (const auto &name : names) {
        auto library = storage->FindCollection(name);
        rows.append(QJsonObject{{"name", QString::fromStdString(name)},
                                {"library", library ? QString::fromStdString(library->GetName()) : QString()}});
    }
    // Never call Generate() here. Class descriptions can be missing or stale.
    QJsonDocument doc(QJsonObject{{"schema", 1}, {"publishable", false}, {"classes", rows}});
    const auto data = doc.toJson();
    QFile destination(output);
    if (!destination.open(QIODevice::NewOnly | QIODevice::WriteOnly)
        || destination.write(data) != data.size() || !destination.flush()) return 7;
    std::cout << names.size() << " registered components\n";
    return 0;
}
