// Metadata validation only: this QtCore executable never constructs NModel.
#include "AxoneRetainedPostCalImportPlan.h"
#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <functional>
#include <iostream>
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
namespace {
using namespace NmsdkTests::AxoneRetainedPostCalImport;
QByteArray Read(const QString& path){QFile f(path);Need(f.open(QIODevice::ReadOnly) && f.size()>0 &&
    f.size()<=64*1024*1024,"postcal_probe_bounded_file");return f.readAll();}
QJsonObject Json(const QByteArray& raw){QJsonParseError e;const auto d=QJsonDocument::fromJson(raw,&e);
    Need(e.error==QJsonParseError::NoError && d.isObject(),"postcal_probe_json");return d.object();}
QString Sha(const QByteArray& raw){return QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex());}
}
int main(int argc,char** argv){
    QCoreApplication app(argc,argv);
    try{
        Need(argc==2,"postcal_probe_index_argument");const QFileInfo indexFile(QString::fromLocal8Bit(argv[1]));const QDir root(indexFile.absolutePath());
        const auto index=Json(Read(indexFile.absoluteFilePath()));const auto rows=index["cases"].toArray();
        Need(index["kind"]==QJsonValue("axone_postcal_import_metadata_capsules") && rows.size()==10,"postcal_probe_actual_ten_cases");
        QJsonObject first,last;unsigned accepted=0,rejected=0;
        for(int i=0;i<rows.size();++i){const auto r=rows[i].toObject();const auto name=r["name"].toString();
            Need(!name.contains('/') && !name.contains('\\') && name.endsWith(".json"),"postcal_probe_member");
            const auto raw=Read(root.filePath(name));Need(raw.size()==r["bytes"].toInt() && Sha(raw)==r["sha256"].toString(),"postcal_probe_member_record");
            const auto x=Json(raw);Need(x["state"].toObject()["model_id"]==QJsonValue(Cases()[i]),"postcal_probe_case_order");
            Semantic(x);if(i==0)first=x;if(i==9)last=x;++accepted;}
        auto reject=[&](const std::function<void(QJsonObject&)>& edit){auto x=first;edit(x);bool refused=false;
            try{Semantic(x);}catch(const std::runtime_error&){refused=true;}Need(refused,"postcal_probe_expected_refusal");++rejected;};
        auto field=[](QJsonObject& x,const char* parent,const char* key,const QJsonValue& value){auto v=x[parent].toObject();v[key]=value;x[parent]=v;};
        reject([&](auto& x){field(x,"state","schema_version",true);});
        reject([&](auto& x){field(x,"state","model_id","other");});
        reject([&](auto& x){field(x,"state","M",3);});
        reject([&](auto& x){field(x,"state","frequency_hz",4000);});
        reject([&](auto& x){field(x,"state","restoration","dynamic_checkpoint");});
        reject([&](auto& x){field(x,"state","classifier_accepted_before_test",true);});
        reject([&](auto& x){field(x,"native_status","native_checks_passed",true);});
        reject([&](auto& x){field(x,"native_status","complete",false);});
        reject([&](auto& x){field(x,"original_job","returncode",0);});
        reject([&](auto& x){field(x,"original_job","descendants_terminated",true);});
        reject([&](auto& x){field(x,"original_job","all_processes_closed",false);});
        reject([&](auto& x){field(x,"archive","dynamic_checkpoint",true);});
        reject([&](auto& x){field(x,"archive","physical_identity",QJsonObject());});
        reject([&](auto& x){field(x,"lock","threshold",.5);});
        reject([&](auto& x){field(x,"lock","classifier_accepted_before_test",true);});
        reject([&](auto& x){field(x,"partial","complete_test_attested",true);});
        reject([&](auto& x){field(x,"partial","actual_windows",0);});
        reject([&](auto& x){field(x,"corpus","nominal_span_ms",480);});
        Semantic(last);Need(accepted==10 && rejected==18,"postcal_probe_full_check_count");
        wchar_t qtPath[32768];const auto module=GetModuleHandleW(L"Qt5Core.dll");
        const auto length=GetModuleFileNameW(module,qtPath,32768);Need(module && length>0 && length<32768,"postcal_probe_loaded_qt");
        std::cout<<QJsonDocument(QJsonObject{{"complete",true},{"actual_parents",int(accepted)},
            {"refusals",int(rejected)},{"models_executed",false},{"cold_import_verified",false},
            {"p7_parent_admitted",false},{"loaded_qt_core",QDir::fromNativeSeparators(QString::fromWCharArray(qtPath,length))}})
            .toJson(QJsonDocument::Compact).constData()<<std::endl;
        return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
}
