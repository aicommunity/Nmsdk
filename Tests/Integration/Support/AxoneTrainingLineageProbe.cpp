// Qt-only checks of the policy actually used by ModelArchive and both P6 recorders.
#include "AxoneEvaluationLineage.h"
#include "AxoneTrainingLineage.h"
#include <iostream>

namespace {
int checks=0;
void Need(bool value) { if(!value)throw std::runtime_error("lineage_probe_check_"+std::to_string(checks+1));++checks; }
void Reject(QJsonObject value,const QString& key,const QJsonValue& bad) {
    value[key]=bad;const auto invalid=NmsdkTools::InvalidAxoneArchiveLineageField(value);
    Need(invalid && *invalid==key);
}
void RejectBuilder(const QString& run,const QString& report,const QJsonValue& parent,const QJsonValue& analysis) {
    bool rejected=false;
    try {NmsdkTests::AxoneEvaluationLineage(run,report,parent,analysis);}
    catch(const std::runtime_error&) {rejected=true;}
    Need(rejected);
}
}
int main() {
    try {
        const QString hash(64,QLatin1Char('a')),commit(40,QLatin1Char('b'));
        Need(!NmsdkTools::InvalidAxoneArchiveLineageField({}));
        const QJsonObject legacy{{"run_id","legacy"},{"source_commit",commit},
            {"training_report_sha256",hash},{"source_archive_manifest_sha256",hash}};
        Need(!NmsdkTools::InvalidAxoneArchiveLineageField(legacy));
        const auto evaluation=NmsdkTests::AxoneEvaluationLineage("case",hash,hash,hash);
        Need(evaluation.size()==4 && !NmsdkTools::InvalidAxoneArchiveLineageField(evaluation));
        Reject(legacy,"arbitrary_field",hash);
        Reject(legacy,"training_report_sha256",42);
        Reject(legacy,"run_id","");
        Reject(legacy,"run_id",QString(257,QLatin1Char('a')));
        Reject(legacy,"source_commit",commit+"b");
        Reject(legacy,"source_commit",commit.toUpper());
        Reject(evaluation,"parent_training_manifest_sha256",hash.left(63));
        Reject(evaluation,"parent_training_analysis_sha256",hash+"a");
        Reject(evaluation,"parent_training_manifest_sha256",hash.toUpper());
        Reject(evaluation,"parent_training_analysis_sha256",QString(64,QLatin1Char('g')));
        RejectBuilder("case",hash,QJsonValue(QJsonValue::Null),hash);
        RejectBuilder("case",hash,hash,QJsonValue(QJsonValue::Undefined));
        RejectBuilder("case","invalid",hash,hash);
        RejectBuilder("",hash,hash,hash);
        Need(!NmsdkTools::InvalidAxoneArchiveLineageField(QJsonObject{{"run_id",QString(256,QLatin1Char('x'))}}));
        const auto training=NmsdkTests::AxoneTrainingLineage("train",hash,hash);
        Need(training.size()==3 && training["source_input_fingerprint_sha256"]==hash &&
            !NmsdkTools::InvalidAxoneArchiveLineageField(training));
        Reject(training,"source_input_fingerprint_sha256",hash.left(63));
        Reject(training,"source_input_fingerprint_sha256",hash.toUpper());
        Reject(training,"source_input_fingerprint_sha256",42);
        Reject(training,"training_exact",true);
        Reject(training,"training_exact",false);
        Reject(training,"training_attested",true);
        for(const auto& bad:{QJsonValue(QJsonValue::Null),QJsonValue(QJsonValue::Undefined),
            QJsonValue(42),QJsonValue("invalid"),QJsonValue(hash.toUpper())}) {
            bool rejected=false;
            try {NmsdkTests::AxoneTrainingLineage("train",hash,bad);}
            catch(const std::runtime_error&) {rejected=true;}
            Need(rejected);
        }
        bool badReport=false;
        try {NmsdkTests::AxoneTrainingLineage("train","invalid",hash);}
        catch(const std::runtime_error&) {badReport=true;}
        Need(badReport);
        std::cout<<"checks="<<checks<<"; neuron_models=0\n";return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
