#include "AxoneRetainedEvaluationPlan.h"
namespace {
struct RetainedPlanFixture {
    QJsonObject original{{"id","declared_fixture"}},corpus,condition;
    RetainedPlanFixture(){
        const QJsonObject target{{"id","target"},{"role","target"}};QJsonArray foils,history;
        for(int i=0;i<256;++i)foils.append(QJsonObject{{"id","foil"+QString::number(i)},{"role","foil"}});
        for(int i=0;i<8;++i)history.append(QJsonObject{{"id","history"+QString::number(i)},{"role","foil"}});
        corpus={{"target",target},{"independent_test_foils",foils},{"historical_matrix",history}};
        condition={{"kind","axone_retained_main_p6_continuation_condition"},{"schema_version",1},{"id","declared_fixture"},
            {"original_runtime_root","0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e"},{"training_repeated",false},
            {"calibration_repeated",false},{"complete_old_windows_repeated",false},{"original_native_execution_verified",false},
            {"original_runtime_uncertainty_preserved",true},{"dynamic_checkpoint",false},{"classifier_accepted",false},
            {"reset_policy","cold_import_then_per_trial_reset"},{"completed_calibration_windows",17},
            {"calibration_state","NoMeasuredGap"},{"threshold",1.},{"frequency_hz",20000},{"end_tick",30000},
            {"completed_test_windows",212},{"completed_prefix_windows",229},{"maximum_new_presentations",54},
            {"windows",NmsdkTests::RetainedMainExpectedWindows(corpus,212)}};
    }
    void Check()const{NmsdkTests::ValidateRetainedMainPlan(condition,original,corpus);}
};
void RetainedReject(const char* key,const QJsonValue& value){RetainedPlanFixture f;f.condition[key]=value;EXPECT_THROW(f.Check(),std::runtime_error);}
QJsonObject RetainedOriginalTimeoutFixture(){return {{"role","native"},{"native_checks_passed",false},
    {"process_closure","bound_windows_job_closed"},{"process_evidence",QJsonObject{{"execution","timeout"},
        {"validity","provenance_missing"},{"cooperative_capture","not_started"}}}};}
}
// Declaration/negative fixtures only: none of these tests constructs a model.
TEST(AxoneRetainedEvaluationPlan,AdmitsTheExactMissingTail){RetainedPlanFixture f;EXPECT_NO_THROW(f.Check());}
TEST(AxoneRetainedEvaluationPlan,RejectsCompleteTestAsPartial){RetainedReject("completed_test_windows",257);}
TEST(AxoneRetainedEvaluationPlan,RejectsFractionalPrefix){RetainedReject("completed_test_windows",212.5);}
TEST(AxoneRetainedEvaluationPlan,RejectsAlreadySavedWindow){RetainedPlanFixture f;auto a=f.condition["windows"].toArray();
    auto row=a[0].toObject();row["id"]="test211";a[0]=row;f.condition["windows"]=a;EXPECT_THROW(f.Check(),std::runtime_error);}
TEST(AxoneRetainedEvaluationPlan,RejectsCalibrationWindow){RetainedPlanFixture f;auto a=f.condition["windows"].toArray();
    auto row=a[0].toObject();row["phase"]="Characterization";a[0]=row;f.condition["windows"]=a;EXPECT_THROW(f.Check(),std::runtime_error);}
TEST(AxoneRetainedEvaluationPlan,RejectsChangedWindowOrder){RetainedPlanFixture f;auto a=f.condition["windows"].toArray();
    const QJsonValue first=a.at(0);a[0]=a[1];a[1]=first;f.condition["windows"]=a;EXPECT_THROW(f.Check(),std::runtime_error);}
TEST(AxoneRetainedEvaluationPlan,RejectsAnotherCorpusInput){RetainedPlanFixture f;auto a=f.condition["windows"].toArray();
    auto row=a[0].toObject();row["corpus_id"]="other";a[0]=row;f.condition["windows"]=a;EXPECT_THROW(f.Check(),std::runtime_error);}
TEST(AxoneRetainedEvaluationPlan,RejectsAChangedWindowBudget){RetainedReject("maximum_new_presentations",55);}
TEST(AxoneRetainedEvaluationPlan,RejectsRepeatedTraining){RetainedReject("training_repeated",true);}
TEST(AxoneRetainedEvaluationPlan,RejectsRepeatedCalibration){RetainedReject("calibration_repeated",true);}
TEST(AxoneRetainedEvaluationPlan,RejectsPromotedOldNative){RetainedReject("original_native_execution_verified",true);}
TEST(AxoneRetainedEvaluationPlan,RejectsDynamicCheckpoint){RetainedReject("dynamic_checkpoint",true);}
TEST(AxoneRetainedEvaluationPlan,RejectsChangedThreshold){RetainedReject("threshold",.5);}
TEST(AxoneRetainedEvaluationPlan,RejectsAnAcceptedClassifier){RetainedReject("classifier_accepted",true);}
TEST(AxoneRetainedEvaluationPlan,AdmitsClosedOriginalTimeout){EXPECT_NO_THROW(NmsdkTests::ValidateRetainedMainOriginalStatus(RetainedOriginalTimeoutFixture()));}
TEST(AxoneRetainedEvaluationPlan,RejectsOpenOriginalJob){auto f=RetainedOriginalTimeoutFixture();f["process_closure"]="unknown";
    EXPECT_THROW(NmsdkTests::ValidateRetainedMainOriginalStatus(f),std::runtime_error);}
TEST(AxoneRetainedEvaluationPlan,RejectsSuccessfulOriginalProcess){auto f=RetainedOriginalTimeoutFixture();auto p=f["process_evidence"].toObject();
    p["execution"]="completed";f["process_evidence"]=p;EXPECT_THROW(NmsdkTests::ValidateRetainedMainOriginalStatus(f),std::runtime_error);}
TEST(AxoneRetainedEvaluationPlan,RejectsTransferredCaptureStatus){auto f=RetainedOriginalTimeoutFixture();auto p=f["process_evidence"].toObject();
    p["cooperative_capture"]="completed";f["process_evidence"]=p;EXPECT_THROW(NmsdkTests::ValidateRetainedMainOriginalStatus(f),std::runtime_error);}
