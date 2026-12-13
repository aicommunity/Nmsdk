#pragma once
// Test-only adapter for isolated copies of projects. Never part of a default build.
#include "UModernDiagramWidget.h"
#include "EditorCapture.h"
#include <QTabWidget>
#include <QTextBrowser>
#include <QTextBlock>
#include <QFile>

namespace EducationTest {
template<typename Application>
void capture(Application &application, QWidget &window) {
    const QString path = qEnvironmentVariable("NMSDK_EDUCATION_CAPTURE");
    if (path.isEmpty() || !QDir(path).exists()) return;
    window.showNormal();
    window.resize(1600, 960);
    auto *monitor = new QTimer(&window);
    QObject::connect(monitor, &QTimer::timeout, &window, [&application, &window, path, monitor]() {
        if (!application.GetProjectOpenFlag()) { QApplication::exit(11); return; }
        const bool save = qEnvironmentVariableIsSet("NMSDK_EDUCATION_SAVE_COPY");
        if (!save) {
            auto env = RDK::GetEnvironmentLock(0);
            if (!env || !env->IsCalcFinished()) return;
        }
        monitor->stop();
        RDK::UIVisualControllerStorage::UpdateInterface(true);
        if (save && !application.SaveProject()) {
            QApplication::exit(12);
            return;
        }
        if (qEnvironmentVariableIsSet("NMSDK_EDUCATION_EDITOR")) {
            QTimer::singleShot(400, &window, [path, &application, save]() {
                int rc=editorCheck(path);
                if(!rc && save && qEnvironmentVariableIsSet("NMSDK_EDUCATION_MATRIX_VALUE")
                   && !application.SaveProject()) rc=57;
                QApplication::exit(rc);
            });
            return;
        }
        if (qEnvironmentVariableIsSet("NMSDK_EDUCATION_DESCRIPTION")) {
            for (auto *widget : QApplication::allWidgets()) {
                if (widget->metaObject()->indexOfSlot("actionProjectDescription()") < 0) continue;
                if (QMetaObject::invokeMethod(widget, "actionProjectDescription", Qt::DirectConnection)) break;
            }
            QTimer::singleShot(400, &window, [path]() {
                QDir out(path);
                for (auto *widget : QApplication::allWidgets()) {
                    if (widget->accessibleName() != "UProjectDescriptionWindow" || !widget->isVisible()) continue;
                    auto *view = widget->findChild<QTextBrowser*>();
                    if (!view || !view->isVisible()) continue;
                    QFile file(out.filePath("description.txt"));
                    if (!file.open(QIODevice::WriteOnly)) break;
                    file.write(view->toPlainText().toUtf8());
                    for (auto b = view->document()->begin(); b.isValid(); b = b.next())
                        for (auto f = b.begin(); !f.atEnd(); ++f) {
                            const auto href = f.fragment().charFormat().anchorHref();
                            if (!href.isEmpty()) file.write("\n" + href.toUtf8());
                        }
                    QApplication::exit(widget->grab().save(out.filePath("description.png")) ? 0 : 14);
                    return;
                }
                QApplication::exit(15);
            });
            return;
        }
        for (auto *diagram : window.findChildren<UModernDiagramWidget*>())
            diagram->FitToView();
        for (auto *widget : QApplication::allWidgets()) {
            if (!widget->inherits("UWatch")) continue;
            widget->resize(1360, 760);
            widget->show();
            for (auto *tabs : widget->findChildren<QTabWidget*>())
                if (tabs->count() == 2) tabs->setCurrentIndex(1);
        }
        QTimer::singleShot(900, &window, [&window, path]() {
            QDir out(path);
            window.grab().save(out.filePath("window.png"));
            int i=0;
            for (auto *diagram : window.findChildren<UModernDiagramWidget*>())
                if (diagram->isVisible())
                    diagram->grab().save(out.filePath(QString("scheme%1.png").arg(++i)));
            for (auto *widget : QApplication::allWidgets())
                if (widget->inherits("UWatch") && widget->isVisible())
                    widget->grab().save(out.filePath("watch.png"));
            QApplication::exit(i ? 0 : 13);
        });
    });
    monitor->start(750);
}
} // namespace EducationTest
