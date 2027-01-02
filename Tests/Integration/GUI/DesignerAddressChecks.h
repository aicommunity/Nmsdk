#pragma once
#ifdef NMSDK_GUI_PRESENCE

#include "../../../App/NeuroModeler/DesignerCommands.h"
#include "../../../App/NeuroModeler/SavedProjectReview.h"
#include "../../../Rdk/Core/Application/UChannelProfiler.h"
#include "UComponentPropertyChanger.h"
#include <QUuid>

namespace designer_test {

template<class Check>
void checkAddresses(UGEngineControlWidget& w,RDK::UApplication& app,const QString& path,Check check)
{
    NMSDK::portal::DesignerCommands owner;
    const auto request=[&](const QJsonObject& command){
        return owner.handle(w,"Test",command);
    };
    const auto inspect=[&]{
        const auto result=request({{"action","inspect"},{"id","17"}});
        check(result.value("ok").toBool(),QString("inspect %1").arg(result.value("error").toString()).trimmed());
        return result;
    };
    const auto row=[](const QJsonObject& view,int i){
        return view.value("channels").toArray().at(i).toObject();
    };
    const auto edit=[&](const QJsonObject& view,int index,double value){
        return QJsonObject{{"action","edit"},{"id","17"},{"project",view.value("project")},
            {"revision",view.value("revision")},{"channel",row(view,index).value("channel")},
            {"component","PGenerator"},{"property","Amplitude"},{"value",value},
            {"command",QUuid::createUuid().toString(QUuid::WithoutBraces)}};
    };
    const auto initial=inspect();
    check(app.GetNumChannels()==2 && initial.value("channels").toArray().size()==2 &&
          row(initial,0).value("channel")!=row(initial,1).value("channel") &&
          row(initial,0).value("amplitude")==1 && row(initial,1).value("amplitude")==1,
          "distinct identities for identical channels");
    check(Core_SelectChannel(0)==RDK_SUCCESS,"select first engine");
    const auto tempCount=[](int i){return RDK::GetEngineLock(i)->GetNumTempStrings();};
    const int firstBuffers=tempCount(0), secondBuffers=tempCount(1);
    bool stable=true;
    for(int i=0;i<32;++i)
        if(request({{"action","inspect"},{"id","17"}})!=initial)stable=false;
    check(stable && tempCount(0)==firstBuffers && tempCount(1)==secondBuffers,
          "repeated inspection keeps revision and bounded XML buffers");
    const auto* held=MModel_SaveComponent(0,"");
    const QByteArray text(held);
    const auto* other=MModel_SaveComponentParameters(0,"");
    check(held && other && held!=other && text==held,"leased buffers remain distinct");
    MEngine_FreeBufString(0,held);
    MEngine_FreeBufString(0,other);
    auto* changer=w.findChild<UComponentPropertyChanger*>();
    check(changer && changer->componentsList,"native property inspector");
    auto* list=changer->componentsList;
    for(QWidget* widget=list; widget && widget!=&w; widget=widget->parentWidget())widget->show();
    list->componentSelectedFromScheme("PGenerator");
    list->openTabN(0);
    QTest::qWait(120);
    auto* tree=list->findChild<QTreeWidget*>("treeWidgetParameters");
    check(tree && list->getWorkChannelIndex()==0,"native parameter tree on first channel");
    auto parameter=[&]()->QTreeWidgetItem*{
        for(QTreeWidgetItemIterator it(tree);*it;++it)
            if((*it)->text(0)=="Amplitude")return *it;
        return nullptr;
    };
    auto* item=parameter();
    check(item && item->data(1,Qt::UserRole).toDouble()==1.0,"initial value in native cell");
    const auto start=inspect();
    const auto delayed=edit(start,0,0.875);
    tree->setCurrentItem(item,1);
    tree->setFocus();
    list->propertyEditValue();
    QTest::qWait(25);
    auto* field=tree->viewport()->findChild<QLineEdit*>();
    check(field && !field->isHidden(),"begin native edit");
    field->selectAll();
    QTest::keyClicks(field,"0.25");
    check(request(edit(start,0,0.5)).value("error")=="editor_busy" && field->text()=="0.25",
          "browser cannot overwrite unfinished input");
    QTest::keyClick(field,Qt::Key_Return);
    QTest::qWait(50);
    const auto manual=inspect();
    check(row(manual,0).value("amplitude")==0.25 && manual.value("dirty").toBool() &&
          request(delayed).value("error")=="revision_conflict","native change invalidates browser draft");
    const auto stale=edit(manual,0,0.125);
    check(MModel_SetComponentPropertyValue(0,"PGenerator","Amplitude","0.625")==RDK_SUCCESS &&
          MModel_SetComponentPropertyValue(0,"PGenerator","Amplitude","0.25")==RDK_SUCCESS &&
          request(stale).value("error")=="revision_conflict","native A-B-A change invalidates an old command");
    const auto xmlState=inspect();
    const auto* xml=Model_GetComponentProperties("PGenerator",::ptPubParameter);
    const QByteArray values(xml);
    Engine_FreeBufString(xml);
    check(values.contains("Amplitude") && Model_SetComponentProperties("PGenerator",values.constData())==RDK_SUCCESS &&
          request(edit(xmlState,0,0.875)).value("error")=="revision_conflict",
          "XML commit invalidates an old command even at the same value");
    const auto updated=request(edit(inspect(),0,0.5));
    check(updated.value("applied")==0.5 && parameter() && parameter()->data(1,Qt::UserRole).toDouble()==0.5,
          "native cell refreshed from model after browser edit");

    const auto second=request(edit(updated,1,0.375));
    check(Core_GetSelectedChannelIndex()==0 && row(second,1).value("amplitude")==0.375 &&
          row(second,0).value("amplitude")==0.5,"explicit address independent of selection");
    check(!app.InsertChannel(-1) && !app.InsertChannel(3) && !app.DeleteChannel(2) &&
          !app.CloneChannel(2,1) && app.GetNumChannels()==2,"invalid indexes refused");
    check(Core_SelectChannel(1)==RDK_SUCCESS && app.InsertChannel(1),"insert before selected engine");
    const auto shifted=inspect();
    const auto& config=app.GetProjectConfig();
    check(config.NumChannels==3 && config.ChannelsConfig.size()==3 &&
          config.ChannelsConfig[1].ModelFileName!=config.ChannelsConfig[2].ModelFileName &&
          config.ChannelsConfig[2].ModelFileName=="Model_01.xml" &&
          app.GetEngineControl()->GetChannelProfiler(2)->GetChannelIndex()==2 &&
          Core_GetSelectedChannelIndex()==2 && row(shifted,2).value("channel")==row(second,1).value("channel"),
          "insertion preserves channel identity and shifts the configuration, engine and profiler");
    check(row(shifted,1).value("amplitude").isNull() &&
          request(edit(shifted,1,0.25)).value("error")=="property_unavailable",
          "empty channel has no editable generator");
    check(request(edit(second,1,0.75)).value("error")=="revision_conflict" &&
          row(shifted,2).value("amplitude")==0.375,"old order cannot redirect an edit");
    const auto moved=request(edit(shifted,2,0.75));
    check(row(moved,2).value("amplitude")==0.75 && row(moved,0).value("amplitude")==0.5,
          "verified edit of the moved channel");
    check(app.DeleteChannel(1),"remove intervening engine");
    const auto restored=inspect();
    check(row(restored,1).value("channel")==row(second,1).value("channel") &&
          row(restored,1).value("amplitude")==0.75 && Core_GetSelectedChannelIndex()==1 &&
          app.GetEngineControl()->GetChannelProfiler(1)->GetChannelIndex()==1,"deletion preserves selected engine");
    check(app.InsertChannel(1) && app.DeleteChannel(1) &&
          request(edit(restored,0,0.375)).value("error")=="revision_conflict","temporary channel insertion invalidates revision");
    const auto removed=edit(inspect(),1,0.25);
    check(app.DeleteChannel(1) && request(removed).value("error")=="channel_changed",
          "deleted channel cannot receive a write");
    const auto before=inspect();
    check(app.OpenProject((path+"/project.ini").toLocal8Bit().constData()),"reopen same file in owner process");
    const auto after=inspect();
    check(after.value("project")!=before.value("project") &&
          request(edit(before,0,0.375)).value("error")=="project_changed" &&
          row(after,0).value("amplitude")==1,"old opening cannot edit reloaded project");

    // Exercise the file-writing native action on a separate fixture only.
    const QDir folder(QDir(path).absoluteFilePath("../Clone"));
    const auto configPath=folder.filePath("project.ini").toLocal8Bit();
    const auto bytes=[&](const std::string& name){
        QFile file(folder.filePath(QString::fromLocal8Bit(name.c_str())));
        return file.open(QIODevice::ReadOnly)?file.readAll():QByteArray();
    };
    check(app.OpenProject(configPath.constData()) && app.GetNumChannels()==2,"open clone fixture");
    check(Core_SelectChannel(0)==RDK_SUCCESS && app.CloneChannel(0,2) && app.GetNumChannels()==3 &&
          Core_GetSelectedChannelIndex()==0,"append saved channel without changing selection");
    const auto third=app.GetProjectConfig().ChannelsConfig[2];
    check(third.ModelFileName!="Model_02.xml" && row(inspect(),2).value("amplitude")==1,
          "clone avoids unrelated file and loads generator");
    const auto changed=request(edit(inspect(),2,0.125));
    check(changed.value("applied")==0.125 && app.SaveProject(),"save distinct third amplitude");
    const auto model=bytes(third.ModelFileName), params=bytes(third.ParametersFileName);
    check(!model.isEmpty() && !params.isEmpty() && Core_SelectChannel(2)==RDK_SUCCESS &&
          app.DeleteChannel(1) && Core_GetSelectedChannelIndex()==1,"remove middle channel with third selected");
    const auto survivor=inspect();
    check(app.CloneChannel(0,2) && app.GetNumChannels()==3 && Core_GetSelectedChannelIndex()==1,
          "append clone at the former index");
    const auto next=app.GetProjectConfig().ChannelsConfig[2];
    const auto result=inspect();
    check(third.ModelFileName!=next.ModelFileName && third.ParametersFileName!=next.ParametersFileName &&
          third.StatesFileName!=next.StatesFileName && bytes(third.ModelFileName)==model &&
          bytes(third.ParametersFileName)==params && row(result,1).value("channel")==row(survivor,1).value("channel") &&
          row(result,1).value("amplitude")==0.125 && row(result,2).value("amplitude")==1,
          "clone preserves every file and value of the shifted channel");
    check(!app.CloneChannel(0,1) && !app.CloneChannel(0,4) && app.GetNumChannels()==3,
          "clone refuses replacement or gaps");
    check(app.SaveProject() && app.OpenProject(configPath.constData()),"reopen after two clones");
    const auto saved=inspect();
    check(row(saved,0).value("amplitude")==1 && row(saved,1).value("amplitude")==0.125 &&
          row(saved,2).value("amplitude")==1 && bytes("Model_02.xml")=="reserved",
          "reloaded amplitudes and unrelated file preserved");

    // A numeric fallback for a missing XML field would falsely confirm
    // experiments using zeros or negative amplitudes.
    const auto verified=[](const std::string& field,double expected){
        using namespace NMSDK::portal::stored;
        Xml xml;
        std::pair<std::string,std::string> id;
        const auto text="<Save ModelName=\"M\"><M Class=\"C\"><Components><PGenerator Class=\"NPGenerator\">"
                        "<Parameters>"+field+"</Parameters></PGenerator></Components></M></Save>";
        return xml.Load(text,"") && channelDocument(xml,"Save",expected,id);
    };
    check(verified("<Amplitude>0</Amplitude>",0) && verified("<Amplitude>-1</Amplitude>",-1) &&
          !verified("",0) && !verified("",-1) && !verified("<Amplitude/>",0) &&
          !verified("<Amplitude>nan</Amplitude>",0) && !verified("<Amplitude>0.5</Amplitude>",0) &&
          !verified("<Amplitude>0</Amplitude><Amplitude>0</Amplitude>",0),
          "readback distinguishes valid zero and negative stimuli from invalid XML fields");
    check(Core_SelectChannel(1)==RDK_SUCCESS && request(edit(inspect(),0,0.)).value("applied")==0 &&
          request(edit(inspect(),1,-1.)).value("applied")==-1 &&
          request(edit(inspect(),2,0.5)).value("applied")==0.5,"prepare three different stimuli");
    const auto draft=inspect();
    QJsonObject write{{"action","save"},{"id","17"},{"pid",QString::number(QCoreApplication::applicationPid())},
                      {"command",QUuid::createUuid().toString(QUuid::WithoutBraces)},
                      {"project",draft.value("project")},{"revision",draft.value("revision")}};
    const auto receipt=request(write);
    const int count=app.GetProjectConfig().ProjectAutoSaveStatesFlag?14:11;
    check(receipt.value("ok").toBool() && receipt.value("files").toInt()==count &&
          receipt.value("channels")==draft.value("channels") && receipt.value("sha256").toString().size()==64 &&
          Core_GetSelectedChannelIndex()==1 && !inspect().value("dirty").toBool(true),
          QString("verified save of three reordered channels %1").arg(receipt.value("error").toString()));
    write.insert("action","receipt");
    write.insert("operation","save");
    auto replay=receipt;
    replay.insert("replayed",true);
    check(request(write)==replay && write.value("operation")=="save" && write.value("action")=="receipt",
          "read-only receipt preserves the original message and all three identities");
    check(app.OpenProject(configPath.constData()),"reopen verified three-channel project");
    const auto reloaded=inspect();
    check(row(reloaded,0).value("amplitude")==0 && row(reloaded,1).value("amplitude")==-1 &&
          row(reloaded,2).value("amplitude")==0.5 && bytes("Model_02.xml")=="reserved",
          "reloaded signed, zero and fractional amplitudes in the addressed order");
    check(request(edit(reloaded,0,1.)).value("applied")==1 &&
          request(edit(inspect(),1,0.125)).value("applied")==0.125 &&
          request(edit(inspect(),2,1.)).value("applied")==1 && app.SaveProject() &&
          app.OpenProject(configPath.constData()),"restore fixture before file damage checks");

    const auto input=folder.filePath("Model_00.xml");
    check(QFile::rename(input,input+".missing"),"simulate missing source model");
    const auto files=folder.entryList(QDir::Files|QDir::Hidden);
    const auto selected=Core_GetSelectedChannelIndex();
    check(!app.CloneChannel(0,3) && app.GetNumChannels()==3 && selected==Core_GetSelectedChannelIndex() &&
          folder.entryList(QDir::Files|QDir::Hidden)==files,"failed clone leaves no channel or file");

    check(QFile::rename(input+".missing",input),"restore model in the disposable fixture");
    const auto configBefore=app.GetProjectConfig();
    QFile broken(folder.filePath("Parameters_00.xml"));
    check(broken.open(QIODevice::WriteOnly|QIODevice::Truncate) && broken.write("<incomplete")==11,
          "simulate damaged parameters");
    broken.close();
    const auto damaged=folder.entryList(QDir::AllEntries|QDir::Hidden);
    check(!app.CloneChannel(0,3) && app.GetNumChannels()==3 && selected==Core_GetSelectedChannelIndex() &&
          app.GetProjectConfig()==configBefore && folder.entryList(QDir::AllEntries|QDir::Hidden)==damaged &&
          row(inspect(),1).value("amplitude")==0.125,"changed parameters block cloning without disturbing any channel");
    check(app.OpenProject(configPath.constData()) && app.GetNumChannels()==3,"reload damaged fixture");
    const auto damagedConfig=app.GetProjectConfig();
    check(!app.CloneChannel(0,3) && app.GetNumChannels()==3 && app.GetProjectConfig()==damagedConfig &&
          folder.entryList(QDir::AllEntries|QDir::Hidden)==damaged &&
          row(inspect(),1).value("amplitude")==0.125,"failed load rolls back the added channel and staged files");
    check(broken.remove() && !app.CloneChannel(0,3) && app.OpenProject(configPath.constData()) &&
          app.CloneChannel(0,3) && app.GetNumChannels()==4 &&
          row(inspect(),3).value("amplitude").isDouble(),"clone without optional parameters");
}
} // namespace designer_test

#endif
