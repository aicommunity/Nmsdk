// QtCore-only contract probe. No NModel, scientific runtime or archive admission.
#include "AxoneAccountedParentCatalogPlan.h"
#include <QFile>
#include <QJsonDocument>
#include <QTextStream>
#include <windows.h>
#include <functional>

namespace a=NmsdkTests::AxoneAccountedCatalogue;
using NmsdkTests::AxoneRobustnessPlan::Need;
QJsonObject Read(const QString& path){
    QFile file(path);Need(file.open(QIODevice::ReadOnly) && file.size()>0 && file.size()<=16*1024*1024,"probe_bounded_input");
    QJsonParseError error;const auto value=QJsonDocument::fromJson(file.readAll(),&error);
    Need(error.error==QJsonParseError::NoError && value.isObject(),"probe_json");return value.object();
}
int main(int argc,char** argv){
    try{
        Need(argc==3,"probe_arguments");const auto input=Read(QString::fromLocal8Bit(argv[1])),actual=Read(QString::fromLocal8Bit(argv[2]));
        const auto catalogue=input["catalogue"].toObject(),reference=input["reference"].toObject(),original=input["original_plan"].toObject();
        const auto ids=a::MainIds();unsigned selected=0,refused=0,realRows=0;
        for(const auto& id:{ids[0],ids[10],ids[60],QString("span25_uniform_managed")}){
            Need(a::Catalog(catalogue,reference,original,id)["model_id"]==QJsonValue(id),"probe_selected_parent");++selected;
        }
        auto rejects=[&](const std::function<void()>& test){try{test();}catch(const std::exception&){++refused;return;}throw std::runtime_error("probe_expected_refusal_missing");};
        for(const auto& key:{"p6_full_numeric_completion","p7_matrix_admitted","p7_computations_executed","scientific_matrix_complete","training_repeated"}){
            auto changed=catalogue;changed[key]=true;rejects([&]{a::Catalog(changed,reference,original,ids[0]);});
        }
        for(const auto& key:{"parent_count","complete_numeric_parent_count","partial_numeric_parent_count"}){
            auto changed=reference;changed[key]=1;rejects([&]{NmsdkTests::AxoneAccountedReference::Shape(changed);});
        }
        {auto changed=reference;changed["schema_version"]=true;rejects([&]{NmsdkTests::AxoneAccountedReference::Shape(changed);});}
        {auto changed=reference;changed["extra"]=false;rejects([&]{NmsdkTests::AxoneAccountedReference::Shape(changed);});}
        {auto changed=catalogue;auto rows=changed["parents"].toArray();rows.removeLast();changed["parents"]=rows;
            rejects([&]{a::Catalog(changed,reference,original,ids[0]);});}
        {auto changed=catalogue;auto rows=changed["parents"].toArray();const auto first=rows[0];rows[0]=rows[1];rows[1]=first;changed["parents"]=rows;
            rejects([&]{a::Catalog(changed,reference,original,ids[0]);});}
        {auto changed=catalogue;changed["kind"]="axone_accounted_parent_inventory_progress";
            rejects([&]{a::Catalog(changed,reference,original,ids[0]);});}
        for(const auto& key:{"complete_numeric_observations","original_native_execution_verified","classifier_accepted_before_test"}){
            auto row=catalogue["parents"].toArray()[60].toObject();
            // Locate by evidence kind: the full sorted universe also includes P5.
            for(const auto& item:catalogue["parents"].toArray())if(item.toObject()["evidence_kind"]==QJsonValue("retained_postcal_partial")){row=item.toObject();break;}
            row[key]=true;rejects([&]{a::Row(row);});
        }
        const auto queue=input["queue"].toObject(),owner=input["owner"].toObject(),plan=input["queue_plan"].toObject();
        a::Terminal(queue,owner,plan);
        for(const auto& key:{"complete","scientific_matrix_complete"}){auto changed=queue;changed[key]=true;rejects([&]{a::Terminal(changed,owner,plan);});}
        {auto changed=queue;changed["finished"]=false;rejects([&]{a::Terminal(changed,owner,plan);});}
        {auto changed=owner;auto job=changed["owned_job"].toObject();job["descendants_terminated"]=true;changed["owned_job"]=job;
            rejects([&]{a::Terminal(queue,changed,plan);});}
        Need(actual["kind"]==QJsonValue("axone_accounted_parent_inventory_progress") &&
            actual["all_parent_models_accounted"]==QJsonValue(false),"probe_actual_progress_not_complete");
        for(const auto& row:actual["parents"].toArray()){a::Row(row.toObject());++realRows;}
        Need(realRows==210,"probe_actual210_only");
        rejects([&]{a::Catalog(actual,reference,original,ids[0]);});
        wchar_t module[MAX_PATH];const auto size=GetModuleFileNameW(GetModuleHandleW(L"Qt5Core.dll"),module,MAX_PATH);
        Need(size>0 && size<MAX_PATH,"probe_loaded_qt_identity");
        const QJsonObject result{{"kind","axone_accounted_parent_catalog_contract_probe"},{"complete",true},
            {"synthetic_catalogue_selected_types",int(selected)},{"synthetic_terminal_contract",true},{"actual_metadata_rows",int(realRows)},
            {"refusals",int(refused)},{"models_executed",false},{"full_P7_accepted",false},{"production_Native_executed",false},
            {"loaded_qt_core",QString::fromWCharArray(module,int(size))}};
        QTextStream(stdout)<<QJsonDocument(result).toJson(QJsonDocument::Compact)<<'\n';return 0;
    }catch(const std::exception& error){QTextStream(stderr)<<error.what()<<'\n';return 1;}
}
