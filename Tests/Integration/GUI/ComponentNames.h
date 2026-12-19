#pragma once
#include <type_traits>
#include <QTreeWidget>
#include "UClassesListWidget.h"
#include "Core/NNeuronOde.h"
#include "Core/NRecorderScalarSignalsCsv.h"
#include "Core/NSpikeClassifierFlat.h"
#include "Core/NSpikeClassifierGrouped.h"
#include "Core/NSpikeClassifierPca.h"

namespace lab_test {
static_assert(std::is_same_v<NMSDK::NNeuronOde, NMSDK::NArticleNeuron>);
static_assert(std::is_same_v<NMSDK::NRecorderScalarSignalsCsv, NMSDK::NClassifierDynamicsRecorder>);
static_assert(std::is_same_v<NMSDK::NSpikeClassifierFlat, NMSDK::NSpikeClassifier>);
static_assert(std::is_same_v<NMSDK::NSpikeClassifierGrouped, NMSDK::NClassifier>);
static_assert(std::is_same_v<NMSDK::NSpikeClassifierPca, NMSDK::NPCAClassifier>);

inline void checkPalette()
{
    using namespace NMSDK::lab;
    QFile dictionary(":/rdk/palette/components.json");
    require(dictionary.open(QIODevice::ReadOnly), "Missing palette resource");
    const auto names = QJsonDocument::fromJson(dictionary.readAll()).object();
    require(names.size() >= 12, "Incomplete palette");
    UClassesListWidget palette;
    palette.resize(285, 600);
    palette.show();
    auto tabs = palette.findChild<QTabWidget*>("tabWidget");
    auto list = palette.findChild<QListWidget*>("listWidgetStorageByName");
    auto tree = palette.findChild<QTreeWidget*>("treeWidgetStorageByLibs");
    auto group = palette.findChild<QComboBox*>("comboBoxGroupingMethod");
    auto query = palette.findChild<QLineEdit*>("lineEditSearch");
    require(tabs && list && tree && group && query, "Missing palette controls");
    tabs->setCurrentIndex(0);
    const auto lang = qEnvironmentVariable("NMSDK_TRAINING_LANGUAGE");
    for (const auto& id : names.keys()) {
        const auto row = names.value(id).toObject();
        const auto cppName = row["cppName"].toString();
        auto storage = RDK::GetStorage();
        require(storage && storage->CheckClass(id.toStdString()), id);
        if (!cppName.isEmpty())
            require(!storage->CheckClass(cppName.toStdString()), "Unexpected runtime alias " + cppName);
        for (const auto& text : QStringList{id, cppName, row["ru"].toString(), row["en"].toString()}) {
            if (text.isEmpty()) continue;
            query->setText(text);
            int found = 0;
            for (int i = 0; i < list->count(); ++i) {
                list->setCurrentRow(i);
                if (palette.selctedClass() != id) continue;
                auto item = list->item(i);
                require(item->text() == row[lang].toString() && item->toolTip().contains(id), id);
                ++found;
            }
            require(found == 1, "Missing or duplicated result for " + text + " / " + id);
        }
    }
    query->setText("NNeuronOde");
    require(list->count() == 4, "Expected four ODE registrations");
    QApplication::processEvents();
    palette.grab().save(home() + "/profiles-list.png");
    tabs->setCurrentIndex(1);
    group->setCurrentIndex(1);
    tree->expandAll();
    QSet<QString> profiles;
    for (QTreeWidgetItemIterator it(tree); *it; ++it) {
        tree->setCurrentItem(*it);
        const auto id = palette.selctedClass();
        if ((*it)->childCount()) {
            require(id.isEmpty(), "Palette heading is not a class");
            continue;
        }
        require(isArticleProfile(id) && !profiles.contains(id), "Invalid tree result " + id);
        profiles.insert(id);
    }
    require(profiles.size() == 4, "Search lost when switching tabs");
    QApplication::processEvents();
    palette.grab().save(home() + "/profiles-tree.png");
}

inline void checkOdeProfiles(NMSDK::lab::NeuronLabWorkspace& w)
{
    using namespace NMSDK::lab;
    const auto card = w.findCard("Fig5");
    require(!isArticleProfile("NArticleNeuronCustom"), "Unregistered ODE profile");
    for (const QString id : {"NArticleNeuron", "NArticleNeuronN01", "NArticleNeuron2015", "NArticleNeuron2022Table"}) {
        Project p;
        p.open(assets() + "/../SpikeSamples/NM-Neurons/" + card["path"].toString());
        for (auto doc : {&p.model, &p.params}) {
            auto cell = node(*doc, "CSNM");
            cell.setAttribute("Class", id);
            auto params = cell.firstChildElement("Parameters");
            params.removeChild(params.firstChildElement("Nd"));
        }
        // Keep the explicit mode and gain of Fig5. Other values come from the selected profile.
        auto prototype = RDK::GetStorage()->TakeObject<NMSDK::NNeuronOde>(id.toStdString());
        require(prototype && prototype->GetCompClassName() == id.toStdString(), "Factory " + id);
        auto defaults = prototype->parameters();
        w.attach(p, card, "CSNM");
        w.tabs->setCurrentIndex(0);
        w.editor.nodes->setCurrentText("CSNM");
        QApplication::processEvents();
        auto value = [&](QString key) {
            auto s = w.model.get("CSNM." + key);
            require(!s.isEmpty(), id + " " + key);
            return s.toDouble();
        };
        require(value("Mode") == 3 && value("Gain") == .3, "Explicit settings " + id);
        require(value("Nd") == defaults.Nd && value("ModelVariant") == defaults.ModelVariant &&
                value("ThresholdOn") == defaults.ThresholdOn &&
                value("PositiveRestPotential") == defaults.PositiveRestPotential &&
                value("MembraneCapacity") == defaults.MembraneCapacity &&
                value("UseGeneratorInertia") == double(defaults.UseGeneratorInertia) &&
                value("UsePresynapticInhibition") == double(defaults.UsePresynapticInhibition),
                "Missing profile defaults " + id);
        require(w.editor.props->rowCount() >= 26, "Incomplete editor " + id);
        w.diagram->open("CSNM");
        QApplication::processEvents();
        require(w.diagram->level == "CSNM" && w.plot->isVisible(), "Sections or plot " + id);
        Trace trace;
        trace.names = QStringList{"t0", "t1", "CSNM.Output[1]", "CSNM.Output[2]", "CSNM.EventCount", "CSNM.Signal"};
        trace.meta["components"] = QJsonObject{{"CSNM", id}};
        trace.data = {0,.001,1,.00025,1,1, .001,.002,0,-1,0,0};
        trace.timeColumns = {0,1,1,1,1,1};
        for (int col : {2,4,5})
            require(trace.events(col, 0, .002) == QVector<double>{.00025}, "Event timing " + id);
        w.grab().save(home() + "/" + id + ".png");
        w.diagram->goUp();
    }
    // Also cover both unmodified catalog configurations with this profile.
    for (const QString name : {"N01Branch", "N01Nonlinear"}) {
        const auto entry = w.findCard(name);
        Project p;
        p.open(assets() + "/../SpikeSamples/NM-Neurons/" + entry["path"].toString());
        w.attach(p, entry, "Small1");
        w.tabs->setCurrentIndex(0);
        w.editor.nodes->setCurrentText("Small1");
        w.diagram->open("Small1");
        QApplication::processEvents();
        require(w.diagram->level == "Small1" && w.editor.props->rowCount() >= 26, name);
        require(w.model.get("Small1.Nd") == "4" && w.model.get("Small1.ThresholdOn").toDouble() == 10, name);
        require(w.current().count() == 8000, "Archive " + name);
        w.grab().save(home() + "/" + name + ".png");
        w.diagram->goUp();
    }
}
} // namespace lab_test
