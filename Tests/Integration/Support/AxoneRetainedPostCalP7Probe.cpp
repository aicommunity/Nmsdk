// QtCore metadata checks only; no NModel, Calculate, Train or Cal.
#include "AxoneRetainedPostCalP7ParentPlan.h"
#include <QCoreApplication>
#include <QFile>
#include <QFileInfo>
#include <functional>
#include <iostream>
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
namespace {
using namespace NmsdkTests::AxoneRobustnessPlan;
QByteArray Read(const QString& path){QFile f(path);Need(f.open(QIODevice::ReadOnly) && f.size()>0 &&
    f.size()<=64*1024*1024,"postcal_p7_probe_bounded_file");return f.readAll();}
QJsonObject Json(const QByteArray& raw){QJsonParseError e;const auto d=QJsonDocument::fromJson(raw,&e);
    Need(e.error==QJsonParseError::NoError && d.isObject(),"postcal_p7_probe_json");return d.object();}
QString Sha(const QByteArray& raw){return QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());}
void Check(const QJsonObject& x){
    NmsdkTests::AxoneRetainedPostCalP7::Cold(x["cold_owner"].toObject(),x["cold_proof"].toObject());
    NmsdkTests::AxoneRetainedPostCalP7::Runtime(x["condition"].toObject(),x["binding"].toObject(),
        x["plan"].toObject(),x["partition"].toObject(),x["corpus"].toObject(),x["parent"].toObject());
}
}
int main(int argc,char** argv){
    QCoreApplication app(argc,argv);
    try{
        Need(argc==2,"postcal_p7_probe_index_argument");const QFileInfo file(QString::fromLocal8Bit(argv[1]));const QDir root(file.absolutePath());
        const auto index=Json(Read(file.absoluteFilePath()));const auto rows=index["cases"].toArray();
        Need(index["kind"]==QJsonValue("axone_retained_postcal_p7_binding_probe") && rows.size()==10,"postcal_p7_probe_all_ten");
        QJsonObject first,last;unsigned accepted=0,rejected=0;
        for(int i=0;i<rows.size();++i){const auto r=rows[i].toObject();const auto name=r["name"].toString();
            Need(!name.contains('/') && !name.contains('\\') && name.endsWith(".json"),"postcal_p7_probe_member");
            const auto raw=Read(root.filePath(name));Need(raw.size()==r["bytes"].toInt() && Sha(raw)==r["sha256"].toString(),"postcal_p7_probe_member_record");
            const auto x=Json(raw);Need(x["binding"].toObject()["model_id"]==QJsonValue(NmsdkTests::AxoneRetainedPostCalImport::Cases()[i]),
                "postcal_p7_probe_exact_order");Check(x);if(i==0)first=x;if(i==9)last=x;++accepted;
        }
        auto edit=[](QJsonObject& root,const QStringList& path,const QJsonValue& value){
            std::function<void(QJsonObject&,int)> set=[&](QJsonObject& object,int depth){
                if(depth==path.size()-1)object[path[depth]]=value;
                else{auto child=object[path[depth]].toObject();set(child,depth+1);object[path[depth]]=child;}};set(root,0);};
        auto reject=[&](const QStringList& path,const QJsonValue& value,bool finalCase=false){auto x=finalCase?last:first;edit(x,path,value);
            bool refused=false;try{Check(x);}catch(const std::runtime_error&){refused=true;}
            Need(refused,"postcal_p7_probe_expected_refusal");++rejected;};
        reject({"binding","schema_version"},true);
        reject({"binding","source_family"},"P5");
        reject({"binding","span_ms"},480);
        reject({"binding","classifier_accepted_before_test"},true);
        reject({"binding","retained_postcal_parent_evidence","actual_cold_import_verified"},false);
        reject({"binding","retained_postcal_parent_evidence","original_runtime_status"},"unknown");
        reject({"binding","retained_postcal_parent_evidence","state","actual_cold_import_verified"},true);
        reject({"binding","retained_postcal_parent_evidence","global_p7_matrix_admitted"},true);
        reject({"binding","retained_postcal_parent_evidence","cold_import_admission","proof","sha256"},QString(64,'f'));
        reject({"parent","native_status","complete"},false);
        reject({"cold_proof","full_P7_accepted"},true);
        reject({"cold_owner","owned_job","all_processes_closed"},false);
        reject({"condition","root_windows"},0);
        reject({"parent","archive","physical_identity"},QJsonObject());
        reject({"parent","lock","threshold"},.5);
        reject({"parent","corpus","frequency_hz"},4000);
        reject({"parent","condition","id"},"other");
        reject({"binding","retained_postcal_parent_evidence","original_runtime_status"},"captured_failed",true);
        Need(accepted==10 && rejected==18,"postcal_p7_probe_exact_counts");
        wchar_t qt[32768];const auto module=GetModuleHandleW(L"Qt5Core.dll");const auto length=GetModuleFileNameW(module,qt,32768);
        Need(module && length>0 && length<32768,"postcal_p7_probe_actual_qt");
        std::cout<<QJsonDocument(QJsonObject{{"complete",true},{"actual_parents",int(accepted)},{"refusals",int(rejected)},
            {"models_executed",false},{"full_P7_accepted",false},{"production_Native_executed",false},
            {"loaded_qt_core",QDir::fromNativeSeparators(QString::fromWCharArray(qt,length))}}).toJson(QJsonDocument::Compact).constData()<<std::endl;
        return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
}
