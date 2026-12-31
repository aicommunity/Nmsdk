#pragma once
#include "Scenario.h"
#include <QtWidgets>
namespace scenarios {
using Factory = std::function<std::unique_ptr<IScenario>()>;
class ScenarioRegistry {
public:
    QVector<ScenarioDescriptor> items;
    std::map<QString,Factory> factories;
    void add(ScenarioDescriptor d,Factory factory);
};
class ScenarioSelectionDialog : public QDialog {
public:
    ScenarioSelectionDialog(const ScenarioRegistry&,QString,QWidget* parent=nullptr);
    QString selection() const;
    bool direct() const;
protected:
    void resizeEvent(QResizeEvent*) override;
    bool eventFilter(QObject*,QEvent*) override;
private:
    QVector<ScenarioDescriptor> items;
    QVector<QAbstractButton*> cards;
    QGridLayout* grid;
    QScrollArea* scroll;
    QLabel* caption;
    QCheckBox* remember;
    int index=0,columns=0;
    void select(int i,bool focus);
};
class ScenarioController : public QObject {
    QSettings settings{qApp->property("uiTestIni").toString().isEmpty()
                           ? QSettings::NativeFormat : QSettings::IniFormat,
                       QSettings::UserScope,"NeuroModeler",QCoreApplication::applicationName()};
    std::map<QString,std::unique_ptr<IScenario>> instances;
    std::map<QString,QPointer<QWidget>> lastFocus;
#ifdef NMSDK_GUI_PRESENCE
    std::map<QString,QPointer<QMainWindow>> activatedWindows;
#endif
    QString current;
    bool switching=false;
    void installMenu(IScenario*,QString id);
public:
    ScenarioRegistry registry;
    // A cold-start chooser has no parent window with a help scope.
    std::function<void(QDialog&)> installStartupHelp;
    std::function<void()> requestExit;
    std::function<bool()> allowSwitch;
    bool start(QString id,QString config={},bool force=false,bool persist=true,UComponentGuiContext component={});
    void change(QString id={});
    bool canExit();
    QMainWindow* activeWindow();
#ifdef NMSDK_GUI_PRESENCE
    bool isSwitching() const {return switching;}
    QJsonObject windowSnapshot() const;
#endif
};
QString local(const char* ru,const char* en);
void designerArt(QPainter&,QRectF);
}
