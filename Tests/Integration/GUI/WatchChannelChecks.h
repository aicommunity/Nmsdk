#pragma once
// Qt acceptance driver. Use a disposable one-channel copy of Fig5 or a model
// containing PGenerator.Output[0,0]. No model steps or changes to the source files.
// Build through the GUI layout probe driver with this header as the layout hook.
#include "UWatchTab.h"
#include "UWatchSerie.h"
#include "../../../Rdk/Core/Engine/UController.h"
#include "Plot/PlotSettingsSidePanel.h"
#include "Plot/WatchTemplateStore.h"
#include "Plot/PlotDataAdapter.h"
#include "Plot/WatchPropertyDndPayload.h"
#include "../../../Rdk/Core/Serialize/USerStorageXML.h"
#include <QChartView>
#include <QDragEnterEvent>
#include <QDropEvent>
#include <QMimeData>
#include <memory>
#include <QAction>
#include <rdk_init.h>
#include <QCheckBox>
#include <QApplication>
#include <QDialog>
#include <QDoubleSpinBox>
#include <QDir>
#include <QFile>
#include <QImage>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSpinBox>
#include <QTest>
#include <QTimer>
#include <QUndoStack>
#include <cstdlib>

namespace structural_test {
inline int watchProjectSwitch(const QString& root, RDK::UApplication& app)
{
    using namespace NMSDK::Plot;
    // Only operate on the runner's disposable copy. The fresh directory
    // must not exist, even if a previous run happened to stop midway.
    const auto mode = qEnvironmentVariable("NMSDK_WATCH_SWITCH");
    const auto source = QDir(root + "/Bin/Configs/Test").canonicalPath();
    const auto next = root + "/Bin/Configs/Independent";
    if ((mode != "close" && mode != "create") || source.isEmpty()
        || !app.GetProjectOpenFlag() || app.GetNumChannels() != 1 || app.IsChannelStarted(0)
        || QDir(QString::fromLocal8Bit(app.GetProjectPath().c_str())).canonicalPath() != source
        || !QDir().mkdir(next))
        return 20;
    const auto visible = [] {
        for (auto* widget : QApplication::allWidgets())
            if (auto* action = widget->findChild<QAction*>("watchLegacyImport"))
                return int(action->isVisible());
        return -1;
    };
    const int count = readLegacyWatchRows(app.GetInterfaceXml()).size();
    if (count != (mode == "close" ? 4 : 8) || visible() != 1)
        return 21;
    if (mode == "close" && (!app.CloseProject() || visible() != 0
                            || !readLegacyWatchRows(app.GetInterfaceXml()).isEmpty()))
        return 22;
    const auto path = QDir::toNativeSeparators(next + "/project.ini").toLocal8Bit();
    if (!app.CreateProject(path.constData(), "Model"))
        return 23;
    QApplication::processEvents();
    if (visible() != 0 || !readLegacyWatchRows(app.GetInterfaceXml()).isEmpty())
        return 24;
    QFile fresh(next + "/Interface.xml");
    if (!fresh.open(QFile::ReadOnly) || fresh.readAll().contains("<UWatchForm"))
        return 25;
    return 0;
}

// Optional fixed-corpus check. The runner copies each historical interface
// to an isolated directory and compares the output to the archived addresses.
inline int watchArchiveChecks(const QString& root, RDK::UApplication& app)
{
    using namespace NMSDK::Plot;
    QFile input(root + "/sections.json");
    if (!input.open(QFile::ReadOnly))
        return 10;
    const auto sections = QJsonDocument::fromJson(input.readAll()).array();
    if (sections.isEmpty())
        return 11;
    const auto bindings = [](const PlotDocument& doc) {
        QJsonArray rows;
        for (const auto& panel : doc.panels)
            for (const auto& series : panel.series)
            {
                const auto& x = series.binding.x.prop;
                const auto& y = series.binding.y.prop;
                rows.append(QJsonArray{series.binding.channel, x.component, x.property, x.jx, x.jy,
                                       y.component, y.property, y.jx, y.jy, series.enabled});
            }
        return rows;
    };
    QFile output(root + "/observed.jsonl");
    if (!output.open(QFile::WriteOnly | QFile::NewOnly))
        return 12;
    for (const auto& section : sections)
    {
        const auto key = section.toArray().at(0).toInt(-1);
        const auto area = section.toArray().at(1).toString();
        QFile file(root + "/" + QString::number(key) + ".xml");
        RDK::USerStorageXML xml;
        if (key < 0 || !file.open(QFile::ReadOnly) || !xml.Load(file.readAll().toStdString(), "Interfaces"))
            return 13;
        QJsonObject result{{"key", key}};
        if (area == "UWatchForm")
        {
            QJsonArray legacy;
            const auto rows = readLegacyWatchRows(xml);
            for (const auto& r : rows)
                legacy.append(QJsonArray{r.frame, r.index, r.label, r.xSource, r.xProperty, r.xNumber,
                    r.ySource, r.yProperty, r.yNumber, r.matrixRow, r.matrixCol, r.type, r.hasNamedTimeSeries()});
            result.insert("legacy", legacy);
        }
        else
        {
            if (!xml.SelectNode(area.toStdString()))
                return 14;
            PlotDocument document;
            if (!loadPlotDocument(xml, document))
                return 15;
            UWatchTab tab(nullptr, &app);
            tab.applyPlotDocument(document);
            QApplication::processEvents();
            result.insert("read", bindings(document));
            result.insert("restored", bindings(tab.capturePlotDocument()));
        }
        const auto bytes = QJsonDocument(result).toJson(QJsonDocument::Compact) + '\n';
        if (output.write(bytes) != bytes.size() || !output.flush())
            return 16;
    }
    return 0;
}

template<typename Check>
inline void legacyAndInteractionChecks(UWatchTab* tab, Check& check)
{
    using namespace NMSDK::Plot;
    RDK::USerStorageXML xml;
    const std::string source =
        "<Interfaces><UWatchForm><UWatchFrame_2>"
        "<0><Type>512</Type><YDataSourceName>PGenerator</YDataSourceName>"
        "<YOutputIndexNew>Output</YOutputIndexNew><MRow>3</MRow><MCol>2</MCol></0>"
        "<1><YDataSourceName>PGenerator</YDataSourceName><YOutputIndex>3</YOutputIndex></1>"
        "<2><Type>256</Type><YDataSourceName>PGenerator</YDataSourceName>"
        "<YOutputIndexNew>OutputPulseTimes</YOutputIndexNew></2><3><Legend>Unknown</Legend></3>"
        "</UWatchFrame_2></UWatchForm><Current/></Interfaces>";
    check("legacy fixture", xml.Load(source, "Interfaces") && xml.SelectNode("Current"));
    std::string before, after;
    xml.Save(before);
    const auto legacy = readLegacyWatchRows(xml);
    xml.Save(after);
    check("read legacy without touching XML cursor", before == after && xml.GetNodeName() == "Current"
          && legacy.size() == 4);
    check("legacy matrix row and column", legacy[0].hasNamedTimeSeries()
          && legacy[0].matrixRow == 3 && legacy[0].matrixCol == 2 && legacy[0].frame == "UWatchFrame_2");
    check("do not infer output by number or event label", !legacy[1].hasNamedTimeSeries()
          && legacy[1].yNumber == "3" && !legacy[2].hasNamedTimeSeries()
          && !legacy[3].hasNamedTimeSeries() && legacy[3].label == "Unknown");
    check("existing source", watchCellIssue(0, {"PGenerator", "Output", 0, 0}).isEmpty());
    check("missing channel", !watchCellIssue(77, {"PGenerator", "Output", 0, 0}).isEmpty());
    check("obsolete component", !watchCellIssue(0, {"Gone", "Output", 0, 0}).isEmpty());
    check("obsolete property", !watchCellIssue(0, {"PGenerator", "Gone", 0, 0}).isEmpty());
    check("obsolete cell", !watchCellIssue(0, {"PGenerator", "Output", 99999, 0}).isEmpty());
    check("no negative index", !watchCellIssue(0, {"PGenerator", "Output", -1, 0}).isEmpty());

    check("one by three", tab->countGraphs() == 3 && tab->visibleSlotCount() == 3);
    auto* time = tab->getChart(0);
    auto* xy = tab->getChart(2);
    xy->createSerieXY(0, "PGenerator", "Output", 0, 0,
                       "PGenerator", "Output", 0, 0, 0, VizKind::XYScatter);
    const auto drop = [](UWatchChart* target, const QByteArray& payload, bool accepted) {
        auto* view = target->findChild<QChartView*>();
        if (!view)
            return false;
        auto* dst = view->viewport();
        const auto count = target->countSeries();
        QMimeData mime;
        mime.setData(WatchPropertyDndPayload::mimeType(), payload);
        const auto pos = dst->rect().center();
        QDragEnterEvent enter(pos, Qt::CopyAction, &mime, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(dst, &enter);
        QDropEvent event(pos, Qt::CopyAction, &mime, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(dst, &event);
        return enter.isAccepted() == accepted && event.isAccepted() == accepted
            && target->countSeries() == count + int(accepted);
    };
    const auto valid = WatchPropertyDndPayload::encode({"PGenerator", "Output", 0, 0, 0});
    check("incomplete XY rejected", drop(xy, valid, false));
    check("malformed channel rejected", drop(time, "PGenerator\nOutput\n0\n0\nbad", false));
    check("stale property rejected", drop(time, "PGenerator\nGone\n0\n0\n0", false));
    check("valid time drop accepted", drop(time, valid, true));
    check("select copy before trailing blanks", tab->duplicatePanel(0) && tab->activeChartIndex() == 3
          && tab->getChart(3)->countSeries() == 1
          && tab->getChart(3)->getSerie(0)->nameProperty == "Output");
}

template<typename Check>
inline void templateAndWindowChecks(UWatchTab* tab, const QString& root, Check& check)
{
    using namespace NMSDK::Plot;
    auto* a = tab->getChart(0);
    auto* b = tab->getChart(1);
    auto* xy = tab->getChart(2);
    tab->setActiveChart(0);
    a->setInteractionTrackLatest(false);
    b->setInteractionTrackLatest(false);
    a->updateTimeIntervals(1.75);
    b->updateTimeIntervals(.55);
    a->setAxisXRange(.125, 1.875);
    b->setAxisXRange(10., 10.55);
    const auto xyLeft = xy->getAxisXmin(), xyRight = xy->getAxisXmax();
    auto same = [](double x, double y) { return qAbs(x - y) < 1e-8; };
    auto aligned = [&](UWatchChart* graph) {
        return same(graph->getAxisXmin(), .125) && same(graph->getAxisXmax(), 1.875)
               && same(graph->getAxisXrange(), 1.75) && !graph->getIsAxisXtrackable();
    };
    tab->syncTimeSeriesXRangeFromActive();
    check("duration keeps target start", aligned(a) && same(b->getAxisXmin(), 10.)
                                          && same(b->getAxisXmax(), 11.75));
    b->setInteractionTrackLatest(true);
    tab->syncTimeSeriesXRangeFromActive();
    check("duration preserves tracking", b->getIsAxisXtrackable());
    tab->syncTimeSeriesXBoundsFromActive();
    check("absolute bounds freeze time only", aligned(a) && aligned(b)
          && same(xy->getAxisXmin(), xyLeft) && same(xy->getAxisXmax(), xyRight));

    const auto file = root + QStringLiteral("/Наблюдения/Сигнал.watch.xml");
    check("Unicode template exact filename", tab->saveWatchTemplateAs(file) && QFile::exists(file));
    check("Unicode template restore", tab->loadWatchTemplateFrom(file) && tab->countGraphs() == 3);
    tab->showInspector(PlotInspectorPage::Chart, 1);
    auto* duration = tab->findChild<QDoubleSpinBox*>("watchTimeWindow");
    check("frozen bounds and inspector after restore", aligned(tab->getChart(0))
          && aligned(tab->getChart(1)) && duration && same(duration->value(), 1.75));
    tab->hideInspector();
    const auto image = root + QStringLiteral("/Наблюдения/Окно.png");
    check("export keeps frozen bounds", tab->exportChartToPath(1, image)
          && aligned(tab->getChart(1)) && !QImage(image).isNull());

    const auto restored = tab->capturePlotDocument();
    PlotDocument mixed;
    mixed.panels.append(restored.panels.at(0));
    mixed.panels[0].series.append(restored.panels.at(2).series.at(0));
    const auto input = root + "/mixed.watch.xml";
    check("mixed input", saveWatchTemplateFile(input, mixed));
    tab->pushSerieDeleteUndo(0, 0);
    const auto oldId = tab->getChart(1)->panelId();
    const auto malformed = root + "/partial.watch.xml";
    QFile fragment(malformed);
    check("partial input", fragment.open(QFile::WriteOnly) && fragment.write("<WatchTemplate>") > 0);
    fragment.close();
    check("bad input preserves original", !tab->loadWatchTemplateFrom(malformed)
          && tab->getChart(1)->panelId() == oldId && tab->undoStack()->canUndo());
    auto invalid = mixed;
    invalid.gridCols = 0;
    const auto zero = root + "/zero-columns.watch.xml";
    check("zero columns rejected before splitting", saveWatchTemplateFile(zero, invalid)
          && !tab->loadWatchTemplateFrom(zero) && tab->undoStack()->canUndo()
          && tab->getChart(1)->panelId() == oldId);
    auto review = [&](const QString& path, bool accept) {
        bool seen = false;
        QTimer answer;
        QObject::connect(&answer, &QTimer::timeout, &answer, [&] {
            auto* dialog = qobject_cast<QDialog*>(QApplication::activeModalWidget());
            if (!dialog)
                return;
            seen = dialog->objectName() == QStringLiteral("watchTemplateReview");
            if (seen && accept)
                dialog->accept();
            else
                dialog->reject();
        });
        answer.start(20);
        const bool ok = tab->loadWatchTemplateFrom(path, true, true);
        answer.stop();
        return seen && ok == accept;
    };
    check("cancel keeps tab and undo", review(input, false) && tab->countGraphs() == 3
          && tab->getChart(1)->panelId() == oldId && tab->undoStack()->canUndo());
    check("review splits and accounts for both series", review(input, true) && tab->countGraphs() == 2
          && !tab->templateLoadNotes().isEmpty() && tab->getChart(0)->countSeries() == 1
          && tab->getChart(1)->countSeries() == 1 && isXYFamily(tab->getChart(1)->getVizKind()));
    tab->undoStack()->undo();
    check("old undo history removed", !tab->undoStack()->canUndo() && tab->getChart(0)->countSeries() == 1);
    PlotDocument old;
    old.panels.append(restored.panels.at(0));
    auto& property = old.panels[0].series[0].binding.y.prop;
    const auto legacy = root + "/legacy-cell.watch.xml";
    property.jx = -2;
    check("invalid negative index rejected", saveWatchTemplateFile(legacy, old) &&
          !tab->loadWatchTemplateFrom(legacy) && tab->countGraphs() == 2);
    property.jx = -1;
    check("absent legacy index cannot silently bind", saveWatchTemplateFile(legacy, old) &&
          !tab->loadWatchTemplateFrom(legacy) && !tab->templateLoadNotes().isEmpty()
          && tab->countGraphs() == 2);
    check("reject default cell", review(legacy, false) && tab->countGraphs() == 2);
    tab->setActiveChart(1);
    check("select second panel before loading one", tab->activeChartIndex() == 1);
    check("approve default cell", review(legacy, true) && tab->countGraphs() == 1
          && tab->getChart(0)->getSerie(0)->Jx == 0);
    check("replacement selects surviving panel", tab->activeChartIndex() == 0
          && tab->getChart(0) && !tab->getChart(1));
    check("return to three panels", tab->loadWatchTemplateFrom(file) && tab->countGraphs() == 3);
}

inline void schedule(UGEngineControlWidget& window, RDK::UApplication& app)
{
    QTimer::singleShot(400, &window, [&app] {
        using namespace NMSDK::Plot;
        const QString root = qEnvironmentVariable("LAYOUT_OUT");
        if (root.isEmpty() || !QDir().mkpath(root))
            std::_Exit(2);
        if (qEnvironmentVariableIsSet("NMSDK_WATCH_ARCHIVE"))
            std::_Exit(watchArchiveChecks(root, app));
        if (qEnvironmentVariableIsSet("NMSDK_WATCH_SWITCH"))
            std::_Exit(watchProjectSwitch(root, app));
        QJsonArray checks;
        auto check = [&](const QString& name, bool condition, QJsonObject detail = {}) {
            detail.insert("test", name);
            detail.insert("ok", condition);
            checks.append(detail);
            QFile log(root + "/channels.json");
            if (!log.open(QIODevice::WriteOnly) || log.write(QJsonDocument(checks).toJson()) < 0)
                std::_Exit(3);
            log.close();
            if (!condition)
                std::_Exit(4);
        };
        check("one stopped channel", app.GetProjectOpenFlag() && app.GetNumChannels() == 1
                                     && !app.IsChannelStarted(0));
        auto makeTab = [&]() {
            auto* t = new UWatchTab(nullptr, &app);
            t->resize(1270, 700);
            t->createGridLayout(1, 3);
            t->show();
            QTest::qWait(50);
            return t;
        };
        auto refresh = [](UWatchTab* tab) {
            static_cast<UVisualControllerWidget*>(tab)->AUpdateInterface();
        };
        auto* tab = makeTab();
        for (int i = 0; i < 3; ++i)
        {
            check(QStringLiteral("add %1").arg(i),
                  tab->quickAddTimeSeries(i, "PGenerator", "Output", 0, 0, i == 1 ? 1 : 0));
            auto* panel = tab->getChart(i);
            panel->setSerieStyle(0, QColor(211, 15, 126), 3, Qt::SolidLine);
            panel->setAxisYmin(-1);
            panel->setAxisYmax(1);
            panel->setFixedYRange(true);
        }
        auto* missing = tab->getChart(1)->getSerie(0);
        refresh(tab);
        check("absent channel stays offline", !missing->isOnline && !missing->data_reader
                                                && missing->count() == 0 && missing->indexChannel == 1);
        tab->showInspector(PlotInspectorPage::Series, 2);
        auto* follow = tab->findChild<QCheckBox*>("watchFollowActiveChannel");
        auto* fixed = tab->findChild<QSpinBox*>("watchFixedChannel");
        check("inspector defaults to fixed", follow && fixed && !follow->isChecked() && fixed->isEnabled());
        follow->click();
        check("explicit opt-in", tab->getChart(2)->getSerie(0)->indexChannel == FollowActiveChannel
                                 && !fixed->isEnabled());
        tab->hideInspector();

        const auto file = root + "/series.watch.xml";
        check("save", tab->saveWatchTemplateAs(file));
        PlotDocument doc;
        check("independent read", loadWatchTemplateFile(file, doc) && doc.panels.size() == 3);
        for (int i = 0; i < 3; ++i)
            check(QStringLiteral("persisted address and visibility %1").arg(i),
                  doc.panels[i].series.size() == 1 && doc.panels[i].series[0].enabled
                  && doc.panels[i].series[0].binding.channel == (i == 2 ? FollowActiveChannel : i));
        check("restore on one channel", tab->loadWatchTemplateFrom(file, true));
        refresh(tab);
        check("still unavailable", !tab->getChart(1)->getSerie(0)->isOnline
                                    && !tab->getChart(1)->getSerie(0)->data_reader);

        check("clone second channel", app.CloneChannel(0, 1) && app.GetNumChannels() == 2);
        RDK::UControllerDataReader* refs[2] = {};
        const double marker[] = {0.731, -0.417};
        for (int i = 0; i < 2; ++i)
        {
            auto env = RDK::GetEnvironmentLock(i);
            if (env)
                refs[i] = env->RegisterDataReader("PGenerator", "Output", 0, 0);
        }
        check("independent buffers", refs[0] && refs[1] && refs[0] != refs[1]);
        auto seed = [&]() {
            for (int i = 0; i < 2; ++i)
            {
                auto env = RDK::GetEnvironmentLock(i);
                check(QStringLiteral("reader %1 still valid").arg(i),
                      env && env->GetDataReader("PGenerator", "Output", 0, 0) == refs[i]);
                refs[i]->XData = {0., .25, .5};
                refs[i]->YData = {0., marker[i], marker[i]};
            }
        };
        auto verify = [&](const QString& stage, int active) {
            Core_SelectChannel(active);
            seed();
            for (int i = 0; i < 3; ++i)
            {
                const int expected = i < 2 ? i : active;
                // Export deliberately precedes the UI timer tick.
                const auto path = root + "/" + stage + QStringLiteral("-%1.png").arg(i);
                check("save PNG " + path, tab->exportChartToPath(i, path));
                const auto* s = tab->getChart(i)->getSerie(0);
                bool present = false, foreign = false;
                for (auto point : s->pointsVector())
                {
                    present |= qAbs(point.y() - marker[expected]) < 1e-8;
                    foreign |= qAbs(point.y() - marker[1 - expected]) < 1e-8;
                }
                check("channel identity", s->isOnline && s->data_reader == refs[expected]
                      && s->isVisible() && present && !foreign,
                      {{"phase", stage}, {"panel", i}, {"active", active},
                       {"address", s->indexChannel}, {"expected", marker[expected]}});
                // Inspect the exported trace, excluding the legend and axes.
                const QImage png(path);
                int positive = 0, negative = 0;
                for (int y = png.height() * 15 / 100; y < png.height() * 90 / 100; ++y)
                    for (int x = 0; x < png.width(); ++x)
                    {
                        const QColor c = png.pixelColor(x, y);
                        if (c.red() > 165 && c.green() < 65 && c.blue() > 85 && c.blue() < 165)
                        {
                            positive += y < png.height() * .42;
                            negative += y > png.height() * .63;
                        }
                    }
                check("PNG marker", expected == 0 ? positive > 8 && negative == 0
                                                  : negative > 8 && positive == 0,
                      {{"phase", stage}, {"panel", i}, {"positive", positive}, {"negative", negative}});
            }
        };
        verify("fixed0", 0);
        verify("fixed1", 1);
        verify("return0", 0);
        check("save with two channels", tab->saveWatchTemplateAs(root + "/two.watch.xml"));
        check("reopen", tab->loadWatchTemplateFrom(root + "/two.watch.xml", true));
        verify("reload1", 1);
        verify("reload0", 0);
        tab->showInspector(PlotInspectorPage::Series, 2);
        check("restored opt-in", follow->isChecked() && !fixed->isEnabled());
        follow->click();
        fixed->setValue(1);
        refresh(tab);
        check("rebind immediately", tab->getChart(2)->getSerie(0)->data_reader == refs[1]);
        fixed->setValue(77);
        auto* stale = tab->getChart(2)->getSerie(0);
        check("stale samples removed", !stale->isOnline && stale->count() == 0 && !stale->data_reader);
        tab->hideInspector();
        auto* panel = tab->getChart(2);
        panel->deleteSerie(0);
        panel->createSerieXY(FollowActiveChannel, "PGenerator", "Output", 0, 0,
                             "PGenerator", "Output", 0, 0, 0, VizKind::XYScatter);
        for (int i : {0, 1, 0})
        {
            Core_SelectChannel(i);
            seed();
            refresh(tab);
            auto* pair = panel->getSerie(0);
            check("XY axes and history", pair->data_reader == refs[i] && pair->x_data_reader == refs[i]
                  && pair->xyRing.size() == 1 && qAbs(pair->xyRing.first().x() - marker[i]) < 1e-8
                  && qAbs(pair->xyRing.first().y() - marker[i]) < 1e-8);
        }
        // Reset channel 0 without recreating either reader. Export before the
        // next timer tick, including the case where the new run already has data.
        {
            auto* time = tab->getChart(0);
            auto* pair = panel->getSerie(0);
            auto* other = tab->getChart(1)->getSerie(0);
            const auto otherPoints = other->pointsVector();
            const auto ink = [&](int chart, QString phase) {
                const auto path = root + "/reset-" + phase + QString::number(chart) + ".png";
                if (!tab->exportChartToPath(chart, path)) return -1;
                const QImage png(path);
                if (png.isNull()) return -1;
                int pixels = 0;
                for (int y = 0; y < png.height(); ++y)
                    for (int x = 0; x < png.width(); ++x) {
                        const auto c = png.pixelColor(x, y);
                        if (c.red() > 165 && c.green() < 65 && c.blue() > 85 && c.blue() < 165)
                            ++pixels;
                    }
                return pixels;
            };
            const auto sample = [&](double t, double v) {
                auto env = RDK::GetEnvironmentLock(0);
                check("reset preserves reader", env && env->GetDataReader("PGenerator", "Output", 0, 0) == refs[0]);
                refs[0]->XData = {0., t};
                refs[0]->YData = {0., v};
            };
            time->setLegendVisible(false);
            panel->setLegendVisible(false);
            panel->setSerieStyle(0, QColor(211, 15, 126), 3, Qt::SolidLine);
            pair->xyMinIntervalMs = 200;
            pair->xyMinDistance = .05;
            sample(.85, .36);
            const int timeBefore = ink(0, "before"), xyBefore = ink(2, "before");
            check("both traces visible before reset", timeBefore > 8 && xyBefore > 8
                  && pair->xyRing.size() == 2 && !otherPoints.isEmpty(),
                  {{"timeInk", timeBefore}, {"xyInk", xyBefore}, {"xyCount", pair->xyRing.size()}});
            app.ResetChannel(0);
            {
                auto env = RDK::GetEnvironmentLock(0);
                check("reset empties only channel zero", env && env->GetDataReader("PGenerator", "Output", 0, 0) == refs[0]
                      && refs[0]->XData.empty() && refs[0]->YData.empty());
            }
            const int timeAfter = ink(0, "after"), xyAfter = ink(2, "after");
            const int timeCount = time->getSerie(0)->count(), xyCount = pair->count();
            const bool cleared = pair->xyRing.isEmpty() && pair->xyLastXSimTime < 0
                                 && pair->xyLastYSimTime < 0 && pair->xyLastAcceptSimTime < 0;
            // This point would fail both gates if the previous run survived.
            sample(.01, .37);
            refresh(tab);
            const bool first = pair->xyRing.size() == 1 && pair->xyRing.first() == QPointF(.37, .37);
            sample(.02, -.4);
            refresh(tab);
            const bool gated = pair->xyRing.size() == 1 && pair->xyRing.first() == QPointF(.37, .37);
            sample(.33, -.4);
            refresh(tab);
            const int beforeRewind = pair->xyRing.size();
            // A timer can miss the empty interval and observe time going backwards.
            sample(.005, .12);
            const int rewindInk = ink(0, "rewind");
            const bool rewind = pair->count() == 1 && pair->xyRing.size() == 1
                                && pair->xyRing.first() == QPointF(.12, .12);
            check("reset isolates Watch samples and exported traces", timeAfter == 0 && xyAfter == 0
                  && timeCount == 0 && xyCount == 0 && cleared && first && gated && beforeRewind == 2
                  && rewindInk >= 0 && rewind && time->getSerie(0)->isOnline && pair->isOnline
                  && other->pointsVector() == otherPoints,
                  {{"timeInk", timeAfter}, {"xyInk", xyAfter}, {"timeCount", timeCount},
                   {"xyCount", xyCount}, {"cleared", cleared}, {"first", first}, {"gated", gated},
                   {"beforeRewind", beforeRewind}, {"rewind", rewind}, {"otherKept", other->pointsVector() == otherPoints}});
            // A hidden tab may reopen at the same timestamp as the previous run.
            tab->hide();
            app.ResetChannel(0);
            sample(.005, -.31);
            tab->show();
            refresh(tab);
            check("hidden Watch reset at identical timestamp", pair->xyRing.size() == 1
                  && pair->xyRing.first() == QPointF(-.31, -.31) && other->pointsVector() == otherPoints);
            pair->xyMinIntervalMs = 0;
            pair->xyMinDistance = 0;
        }
        templateAndWindowChecks(tab, root, check);
        // Deleting an explicit or following series must release its own address only.
        for (int i = 0; i < 3; ++i)
            tab->getChart(i)->deleteSerie(0);
        for (int i = 0; i < 2; ++i)
        {
            auto env = RDK::GetEnvironmentLock(i);
            check("control still registered", env && env->GetDataReader("PGenerator", "Output", 0, 0) == refs[i]);
            env->UnRegisterDataReader("PGenerator", "Output", 0, 0);
        }
        legacyAndInteractionChecks(tab, check);
        // A temporary numeric property on the disposable model exercises a
        // real vector reader. No simulation steps or project save are needed.
        using VectorProperty = RDK::UProperty<RDK::MDVector<double>, RDK::UContainer, ptPubParameter>;
        std::unique_ptr<VectorProperty> sampleVector;
        {
            auto model = RDK::GetModelLock<RDK::UContainer>(0);
            auto generator = model->GetComponentL("PGenerator", true);
            sampleVector.reset(new VectorProperty("WatchVectorFixture", generator));
            *sampleVector = RDK::MDVector<double>(3, 0.25);
        }
        auto* restored = makeTab();
        PlotDocument indexDoc;
        PlotPanel indexPanel;
        auto addCell = [&](QString name, int row, int col) {
            PlotSeries s;
            s.binding.y = {DataRoleKind::Property, {"PGenerator", name, row, col}};
            indexPanel.series.append(s);
        };
        addCell("Frequency", 0, 0);
        addCell("WatchVectorFixture", 1, 0);
        addCell("Frequency", 1, 0);
        addCell("Frequency", 0, 1);
        addCell("WatchVectorFixture", 1, 1);
        indexDoc.panels.append(indexPanel);
        const auto cellsFile = root + "/cells.watch.xml";
        check("restore exact cell addresses", saveWatchTemplateFile(cellsFile, indexDoc)
            && restored->loadWatchTemplateFrom(cellsFile) && restored->getChart(0)->countSeries() == 5);
        refresh(restored);
        for (int i = 0; i < 5; ++i)
        {
            auto* s = restored->getChart(0)->getSerie(i);
            check("restored scalar or vector cell", s->isOnline == (i < 2) && (s->data_reader != nullptr) == (i < 2),
                  {{"row", s->Jx}, {"col", s->Jy}, {"property", s->nameProperty},
                   {"online", s->isOnline}, {"reader", s->data_reader != nullptr}});
        }
        delete restored;
        check("done", true);
        std::_Exit(0);
    });
}
} // namespace structural_test
