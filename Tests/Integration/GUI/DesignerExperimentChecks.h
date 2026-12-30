#pragma once

#include "../../../App/NeuroModeler/DesignerExperiment.h"
#include "../../../App/ResearchPortal/Fig5Model.h"

namespace designer_test {

template<class Check, class Announce>
void experiment(UGEngineControlWidget& w, RDK::UApplication& app, const QDir& folder, Check check, Announce announce)
{
    using Run=NMSDK::portal::DesignerExperiment;
    using Phase=Run::Phase;
    using NMSDK::portal::fig5ModelDigest;
    const auto data=[] { return QString::fromLocal8Bit(RDK::GetEnvironmentLock(0)->GetCurrentDataDir().c_str()); };
    const auto original=data();
    const auto clock=[] { return RDK::GetEnvironmentLock(0)->GetTime().GetTime(); };
    const auto previous=[&]{
        const QDir logs(QString::fromLocal8Bit(app.GetProjectPath().c_str())+"/StatisticLog");
        if (logs.entryList(QDir::Files).size()!=3) return false;
        for (const auto& name: {"CSNM","IaF","PGenerator"}) {
            QFile f(logs.filePath(QString::fromLatin1(name)+".Output.txt"));
            if (!f.open(QIODevice::ReadOnly) || f.readAll()!=QByteArray(name)+"-old\n") return false;
        }
        return true;
    };
    check(!original.isEmpty() && previous(),"previous user recordings");
    const auto set=[&](const char* component, const char* property, const char* value) {
        check(MModel_SetComponentPropertyValue(0,component,property,value)==RDK_SUCCESS,
              QString::fromLatin1(component)+'.'+property+'='+value);
    };
    const auto begin=[&](Run& run,double amp) {
        const auto reviewed=fig5ModelDigest();
        const bool ok=run.prepare(w,{amp},reviewed);
        check(ok && run.phase()==Phase::Paused && !run.ticks() && run.trace().isEmpty() &&
              clock()==0 && data()!=original && fig5ModelDigest()==reviewed && previous(),
              "paused after native reset "+run.error());
    };
    const auto reach=[&](Run& run, quint64 end) {
        check(run.resume() && !run.resume() && !run.advance(0),"resume once");
        while (run.ticks()<end) {
            const auto before=run.ticks();
            const auto ok=run.advance(end-before);
            if (!ok || run.ticks()<=before || run.ticks()>end || run.ticks()-before>64)
                check(false,QString("batch at %1 %2").arg(before).arg(run.error()));
            QCoreApplication::processEvents(QEventLoop::AllEvents,2);
        }
        check(clock()==end*125 && quint64(run.trace().size())==end*72 && previous(),
              QString("real model tick %1, intact old logs").arg(end));
        if (end<Run::target) {
            check(run.pause() && !run.pause() && !run.advance() && run.phase()==Phase::Paused,
                  "paused between native steps");
            QTest::qWait(30);
            check(clock()==end*125 && run.ticks()==end,"stable paused model time");
        }
    };
    const auto complete=[&](double amp, const QString& file) {
        const auto signature=w.projectSignature();
        const auto dirty=w.hasUnsavedModelChanges();
        Run run;
        begin(run,amp);
        check(!run.advance() && !run.pause(),"no implicit step while paused");
        const auto temporary=data();
        Run conflict;
        check(!conflict.prepare(w,{amp},fig5ModelDigest()) && data()==temporary,"single owner during pause");
        reach(run,804);
        check(QDir(temporary+"/StatisticLog").entryList(QDir::Files).size()==3,"private recorder streams");
        reach(run,3199);
        reach(run,3200);
        check(run.phase()==Phase::Completed && !run.cancel() && !run.resume() && !run.advance() &&
              !run.prepare(w,{amp},fig5ModelDigest()),"last tick wins, session cannot be reused");
        check(data()==original && !QFileInfo::exists(temporary) && previous() &&
              w.projectSignature()==signature && dirty==w.hasUnsavedModelChanges(),
              "finished with original directory, settings and dirty flag");
        QFile f(folder.filePath(file));
        check(f.open(QIODevice::WriteOnly|QIODevice::NewOnly) && f.write(run.trace())==run.trace().size() &&
              f.flush(),file);
    };
    complete(1.,"original.bin");
    const auto originalHash=fig5ModelDigest();
    set("CSNM","Gain","0.125");
    Run unsupported;
    check(!unsupported.prepare(w,{1.},fig5ModelDigest()) && unsupported.phase()==Phase::Failed &&
          clock()==400000 && data()==original && previous(),"reject different model before reset");
    set("CSNM","Gain","0.3");
    set("PGenerator","Amplitude","0.5");
    Run stale;
    check(!stale.prepare(w,{0.5},originalHash) && stale.phase()==Phase::Failed &&
          clock()==400000 && data()==original && previous(),"reject stale review before reset");
    check(w.hasUnsavedModelChanges(),"changed amplitude remains unsaved");
    complete(0.5,"edited.bin");

    Run zero;
    begin(zero,0.5);
    check(zero.cancel() && !zero.resume() && !zero.advance() && zero.phase()==Phase::Cancelled &&
          !clock() && data()==original && previous(),"cancel before first tick");
    Run partial;
    begin(partial,0.5);
    reach(partial,805);
    QFile edited(folder.filePath("edited.bin"));
    check(edited.open(QIODevice::ReadOnly),"open comparison trace");
    check(partial.cancel() && partial.ticks()==805 && partial.trace()==edited.read(805*72) &&
          partial.phase()==Phase::Cancelled && !partial.resume() &&
          !partial.advance() && previous() && data()==original && clock()==805*125,
          "cancel during first pulse preserves last step");
    Run changed;
    begin(changed,0.5);
    reach(changed,7);
    set("PGenerator","Amplitude","0.25");
    set("PGenerator","Amplitude","0.5");
    check(!changed.resume() && changed.phase()==Phase::Failed && changed.ticks()==7 &&
          data()==original && previous(),"detect A-B-A while paused");
    Run reset;
    begin(reset,0.5);
    app.ResetChannel(0);
    check(!reset.resume() && reset.phase()==Phase::Failed && data()==original && previous(),
          "detect foreign reset even at zero");
    Run componentReset;
    begin(componentReset,0.5);
    reach(componentReset,2);
    check(MEnv_Reset(0,"CSNM")==RDK_SUCCESS && clock()==250 && !componentReset.resume() &&
          componentReset.phase()==Phase::Failed && data()==original && previous(),
          "detect reset of one neuron at unchanged model time");
    Run foreignStep;
    begin(foreignStep,0.5);
    reach(foreignStep,2);
    check(MEnv_Calculate(0,"CSNM")==RDK_SUCCESS && clock()==250 && !foreignStep.resume() &&
          foreignStep.phase()==Phase::Failed && data()==original && previous(),
          "detect extra calculation of one neuron at unchanged model time");
    Run skipped;
    begin(skipped,0.5);
    reach(skipped,804);
    check(skipped.resume(),"resume inside pulse");
    RDK::GetModelLock(0)->ForceSkipComponentCalculation();
    check(!skipped.advance(1) && skipped.phase()==Phase::Failed && clock()==805*125 &&
          skipped.ticks()==804 && skipped.trace().size()==804*72 && data()==original && previous(),
          "reject repeated output when all children skipped a step inside pulse");
    Run duplicated;
    begin(duplicated,0.5);
    check(duplicated.resume(),"resume before forced repeat");
    RDK::GetModelLock(0)->ForceComponentReCalculation();
    check(!duplicated.advance(1) && duplicated.phase()==Phase::Failed && clock()==125 &&
          !duplicated.ticks() && duplicated.trace().isEmpty() && data()==original && previous(),
          "reject repeated component within one model step");
    Run extra;
    begin(extra,0.5);
    const auto step=app.GetEngineControl()->StepModelChannels(0);
    check(step==RDK::UEngineControl::ModelStepResult::Advanced && !extra.resume() &&
          extra.phase()==Phase::Failed && extra.trace().isEmpty() && data()==original && previous(),
          "reject unrecorded external tick");
    Run redirected;
    begin(redirected,0.5);
    RDK::GetEnvironmentLock(0)->SetCurrentDataDir(original.toLocal8Bit().toStdString());
    check(!redirected.resume() && redirected.phase()==Phase::Failed && clock()==0 &&
          data()==original && previous(),"reject lost recorder isolation before step");
    Run running;
    begin(running,0.5);
    check(running.resume() && running.advance(1) && running.cancel() && !running.advance() &&
          running.phase()==Phase::Cancelled && clock()==125 && previous() && data()==original,
          "cancel after one live step");
    {
        Run abandoned;
        begin(abandoned,0.5);
        check(abandoned.resume() && abandoned.advance(1),"destroy active session");
    }
    check(data()==original && previous(),"restore on destruction");
    Run later;
    begin(later,0.5);
    check(later.resume() && later.advance(1) && later.ticks()==1 && later.cancel() &&
          data()==original && previous(),"fresh observers after destruction");
    check(true,"PASS");
    announce("steps-complete");
}

} // namespace designer_test
