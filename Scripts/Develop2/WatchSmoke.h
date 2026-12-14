#pragma once
// Only used by the opt-in diagnostic executable on a disposable project.
#include "UWatch.h"
#include "UWatchSerie.h"
#include "UStyleManager.h"
#include <QTextStream>
#include <QTabWidget>
#include <QTimer>
#include <QFile>
#include <QApplication>
#include <algorithm>

namespace Develop2Test {
inline int verifyWatch(UWatch *watch, const QDir &out)
{
    auto *tab = watch->watchTabAt(1);
    if (!tab || tab->countGraphs() < 2 || !tab->undoStack()) return 61;
    QFile file(out.filePath("watch.tsv"));
    if (!file.open(QIODevice::WriteOnly)) return 62;
    QTextStream log(&file);
    log.setRealNumberPrecision(17);
    log << "component\tproperty\tstart\tend\treader\tmin\tmax\tpoints\tmin_plot\tmax_plot\n";
    for (int i = 0; i < tab->countGraphs(); ++i) {
        auto *chart = tab->getChart(i);
        if (!chart || chart->countSeries() < (i == 0 ? 2 : 1)) return 63;
        const auto color = UStyleManager::instance()->getChartTitleColor();
        auto *view = chart->findChild<QChartView *>();
        if (!view || view->chart()->legend()->labelBrush().color() != color) return 73;
        for (auto *axis : view->chart()->axes())
            if (axis->titleBrush().color() != color) return 74;
        for (int j = 0; j < chart->countSeries(); ++j) {
            auto *s = chart->getSerie(j);
            auto env = RDK::GetEnvironmentLock(s->indexChannel);
            if (!env) return 64;
            auto *r = env->GetDataReader(s->nameComponent.toStdString(), s->nameProperty.toStdString(),
                                         qMax(0, s->Jx), qMax(0, s->Jy));
            if (!r || r->XData.empty() || r->XData.size()!=r->YData.size() || !s->count())
                return 65;
            double lo = s->at(0).y(), hi = lo;
            for (int k = 1; k < s->count(); ++k) {
                lo = qMin(lo, s->at(k).y());
                hi = qMax(hi, s->at(k).y());
            }
            const auto limits = std::minmax_element(r->YData.begin(), r->YData.end());
            log << s->nameComponent << '\t' << s->nameProperty << '\t' << r->XData.front() << '\t'
                << r->XData.back() << '\t' << r->YData.size() << '\t' << *limits.first << '\t'
                << *limits.second << '\t' << s->count() << '\t' << lo << '\t' << hi << '\n';
        }
    }
    log.flush();
    if (!watch->grab().save(out.filePath("watch.png")) ||
        !tab->exportChartToPath(0, out.filePath("panel.png"))) return 66;
    const auto path = out.filePath("template.xml");
    if (!tab->saveWatchTemplateAs(path)) return 67;
    const int count = tab->getChart(0)->countSeries();
    const auto enabled = [tab]() { return tab->getChart(0)->isSerieEnabled(0); };
    if (!enabled()) return 68;
    tab->pushSerieEnabledUndo(0, 0, false);
    if (enabled()) return 69;
    tab->undoStack()->undo();
    if (!enabled()) return 70;
    tab->undoStack()->redo();
    if (enabled()) return 71;
    if (!tab->loadWatchTemplateFrom(path) || !enabled() ||
        tab->getChart(0)->countSeries() != count) return 72;
    return 0;
}

inline void watchSmoke(QWidget &window)
{
    const QDir out(qEnvironmentVariable("NMSDK_TEST_WATCH"));
    auto *poll = new QTimer(&window);
    QObject::connect(poll, &QTimer::timeout, &window, [poll, out]() {
        {
            auto env = RDK::GetEnvironmentLock(0);
            if (!env || !env->IsCalcFinished()) return;
        }
        poll->stop();
        RDK::UIVisualControllerStorage::UpdateInterface(true);
        for (auto *w : QApplication::allWidgets()) {
            auto *watch = qobject_cast<UWatch *>(w);
            if (!watch || watch->watchTabCount() < 2) continue;
            watch->show();
            for (auto *tabs : watch->findChildren<QTabWidget *>())
                if (tabs->count() == 2) tabs->setCurrentIndex(1);
            QTimer::singleShot(900, watch, [watch, out]() {
                RDK::UIVisualControllerStorage::UpdateInterface(true);
                QApplication::exit(verifyWatch(watch, out));
            });
            return;
        }
        QApplication::exit(60);
    });
    poll->start(750);
}
} // namespace Develop2Test
