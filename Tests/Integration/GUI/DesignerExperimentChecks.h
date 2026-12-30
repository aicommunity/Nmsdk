#pragma once

#include "../../../App/NeuroModeler/DesignerExperiment.h"
#include "../../../App/ResearchPortal/DesignerSource.h"
#include "../../../App/ResearchPortal/Fig5Amplitude.h"
#include "../../../App/ResearchPortal/Fig5Model.h"
#include "../../../Rdk/Core/Engine/ProjectRevision.h"
#include <QUuid>

namespace designer_test {

template<class Check, class Announce>
void experiment(UGEngineControlWidget& w, RDK::UApplication& app, const QDir& folder, Check check, Announce announce)
{
    using Run=NMSDK::portal::DesignerExperiment;
    using Phase=Run::Phase;
    using NMSDK::portal::Actor;
    using NMSDK::portal::Fig5Command;
    using NMSDK::portal::readFig5Amplitude;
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
        const auto edits=RDK::ProjectRevision::edits();
        const auto signature=run.journal() ? w.projectSignature() : QByteArray{};
        check(run.resume() && !run.resume() && !run.advance(0),"resume once");
        while (run.ticks()<end) {
            const auto before=run.ticks();
            const auto ok=run.advance(end-before);
            if (!ok || run.ticks()<=before || run.ticks()>end || run.ticks()-before>64)
                check(false,QString("batch at %1 %2").arg(before).arg(run.error()));
            if (const auto* journal=run.journal()) {
                const auto& source=journal->record().initial.source;
                if (journal->completedTicks()!=run.ticks() || quint64(run.trace().size())!=run.ticks()*72 ||
                    readFig5Amplitude()!=source.value("amplitude").toDouble() ||
                    RDK::ProjectRevision::edits()!=edits || w.projectSignature()!=signature ||
                    w.hasUnsavedModelChanges()!=source.value("dirty").toBool())
                    check(false,"temporary Fig5 settings escaped into the event loop");
            }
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
    // Archive storage is tested separately. Bind a private interactive
    // request to this real Qt process and the model currently under review.
    quint64 sequence=100;
    const auto request=[&](double value) {
        using namespace NMSDK::portal;
        const auto uuid=[] { return QUuid::createUuid().toString(QUuid::WithoutBraces); };
        ExperimentRecord r;
        r.initial.experiment="project:variant:Fig5";
        r.initial.snapshotSha256=QString(64,'a');
        r.initial.engineSha256=QString(64,'b');
        auto& source=r.initial.source;
        source={{"id","37"},{"pid",QString::number(QCoreApplication::applicationPid())},
                {"command",uuid()},{"project",uuid()},{"revision",uuid()},{"channel",uuid()},
                {"amplitude",value},{"dirty",w.hasUnsavedModelChanges()},{"modelSha256",fig5ModelDigest()}};
        r.run={++sequence,2,{designer::sourceId(source,"project"),designer::sourceId(source,"revision")},
               {3,37},Interface::Window,Execution::Application,ExperimentMode::Interactive,{}};
        r.channels={{designer::sourceId(source,"channel"),8000.,{{"PGenerator","Amplitude","1"}},3200}};
        return r;
    };
    const auto change=[](const Run& run,quint64 id,quint64 tick,double value,Actor actor) {
        const auto& r=run.journal()->record();
        return Fig5Command{id,r.run.runId,r.channels.front().channelId,actor,{"PGenerator","Amplitude","1"},tick,value};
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
    {
        const auto signature=w.projectSignature();
        const auto edits=RDK::ProjectRevision::edits();
        const auto input=request(1.);
        const auto digest=fig5ModelDigest();
        auto bad=input;
        bad.initial.source.insert("modelSha256",QString(64,'f'));
        Run refused;
        check(!refused.prepare(w,{1.},digest,&bad) && clock()==400000 && previous() && data()==original,
              "wrong interactive review refused before reset");
        Run run;
        QString error;
        check(run.prepare(w,{1.},digest,&input) && run.journal() && run.phase()==Phase::Paused,
              "native interactive pause at zero");
        reach(run,800);
        const auto first=change(run,94,800,.25,Actor::Window);
        auto altered=first;
        altered.actor=Actor::Browser;
        check(run.schedule(first,error) && run.schedule(first,error) && !run.schedule(altered,error) &&
              error=="command_conflict" && run.journal()->commandCount()==1,"idempotent native schedule");
        check(run.schedule(change(run,91,800,.75,Actor::Browser),error) &&
              run.schedule(change(run,92,801,.5,Actor::Browser),error) &&
              run.schedule(change(run,93,802,.5,Actor::Window),error) && run.journal()->record().changes.empty(),
              "scheduled edits are not yet applied");
        reach(run,801);
        check(!run.schedule(change(run,95,800,.125,Actor::Window),error) && error=="schedule_late" &&
              run.journal()->record().changes.size()==2 && readFig5Amplitude()==1.,
              "pause inside first pulse restored the original generator");
        reach(run,802);
        reach(run,803);
        reach(run,Run::target);
        const auto& events=run.journal()->record().changes;
        check(run.phase()==Phase::Completed && run.journal()->closed() && !run.journal()->failed() &&
              events.size()==4 && events[0].commandId==94 && events[1].commandId==91 &&
              events[0].order==0 && events[1].order==1 && events[2].completedTicks==801 &&
              events[3].completedTicks==802 && events[3].previous==.5 && events[3].accepted==.5,
              "both writes at 800 and identical assignment at 802 retained");
        // All nine binary64 columns, including both clocks and both pulse
        // windows, compared to the independently exercised background worker.
        check(QCryptographicHash::hash(run.trace(),QCryptographicHash::Sha256).toHex()==
              "04c0bfcf0896812bb9bdff202a3e3924a16002f82a951c036e586b4f14bd714f",
              "interactive trace matches the complete worker pilot");
        QFile trace(folder.filePath("interactive.bin"));
        check(trace.open(QIODevice::WriteOnly|QIODevice::NewOnly) &&
              trace.write(run.trace())==run.trace().size() && trace.flush(),"write interactive samples");
        check(previous() && original==data() && w.projectSignature()==signature &&
              edits==RDK::ProjectRevision::edits() && fig5ModelDigest()==digest,
              "interactive completion restored the reviewed project");
    }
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
    {
        const auto signature=w.projectSignature();
        const auto edits=RDK::ProjectRevision::edits();
        const auto digest=fig5ModelDigest();
        QString error;
        const auto input=request(.5);
        Run run;
        check(run.prepare(w,{.5},digest,&input) && run.journal() &&
              run.schedule(change(run,1,0,.25,Actor::Window),error),"interactive dirty project");
        reach(run,802);
        check(run.cancel() && run.journal()->closed() && run.journal()->completedTicks()==802 &&
              w.hasUnsavedModelChanges() && w.projectSignature()==signature && RDK::ProjectRevision::edits()==edits &&
              previous() && original==data(),"cancel preserved an unsaved project");
        const auto failedInput=request(.5);
        Run failed;
        check(failed.prepare(w,{.5},digest,&failedInput) && failed.journal() &&
              failed.schedule(change(failed,1,0,.25,Actor::Browser),error) && failed.resume(),
              "prepare failed native step after a write");
        RDK::GetModelLock(0)->ForceSkipComponentCalculation();
        check(!failed.advance(1) && failed.phase()==Phase::Failed && failed.journal()->failed() &&
              failed.journal()->receipt(1) && !failed.journal()->unconfirmed() &&
              !failed.journal()->completedTicks() && !failed.ticks() && failed.trace().isEmpty() &&
              !failed.error().isEmpty() && readFig5Amplitude()==.5 && w.projectSignature()==signature &&
              RDK::ProjectRevision::edits()==edits && previous() && original==data(),
              "failed step kept the write but no sample, generator restored");

        // Simulate an independent, synchronous controller changing the same
        // field before the solver returns. A blind rollback would lose it.
        struct ExternalEdit final : RDK::UController {
            bool wrote=false;
            bool AUpdate() override
            {
                const auto property=Component->FindProperty("Amplitude");
                auto* field=dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
                if (!field || field->GetData()!=.25) return false;
                field->SetData(.625);
                wrote=true;
                return true;
            }
        } edit;
        const auto interrupted=request(.5);
        Run interruptedRun;
        check(interruptedRun.prepare(w,{.5},digest,&interrupted) && interruptedRun.journal() &&
              interruptedRun.schedule(change(interruptedRun,1,0,.25,Actor::Browser),error) &&
              interruptedRun.resume(),"prepare concurrent generator edit");
        {
            const auto model=RDK::GetModelLock(0);
            check(edit.Link(model->GetComponentL("PGenerator",true).Get()) && edit.IsEnabled(true),
                  "observe in-step generator update");
        }
        check(!interruptedRun.advance(1) && interruptedRun.phase()==Phase::Failed && edit.wrote &&
              !interruptedRun.ticks() && interruptedRun.trace().isEmpty() && interruptedRun.journal()->receipt(1) &&
              readFig5Amplitude()==.625 && previous() && original==data(),"external edit was not rolled back");
        check(edit.UnLink(),"detach external generator edit");
        set("PGenerator","Amplitude","0.5");

        // A revision change still invalidates the batch. Restore only our
        // generator level and leave the controller's independent edit intact.
        struct GainEdit final : RDK::UController {
            bool wrote=false;
            bool AUpdate() override
            {
                if (wrote) return true;
                const auto property=Component->FindProperty("Gain");
                auto* field=dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
                if (!field || field->GetData()!=.3) return false;
                field->SetData(.125);
                RDK::ProjectRevision::changed();
                wrote=field->GetData()==.125;
                return wrote;
            }
        } gain;
        const auto beforeGain=RDK::ProjectRevision::edits();
        const auto revised=request(.5);
        Run revisedRun;
        check(revisedRun.prepare(w,{.5},digest,&revised) && revisedRun.journal() &&
              revisedRun.schedule(change(revisedRun,1,0,.25,Actor::Browser),error) &&
              revisedRun.resume(),"prepare concurrent gain edit");
        {
            const auto model=RDK::GetModelLock(0);
            check(gain.Link(model->GetComponentL("CSNM",true).Get()) && gain.IsEnabled(true),
                  "observe in-step gain update");
        }
        check(!revisedRun.advance(1) && revisedRun.phase()==Phase::Failed && gain.wrote &&
              !revisedRun.ticks() && revisedRun.trace().isEmpty() && revisedRun.journal()->receipt(1) &&
              RDK::ProjectRevision::edits()!=beforeGain && readFig5Amplitude()==.5 &&
              previous() && original==data(),"restore generator after concurrent gain edit");
        {
            const auto model=RDK::GetModelLock(0);
            const auto property=model->GetComponentL("CSNM",true)->FindProperty("Gain");
            auto* field=dynamic_cast<RDK::UVBaseDataProperty<double>*>(property.Get());
            check(field && field->GetData()==.125 && gain.UnLink(),"keep independent gain edit");
        }
        set("CSNM","Gain","0.3");
        check(w.projectSignature()==signature,"reset test gain after independent edit");
    }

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
