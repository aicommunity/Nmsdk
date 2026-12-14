// Actual archived metadata only. No engine/model initialization or Calculate.
#include "AxoneMainRecoveredEvaluation.h"
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <iostream>

namespace {
int checks=0;
void Need(bool value){if(!value)throw std::runtime_error("recovered_parent_probe_"+std::to_string(checks+1));++checks;}
void Check(const QJsonObject& f){
    NmsdkTests::ValidateAxoneMainRecoveredParent(f["binding"].toObject(),f["native"].toObject(),f["analysis"].toObject(),
        f["checked"].toObject(),f["original_native"].toObject(),f["readback_pointer"].toObject(),
        f["readback"].toObject(),f["archive"].toObject());
}
template<class Mutate>void Reject(QJsonObject f,Mutate mutate){
    mutate(f);bool rejected=false;try{Check(f);}catch(const std::runtime_error&){rejected=true;}Need(rejected);
}
}
int main(int argc,char** argv){
    try{
        Need(argc==2);const QDir folder(QString::fromLocal8Bit(argv[1]));const auto files=folder.entryList({"*.json"},QDir::Files);
        Need(files.size()==10);
        for(const auto& name:files){
            QFile file(folder.filePath(name));Need(file.open(QIODevice::ReadOnly));QJsonParseError error;
            const auto document=QJsonDocument::fromJson(file.readAll(),&error);
            Need(error.error==QJsonParseError::NoError && document.isObject());const auto f=document.object();
            Need(f["models_executed"]==QJsonValue(false) && f["scientific_execution_authorized"]==QJsonValue(false));
            Check(f);++checks;const auto b=f["binding"].toObject(),e=b["recovery_evidence"].toObject();
            const auto parents=NmsdkTests::AxoneMainTrainingLineageParents(b);
            Need(parents["native"]==e["original_native_pointer"].toObject()["manifest_sha256"]);
            Need(parents["analysis"]==e["original_readback_pointer"].toObject()["manifest_sha256"]);
            Reject(f,[](auto& v){auto n=v["original_native"].toObject(),s=n["status"].toObject();s["native_checks_passed"]=true;n["status"]=s;v["original_native"]=n;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject();b["training_complete"]=!b["training_complete"].toBool();v["binding"]=b;});
            Reject(f,[](auto& v){auto a=v["archive"].toObject();a["sha256"]=QString(64,'0');v["archive"]=a;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject();b["provenance_kind"]="pretend_recovery";v["binding"]=b;});
            Reject(f,[](auto& v){auto b=v["binding"].toObject(),e=b["recovery_evidence"].toObject();e["new_training"]=true;b["recovery_evidence"]=e;v["binding"]=b;});
            Reject(f,[](auto& v){auto n=v["native"].toObject(),m=n["manifest"].toObject();m["sha256"]=QString(64,'0');n["manifest"]=m;v["native"]=n;});
            Reject(f,[](auto& v){auto r=v["readback"].toObject();r["cases"]=QJsonArray();v["readback"]=r;});
            Reject(f,[](auto& v){auto a=v["checked"].toObject();a["original_native_failure_promoted"]=true;v["checked"]=a;});
            auto bad=b,be=e,n=e["original_native_pointer"].toObject();n["manifest_sha256"]=b["native_pointer"].toObject()["manifest_sha256"];
            be["original_native_pointer"]=n;bad["recovery_evidence"]=be;bool rejected=false;
            try{NmsdkTests::AxoneMainTrainingLineageParents(bad);}catch(const std::runtime_error&){rejected=true;}Need(rejected);
        }
        std::cout<<"checks="<<checks<<"; actual_metadata_cases="<<files.size()<<"; neuron_models=0\n";return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
