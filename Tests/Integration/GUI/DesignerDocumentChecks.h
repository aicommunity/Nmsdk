#pragma once
#include "../../../Rdk/Core/Application/ProjectDisk.h"
#include "../../../Rdk/Core/Engine/ProjectRevision.h"
#include <map>
#include <vector>

namespace designer_test {

// The observer changes only the disposable Fig5 documents between checkpoints.
// No process or model locks are held while waiting for it.
template<class Check,class Wait,class Announce>
void projectDocuments(RDK::UApplication& app,Check check,Wait waitFor,Announce announce)
{
    namespace files=RDK::project_files;
    using Map=std::map<std::string,std::string>;
    const std::string a="training-01.v1.json", b="trace_02.json";
    const Map first{{a,"{\"n\":1}\n"},{b,std::string("x\0y\r\n",5)}};
    const Map next{{a,"{\"n\":2}\n"},{b,""}};
    const auto path=app.GetProjectPath(), ini=path+app.GetProjectFileName();
    const auto opening=RDK::ProjectRevision::opening();
    const auto modelIs=[&](double value){
        if(!app.GetProjectOpenFlag() || app.GetProjectPath()!=path || app.GetNumChannels()!=1 ||
           Core_GetSelectedChannelIndex()!=0)return false;
        const auto model=RDK::GetModelLock<RDK::UNet>(0);
        if(!model)return false;
        const auto node=model->GetComponentL("PGenerator",true);
        const auto* amp=node ? node->AccessPropertyData<double>("Amplitude") : nullptr;
        return amp && *amp==value;
    };
    const auto saved=[&](bool ok,const QString& text){
        check(ok && files::lastSaveStatus(app)=="saved",text);
    };
    const auto conflict=[&](bool ok,const QString& text){
        check(!ok && files::lastSaveStatus(app)=="disk_conflict",text);
    };
    const auto blocked=[&](const std::string& changed,double value){
        conflict(files::trackDocuments(app,{changed}),"registration cannot adopt an external change");
        conflict(files::saveWithDocuments(app,next),"joint save refused");
        conflict(app.SaveProject(),"ordinary save refused");
        conflict(app.SaveProjectConfig(),"configuration save refused");
        check(modelIs(value) && RDK::ProjectRevision::opening()==opening,"live edit and opening retained");
    };

    check(modelIs(1.) && !app.GetProjectConfig().ProjectAutoSaveFlag,"original project without autosave");
    saved(app.SaveProject(),"ordinary save with unregistered attachment");
    announce("01-plain");
    waitFor("02-register");
    check(!files::saveWithDocuments(app,first),"refuse unregistered documents");
    check(!files::trackDocuments(app,{}),"refuse empty list");
    const std::vector<std::string> unsafe{
        "",".json","x.JSON","x.xml","A..B.json","../escape.json","sub/x.json","sub\\x.json",
        "x:y.json","bad name.json","CON.json","aux.json","NUL.json","COM1.json","LPT1.more.json",
        std::string("x\0y.json",8),std::string(251,'a')+".json"};
    for(size_t i=0;i<unsafe.size();++i)
        check(!files::trackDocuments(app,{"unused.json",unsafe[i]}),"reject name "+QString::number(int(i)));
    check(!files::trackDocuments(app,{a,a}) && !files::trackDocuments(app,{b,"TRACE_02.json"}),
          "refuse duplicate names and aliases");
    const auto config=app.GetProjectConfig();
    auto collision=config;
    collision.ChannelsConfig.at(0).StatesFileName="state-01.json";
    check(!collision.ProjectAutoSaveStatesFlag && app.SetProjectConfig(collision) &&
          !files::trackDocuments(app,{"state-01.json"}) && app.SetProjectConfig(config),
          "reserved channel state path when state saving is off");
    check(files::trackDocuments(app,{a}) && files::trackDocuments(app,{b}) &&
          files::trackDocuments(app,{a,b}),"register, extend and recheck existing and absent files");
    check(!files::trackDocuments(app,{"TRACE_02.json"}) && !files::trackDocuments(app,{a,a}),
          "refuse aliases after registration");
    Map extra=first;
    extra["unused.json"]="extra";
    check(!files::saveWithDocuments(app,{}) && !files::saveWithDocuments(app,{{a,"partial"}}) &&
          !files::saveWithDocuments(app,extra) && !files::saveWithDocuments(app,{{a,"x"},{"unused.json","y"}}),
          "exact document set required");
    check(MModel_SetComponentPropertyValue(0,"PGenerator","Amplitude","0.5")==RDK_SUCCESS && modelIs(0.5),
          "stage live amplitude");
    // This collision is introduced after registration. Reject the staged XML
    // as well as both payloads before publishing any part of the save.
    collision.ChannelsConfig.at(0).StatesFileName=a;
    check(app.SetProjectConfig(collision),"reserve an already registered name");
    conflict(files::saveWithDocuments(app,first),"refuse ambiguous state and document paths");
    check(app.SetProjectConfig(config) && modelIs(0.5),"correct the path without losing the edit");
    {
        // A localized controller label with a space used to break Interface.xml
        // after every other file (including the history) was already replaced.
        UVisualControllerWidget invalid(nullptr,&app);
        invalid.setAccessibleName("Invalid controller");
        check(!files::saveWithDocuments(app,first) && files::lastSaveStatus(app)=="failed",
              "invalid interface XML refused before publication");
    }
    announce("02-registered");
    waitFor("03-appeared");
    blocked(b,0.5);
    const auto copy=QDir(qEnvironmentVariable("NMSDK_PORTAL_TEST_HOME")).filePath("copy/project.ini");
    check(app.SaveProjectAs(copy.toLocal8Bit().constData()) && modelIs(0.5),"export without rebasing original");
    conflict(files::saveWithDocuments(app,first),"export does not acknowledge external changes");
    announce("03-refused");
    waitFor("04-restore");
    check(files::trackDocuments(app,{a,b}),"registration succeeds after restoring absence");
    saved(files::saveWithDocuments(app,first),"save XML and opaque bytes together");
    announce("04-saved");
    waitFor("05-ordinary");
    saved(app.SaveProject(),"ordinary save after joint commit");
    check(MModel_SetComponentPropertyValue(0,"PGenerator","Amplitude","0.75")==RDK_SUCCESS && modelIs(0.75),
          "stage second amplitude");
    announce("05-saved");
    waitFor("06-replaced");
    blocked(a,0.75);
    announce("06-refused");
    waitFor("07-restore");
    saved(app.SaveProjectConfig(),"configuration retry after restoring original bytes");
    announce("07-saved");
    waitFor("08-removed");
    blocked(b,0.75);
    announce("08-refused");
    waitFor("09-restore");
    saved(files::saveWithDocuments(app,next),"retry joint commit with an empty file");
    announce("09-saved");
    waitFor("10-reopen");
    check(app.OpenProject(ini) && RDK::ProjectRevision::opening()!=opening && modelIs(0.75),
          "new opening of same file");
    check(!files::saveWithDocuments(app,first),"new opening has no document registration");
    saved(app.SaveProject(),"ordinary save ignores unrelated documents");
    check(true,"PASS");
    announce("10-verified");
}

} // namespace designer_test
