#pragma once
// Qt-only part of Registry.cpp. The widget gets the actual DragEnter and Drop
// payload of the selected class. No system pointer, user desktop or project.
#include "UComponentLinksWidget.h"
#include "UModernDiagramWidget.h"
#include "UModernDiagramView.h"
#include <QDataStream>
#include <QDragEnterEvent>
#include <QDropEvent>
#include <QMimeData>
#include <QPushButton>
#include <QTreeWidget>

namespace {
void insertFromPalette(UClassesListWidget& list, UModernDiagramView& view,
                       const QString& type, const QPoint& point) {
    auto* search = list.findChild<QLineEdit*>("lineEditSearch");
    auto* names = list.findChild<QListWidget*>("listWidgetStorageByName");
    check(search && names && search->isVisible(), "class selector widgets");
    search->setText(type);
    QApplication::processEvents();
    check(names->isVisible() && names->count() == 1, "class search");
    names->setCurrentRow(0);
    check(list.selctedClass() == type, "selected class");
    if (type == "NCoursePulse" && QCoreApplication::arguments().size() == 2)
        check(list.grab().save(QCoreApplication::arguments().at(1)), "cannot save image");

    // Same MIME type and serialization as UClassesListWidget::dragEvent.
    QByteArray bytes;
    QDataStream stream(&bytes, QIODevice::WriteOnly);
    stream << list.selctedClass();
    QMimeData data;
    data.setData("Component", bytes);
    QDragEnterEvent enter(point, Qt::CopyAction, &data, Qt::LeftButton, Qt::NoModifier);
    QApplication::sendEvent(view.viewport(), &enter);
    check(enter.isAccepted(), "diagram refused component drag");
    QDropEvent drop(QPointF(point), Qt::CopyAction, &data, Qt::LeftButton, Qt::NoModifier);
    QApplication::sendEvent(view.viewport(), &drop);
    check(drop.isAccepted(), "diagram refused component drop");
    QApplication::processEvents();
}

void connectPorts(UApplication& app, const QString& source, const QString& sink) {
    UComponentLinksWidget form(nullptr, &app);
    form.initWidget(source, sink);
    form.resize(800, 480);
    form.show();
    QApplication::processEvents();
    auto pick = [&](const char* name, const QString& port) {
        auto* tree = form.findChild<QTreeWidget*>(name);
        check(tree && tree->isVisible(), "link tree");
        const auto matches = tree->findItems(port, Qt::MatchExactly | Qt::MatchRecursive);
        check(matches.size() == 1 && matches.front()->parent(), "port");
        tree->setCurrentItem(matches.front());
    };
    pick("treeWidgetOutputs", "Output");
    pick("treeWidgetInputs", "InputMatrixData");
    auto* create = form.findChild<QPushButton*>("pushButtonCreateLink");
    check(create && create->isVisible() && create->isEnabled(), "create link action");
    create->click();
    QApplication::processEvents();
    form.unInit();

    auto model = GetModelLock<UNet>(0);
    check(bool(model), "connected model");
    UStringLinksList links;
    model->GetLinks(links, model.Get());
    check(links.size() == 1, "one output link expected");
    const auto& link = links.GetData()[0];
    check(link.Item.Id == source.toStdString() && link.Item.Name == "Output" &&
          link.Connector.size() == 1 && link.Connector.front().Id == sink.toStdString() &&
          link.Connector.front().Name == "InputMatrixData", "wrong project endpoints");
}

void palette(UApplication& app, const QString& folder) {
    check(QDir().mkpath(folder), "new project directory");
    // CreateProject requires an empty directory, including no prior Interface.xml.
    check(app.CreateProject(
          QDir::toNativeSeparators(folder + "/project.ini").toLocal8Bit().constData(), "Model"),
          "create isolated project");
    check(app.GetProjectOpenFlag() && app.GetNumChannels() == 1 && !app.IsChannelStarted(0) &&
          QDir(QString::fromLocal8Bit(app.GetProjectPath().c_str())).canonicalPath() ==
          QDir(folder).canonicalPath(), "expected one local, stopped channel");
    {
        UClassesListWidget list(nullptr, &app);
        auto* tabs = list.findChild<QTabWidget*>("tabWidget");
        check(tabs, "class tabs");
        tabs->setCurrentIndex(0);
        list.resize(440, 300);
        list.show();
        UModernDiagramWidget diagram;
        diagram.SetApplication(&app);
        diagram.resize(800, 520);
        diagram.show();
        diagram.Reload();
        QApplication::processEvents();
        UModernDiagramView* view = nullptr;
        for (auto* candidate : diagram.findChildren<QGraphicsView*>())
            if (auto* current = dynamic_cast<UModernDiagramView*>(candidate)) view = current;
        check(view && view->isVisible(), "missing model view");
        insertFromPalette(list, *view, "NCoursePulse", QPoint(140, 180));
        insertFromPalette(list, *view, "UStatisticDoubleMatrix", QPoint(470, 180));
        QString source, sink;
        {
            auto model = GetModelLock<UNet>(0);
            check(model && model->GetNumComponents() == 2, "two components expected");
            auto pulse = dynamic_pointer_cast<NMSDK::NCoursePulse>(model->GetComponentByIndex(0));
            auto recorder = model->GetComponentByIndex(1);
            check(pulse && recorder && recorder->GetCompClassName() == "UStatisticDoubleMatrix",
                  "unexpected classes in model");
            check(pulse->StartTick.GetData() == 0 && pulse->WidthTicks.GetData() == 1 &&
                  pulse->PeriodTicks.GetData() == 4 && pulse->Amplitude.GetData() == 1.,
                  "new component defaults");
            source = QString::fromLocal8Bit(pulse->GetName().c_str());
            sink = QString::fromLocal8Bit(recorder->GetName().c_str());
        }
        check(!source.isEmpty() && !sink.isEmpty() && source != sink, "component names");
        connectPorts(app, source, sink);
    }
    check(!app.IsChannelStarted(0) && app.CloseProject(), "close isolated project");
    std::cout << "Palette: NCoursePulse.Output -> UStatisticDoubleMatrix.InputMatrixData\n";
}
} // namespace
