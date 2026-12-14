// Actual sealed metadata only; no model initialization or Calculate.
#include "AxoneMainRetainedTrainingParent.h"
#include "AxoneMainRecoveredEvaluation.h"
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <iostream>

namespace {
int checks=0;
void Need(bool v){if(!v)throw std::runtime_error("retained_probe_"+std::to_string(checks+1));++checks;}
void Check(const QJsonObject& f){NmsdkTests::ValidateAxoneMainRetainedParent(f["binding"].toObject(),f["native"].toObject(),
    f["analysis"].toObject(),f["checked"].toObject(),f["archive"].toObject());}
template<class Mutate>void Reject(QJsonObject f,Mutate mutate){
    mutate(f);bool rejected=false;try{Check(f);}catch(const std::runtime_error&){rejected=true;}Need(rejected);
}
}
int main(int argc,char** argv){
    try{
        Need(argc==2);const QDir dir(QString::fromLocal8Bit(argv[1]));const auto files=dir.entryList({"*.json"},QDir::Files);Need(files.size()==2);
        for(const auto& name:files){
            QFile file(dir.filePath(name));Need(file.open(QIODevice::ReadOnly));QJsonParseError error;
            const auto doc=QJsonDocument::fromJson(file.readAll(),&error);Need(error.error==QJsonParseError::NoError && doc.isObject());
            const auto f=doc.object(),b=f["binding"].toObject();Need(f["models_executed"]==QJsonValue(false) &&
                f["scientific_execution_authorized"]==QJsonValue(false));Check(f);++checks;
            const auto parents=NmsdkTests::AxoneMainTrainingLineageParents(b);
            Need(parents["native"]==b["native_pointer"].toObject()["manifest_sha256"]);
            Need(parents["analysis"]==b["analysis_pointer"].toObject()["manifest_sha256"]);
            Need(!NmsdkTests::AxoneMainRecoveredParent(b));
            Reject(f,[](auto& v){auto b=v["binding"].toObject();b["training_native_execution_verified"]=true;v["binding"]=b;});
            Reject(f,[](auto& v){auto n=v["native"].toObject(),s=n["status"].toObject();s["native_checks_passed"]=true;n["status"]=s;v["native"]=n;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject();b["diagnostic_due_to_parent_capture"]=false;v["binding"]=b;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject();b["case_id"]="another_case";v["binding"]=b;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject();b["training_complete"]=false;v["binding"]=b;});
            Reject(f,[](auto& v){auto a=v["archive"].toObject();a["sha256"]=QString(64,'0');v["archive"]=a;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject(),e=b["retained_evidence"].toObject();e["new_training"]=true;b["retained_evidence"]=e;v["binding"]=b;});
            Reject(f,[](auto& v){auto c=v["checked"].toObject(),i=c["input_bundle"].toObject();i["original_inner_after_present"]=true;c["input_bundle"]=i;v["checked"]=c;});
            Reject(f,[](auto& v){auto n=v["native"].toObject(),m=n["manifest"].toObject();m["sha256"]=QString(64,'0');n["manifest"]=m;v["native"]=n;});
            Reject(f,[](auto& v){auto c=v["checked"].toObject();c["producer_sha256"]=QString(64,'0');v["checked"]=c;});
        }
        std::cout<<"checks="<<checks<<"; actual_metadata_cases="<<files.size()<<"; neuron_models=0\n";return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
