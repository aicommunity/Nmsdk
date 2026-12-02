// Actual Qt writer and study-index integration; no engine or neuron libraries.
#include "AxoneStudyArtifacts.h"
#include <QJsonDocument>
#include <iostream>
#ifdef Q_OS_WIN
#include <Windows.h>
#endif

namespace {
QJsonArray checks;
void Check(const char* name,bool value){if(!value)throw std::runtime_error(name);checks.append(name);}
template<class F> void Reject(const char* name,const char* expected,F operation){
    bool rejected=false;
    try{operation();}catch(const std::runtime_error& error){rejected=std::string(error.what())==expected;}
    Check(name,rejected);
}
}
int main(){
    try{
        NmsdkTests::AxoneStudyArtifacts files("AxoneFramedProbe/valid");
        auto writer=files.BeginFramed("window.csv",4*NmsdkTests::AxoneFramedArtifact::FrameRawLimit);
        writer->Append("tick,value\n");
        for(int i=0;i<12000;++i)writer->Append(QByteArray::number(i)+','+QByteArray::number((i*37)%997)+'\n');
        const auto record=files.FinishFramed(*writer);
        Check("framed_record_dimensions",record["encoding"]==QJsonValue("qt-qcompress-frames-v1") &&
            record["frame_count"].toInt()>=2 && record["raw_bytes"].toInt()>65536);
        Check("raw_pending_buffer_bounded",writer->PeakPendingRawBytes()==65536);
        const QDir valid(writer->Directory());
        Check("stored_file_size_matches",QFile(valid.filePath(record["path"].toString())).size()==record["stored_bytes"].toInt());
        Reject("double_finish_rejected","axone_framed_artifact_not_complete",[&]{writer->Finish();});
        Reject("append_after_finish_rejected","axone_framed_artifact_not_open",[&]{writer->Append("x");});
        Reject("existing_file_rejected","axone_framed_artifact_fresh_file_required",[&]{files.BeginFramed("window.csv",100);});
        Reject("zero_budget_rejected","axone_framed_artifact_budget_invalid",[&]{files.BeginFramed("zero.csv",0);});
        const QDir parent(QString::fromLocal8Bit(std::getenv("TIMELEARNER_EXECUTION_OUTPUT")));
        Check("negative_directory_created",parent.mkpath("AxoneFramedProbe/negative"));
        const QDir negative(parent.filePath("AxoneFramedProbe/negative"));
        NmsdkTests::AxoneFramedArtifact empty(negative,"empty.csv",100);
        Reject("empty_stream_rejected","axone_framed_artifact_not_complete",[&]{empty.Finish();});
        NmsdkTests::AxoneFramedArtifact bounded(negative,"bounded.csv",4);
        Reject("over_budget_append_rejected","axone_framed_artifact_raw_budget_exceeded",[&]{bounded.Append("12345");});
        Reject("failed_stream_cannot_finish","axone_framed_artifact_not_complete",[&]{bounded.Finish();});
        NmsdkTests::AxoneFramedArtifact oversized(negative,"oversized.csv",131072);
        Reject("oversized_append_rejected","axone_framed_artifact_raw_budget_exceeded",[&]{oversized.Append(QByteArray(65537,'x'));});
        NmsdkTests::AxoneFramedArtifact foreign(negative,"foreign.csv",100);
        foreign.Append("x");
        Reject("foreign_stream_not_added","axone_study_foreign_stream",[&]{files.FinishFramed(foreign);});
        const QJsonObject legacy{{"scope","legacy_format_unchanged"},{"value",17}};
        files.Json("legacy.json",legacy);
        files.Finish(QJsonObject{{"kind","axone_framed_artifact_cpp_fixture"},{"schema_version",1},
            {"models_executed",false},{"fixture_rows",12000}});
        QFile study(valid.filePath("study.json"));
        Check("study_index_retains_both_formats",study.open(QIODevice::ReadOnly) &&
            QJsonDocument::fromJson(study.readAll()).object()["artifacts"].toArray().size()==2);
        QString loadedQt;
#ifdef Q_OS_WIN
        wchar_t modulePath[32768];
        const auto count=GetModuleFileNameW(GetModuleHandleW(L"Qt5Core.dll"),modulePath,32768);
        if(!count || count>=32768)throw std::runtime_error("qt_core_module_path_not_captured");
        loadedQt=QString::fromWCharArray(modulePath,int(count));
#endif
        const QJsonObject result{{"kind","axone_framed_artifact_cpp_probe"},{"checks_passed",checks.size()},
            {"checks",checks},{"models_executed",false},{"fixture_rows",12000},
            {"raw_pending_peak_bytes",int(writer->PeakPendingRawBytes())},
            {"loaded_qt_core",loadedQt},{"valid_study_relative","AxoneFramedProbe/valid/study.json"}};
        std::cout<<QJsonDocument(result).toJson(QJsonDocument::Compact).constData()<<'\n';return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
}
