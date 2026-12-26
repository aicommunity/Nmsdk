#pragma once
// Qt acceptance driver. Use a disposable one-channel copy of Fig5 or a model
// containing PGenerator.Output[0,0]. No model steps or changes to the source files.
// Build through the GUI layout probe driver with this header as the layout hook.
#include "UWatchTab.h"
#include "UWatchSerie.h"
#include "../../../Rdk/Core/Engine/UController.h"
#include "Plot/PlotSettingsSidePanel.h"
#include "Plot/WatchTemplateStore.h"
#include <rdk_init.h>
#include <QCheckBox>
#include <QDir>
#include <QFile>
#include <QImage>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSpinBox>
#include <QTest>
#include <QTimer>
#include <cstdlib>

namespace structural_test {
inline void schedule(UGEngineControlWidget& window, RDK::UApplication& app)
{
    QTimer::singleShot(400, &window, [&app] {
        using namespace NMSDK::Plot;
        const QString root = qEnvironmentVariable("LAYOUT_OUT");
        if (root.isEmpty() || !QDir().mkpath(root))
            std::_Exit(2);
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
        // Deleting an explicit or following series must release its own address only.
        for (int i = 0; i < 3; ++i)
            tab->getChart(i)->deleteSerie(0);
        for (int i = 0; i < 2; ++i)
        {
            auto env = RDK::GetEnvironmentLock(i);
            check("control still registered", env && env->GetDataReader("PGenerator", "Output", 0, 0) == refs[i]);
            env->UnRegisterDataReader("PGenerator", "Output", 0, 0);
        }
        check("done", true);
        std::_Exit(0);
    });
}
} // namespace structural_test
