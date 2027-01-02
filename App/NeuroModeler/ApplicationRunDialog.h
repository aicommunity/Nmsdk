#pragma once

#include <QDialog>
#include <QJsonObject>
#include <QSet>
#include <QTimer>
#include <functional>
#include <memory>

class QCheckBox;
class QComboBox;
class QLabel;
class QLineEdit;
class QProgressBar;
class QPushButton;
class QHBoxLayout;
class UGEngineControlWidget;

namespace NMSDK::portal {

class ApplicationFiles;
class DesignerExperiment;

// The dialog is owned by the Designer. Both input surfaces address the
// same session via DesignerCommands. There is no console or queue job here.
class ApplicationRunDialog final : public QDialog {
public:
    using Command = std::function<QJsonObject(QJsonObject)>;
    ApplicationRunDialog(UGEngineControlWidget& host,Command command);
    ~ApplicationRunDialog() override;

    bool active() const;
    bool busy() const { return changing_ || confirming_; }
    bool confirmExit(const std::function<bool()>& review);
    void shutdown();
    QJsonObject status() const;
    QJsonObject begin(const QJsonObject& source,const QString& label,bool window,bool interactive=false,
                      const QString& replayOf={},const QString& originalReceipt={});
    QJsonObject control(const QJsonObject& request,bool window);

protected:
    void reject() override;
    void closeEvent(QCloseEvent* event) override;
    bool eventFilter(QObject* object,QEvent* event) override;

private:
    void showPanel();
    void refresh();
    void render();
    void renderStimuli();
    void editStimulus();
    void clearStimulus();
    bool stimulusValues(int& tick,double& value) const;
    QJsonObject stimulate(const QJsonObject& request,bool window);
    void readJournal();
    void report(const QString& error);
    void start(bool replay);
    void send(const QString& action);
    void advance();
    void schedule();
    void publish();
    void recordAction(const QString& command,bool window);
    QJsonObject accepted() const;
    void setGuarded(bool guarded);

    UGEngineControlWidget& host_;
    Command command_;
    QTimer batch_;
    bool changing_=false,confirming_=false,closing_=false;
    std::unique_ptr<DesignerExperiment> engine_;
    std::unique_ptr<ApplicationFiles> files_;
    QJsonObject review_, run_;
    QSet<QString> commands_;
    QString draftControl_;
    QString reviewLabel_, runLabel_;
    QHBoxLayout *controls_,*links_;
    QLabel *project_,*condition_,*state_,*origin_,*note_,*path_;
    QProgressBar* progress_;
    QCheckBox* interactive_;
    QWidget *stimulus_,*inputs_;
    QLabel *scheduled_,*applied_,*unconfirmed_;
    QComboBox* changes_;
    QLineEdit *tick_,*amplitude_;
    QPushButton *stimulate_,*reviewDraft_;
    QPushButton *start_,*replay_,*resume_,*pause_,*cancel_,*refresh_,*exit_,*folder_,*copyReference_;
};

} // namespace NMSDK::portal
