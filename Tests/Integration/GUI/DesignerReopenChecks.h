#pragma once
#include "../../../Rdk/Core/Engine/ProjectRevision.h"

namespace designer_test {

// liveEditor has already checked the private profile, offscreen platform,
// original project and inspector. No command handler is called by this driver.
template<class Check,class Wait,class Announce>
void reopenDesigner(UGEngineControlWidget& w,RDK::UApplication& app,
                    Check check,Wait waitFor,Announce announce)
{
    const auto home=QDir(qEnvironmentVariable("NMSDK_PORTAL_TEST_HOME")).canonicalPath();
    const auto a=home+"/Fig5", b=home+"/peer/Fig5";
    const auto verify=[&](const QString& path,int selected,double expected,int count=1){
        check(app.GetProjectOpenFlag() && w.isVisible() && app.GetNumChannels()==count &&
              Core_GetSelectedChannelIndex()==selected &&
              QDir(QString::fromLocal8Bit(app.GetProjectPath().c_str())).canonicalPath()==path,
              "selected channel in the expected Fig5 directory");
        const auto model=RDK::GetModelLock<RDK::UNet>(selected);
        check(bool(model),"model present");
        const auto node=model->GetComponentL("PGenerator",true);
        const auto* amplitude=node ? node->AccessPropertyData<double>("Amplitude") : nullptr;
        check(amplitude && *amplitude==expected,"native amplitude "+QString::number(expected));
    };
    const auto load=[&](const QString& path){
        const auto file=path+"/project.ini";
        const auto prior=RDK::ProjectRevision::opening();
        check(QFileInfo(file).canonicalFilePath()==file && !w.hasUnsavedModelChanges() &&
              w.openProjectFromGui(file) && RDK::ProjectRevision::opening()!=prior,
              "fresh opening through Designer");
        verify(path,0,1.);
    };
    verify(a,0,1.);
    load(b);
    announce("01-peer");
    waitFor("02-return");
    load(a);
    announce("02-home");
    waitFor("03-roundtrip");
    // Neither the portal nor the test inspects the intermediate opening.
    load(b);
    load(a);
    announce("03-home");
    waitFor("04-insert");
    check(app.InsertChannel(1) && Core_SelectChannel(0)==RDK_SUCCESS,"append empty channel and select Fig5");
    verify(a,0,1.,2);
    announce("04-added");
    waitFor("05-remove");
    verify(a,0,1.,2);
    check(app.DeleteChannel(1),"remove empty channel");
    verify(a,0,1.);
    announce("05-restored");
    waitFor("06-shift");
    verify(a,0,0.5);
    check(w.hasUnsavedModelChanges(),"native dirty state after fresh edit");
    // Channel zero cannot be deleted. Shift the engine only at the end.
    check(app.InsertChannel(0),"insert empty channel before Fig5");
    verify(a,1,0.5,2);
    announce("06-shifted");
    waitFor("07-check");
    verify(a,1,0.375,2);
    check(true,"PASS");
    announce("07-verified");
}

} // namespace designer_test
