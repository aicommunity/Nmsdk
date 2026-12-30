cmake_minimum_required(VERSION 3.16)

message(STATUS "Libraries integration tests directory created")

set(PULSELIB_TEST_OUTPUT_DIR "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}")

set(NMSDK_TRAINING_ALGORITHM_SOURCE_ROOT "${CMAKE_SOURCE_DIR}")
set(NMSDK_TRAINING_ALGORITHM_RUNTIME "${PULSELIB_TEST_OUTPUT_DIR}")
include("${CMAKE_CURRENT_LIST_DIR}/TrainingAlgorithms.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/NativeJson.cmake")
include("${CMAKE_CURRENT_LIST_DIR}/RuntimeCapture.cmake")

add_executable(Test_Rdk_RuntimeDescriptions
    Test_Rdk_RuntimeDescriptions.cpp ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp)
target_link_libraries(Test_Rdk_RuntimeDescriptions PRIVATE rdk.static.qt
    Rdk-HardwareLib.qt Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt
    GTest::gtest Nmsdk::Qt::Core)
target_include_directories(Test_Rdk_RuntimeDescriptions PRIVATE
    ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include ${CMAKE_SOURCE_DIR}/Rdk/Core
    ${CMAKE_SOURCE_DIR}/Libraries)
set_target_properties(Test_Rdk_RuntimeDescriptions PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}")
add_test(NAME Rdk_RuntimeDescriptions COMMAND Test_Rdk_RuntimeDescriptions)
set_tests_properties(Rdk_RuntimeDescriptions PROPERTIES WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}")

# Diagnostic domain hypotheses are distinct from accepted training evidence.
add_executable(Test_PulseLib_ResponseDomains
    Test_PulseLib_ResponseDomains.cpp ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/ResponseDomainAssociation.cpp)
target_link_libraries(Test_PulseLib_ResponseDomains PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_ResponseDomains PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}")
add_test(NAME PulseLib_ResponseDomains COMMAND Test_PulseLib_ResponseDomains)
set_tests_properties(PulseLib_ResponseDomains PROPERTIES WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner;diagnostic")

# The matched-omission operational selector compiles its actual production
# implementation. This pure target does not replace native runner acceptance.
add_executable(Test_PulseLib_MatchedOmissionAssignment
    Test_PulseLib_MatchedOmissionAssignment.cpp ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MatchedOmissionValidation.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MatchedOmissionAssignment.cpp)
target_link_libraries(Test_PulseLib_MatchedOmissionAssignment PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_MatchedOmissionAssignment PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}")
add_test(NAME PulseLib_MatchedOmissionAssignment COMMAND Test_PulseLib_MatchedOmissionAssignment)
set_tests_properties(PulseLib_MatchedOmissionAssignment PROPERTIES
    WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner")

# Geometry-only opt-in diagnostic. Context/native/Train gates remain separate.
add_executable(Test_PulseLib_DeclaredWindowBasinAssignment
    Test_PulseLib_DeclaredWindowBasinAssignment.cpp ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/DeclaredWindowBasinAssignment.cpp)
target_link_libraries(Test_PulseLib_DeclaredWindowBasinAssignment PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_DeclaredWindowBasinAssignment PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}")
add_test(NAME PulseLib_DeclaredWindowBasinAssignment COMMAND Test_PulseLib_DeclaredWindowBasinAssignment)
set_tests_properties(PulseLib_DeclaredWindowBasinAssignment PROPERTIES
    WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner;diagnostic")

# Pure candidate-window arithmetic. No native/storage admission is provided.
add_executable(Test_PulseLib_CandidateWindowPolicy
    Test_PulseLib_CandidateWindowPolicy.cpp ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/CandidateWindowPolicy.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/TrainingCapacitance.cpp)
target_link_libraries(Test_PulseLib_CandidateWindowPolicy PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_CandidateWindowPolicy PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}")
add_test(NAME PulseLib_CandidateWindowPolicy COMMAND Test_PulseLib_CandidateWindowPolicy)
set_tests_properties(PulseLib_CandidateWindowPolicy PROPERTIES
    WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner;arithmetic")

# Fast observer/clock checks compile the actual production implementation.
# Keep the same cases in the full storage target: this unit executable does
# not replace native lifecycle, storage, routing or physical response gates.
add_executable(Test_PulseLib_ProbeAlgorithms
    Test_PulseLib_ProbeObservation.cpp
    ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/ProbeObservation.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/StimulusSubset.cpp
)
target_link_libraries(Test_PulseLib_ProbeAlgorithms PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_ProbeAlgorithms PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}"
)
add_test(NAME PulseLib_ProbeAlgorithms COMMAND Test_PulseLib_ProbeAlgorithms)
set_tests_properties(PulseLib_ProbeAlgorithms PROPERTIES
    WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner")

# Exercise certificate validation against the production implementations.
# Physical storage/scheduler checks remain in StorageComponents below.
add_executable(Test_PulseLib_VerificationAlgorithms
    Test_PulseLib_FinalVerification.cpp
    ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/ProbeObservation.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/FinalVerification.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/CandidateWindowContractValidation.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/CompositeTrainingMeasurement.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/StimulusSubset.cpp
)
target_link_libraries(Test_PulseLib_VerificationAlgorithms PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_VerificationAlgorithms PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}"
)
add_test(NAME PulseLib_VerificationAlgorithms COMMAND Test_PulseLib_VerificationAlgorithms)
set_tests_properties(PulseLib_VerificationAlgorithms PROPERTIES
    WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner")

# Presentation planning is distinct from a native response or training result.
add_executable(Test_PulseLib_StimulusSubset
    Test_PulseLib_StimulusSubset.cpp
    ../Support/ProbeAlgorithmMain.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/StimulusSubset.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/ProbeObservation.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/FinalVerification.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/CandidateWindowContractValidation.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/CompositeTrainingMeasurement.cpp
)
target_link_libraries(Test_PulseLib_StimulusSubset PRIVATE GTest::gtest Nmsdk::Qt::Core)
set_target_properties(Test_PulseLib_StimulusSubset PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${PULSELIB_TEST_OUTPUT_DIR}"
)
add_test(NAME PulseLib_StimulusSubset COMMAND Test_PulseLib_StimulusSubset)
set_tests_properties(PulseLib_StimulusSubset PROPERTIES
    WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}" LABELS "unit;timelearner")

add_executable(Test_PulseLib_StorageComponents
    ${CMAKE_SOURCE_DIR}/Rdk/Tests/Unit/Engine/UComponent/Test_UComponent_Lifecycle.cpp
    Test_PulseLib_AxoneLifecycle.cpp
    Test_PulseLib_AxoneConductionObservation.cpp
    Test_PulseLib_AxoneSegmentDiagnostic.cpp
    Test_PulseLib_AxoneLocalTimingRule.cpp
    Test_PulseLib_AxoneRegenerationDiagnostic.cpp
    Test_PulseLib_AxoneHistoricalSourceClock.cpp
    Test_PulseLib_AxoneCommonInputCorpus.cpp
    Test_PulseLib_AxoneReceiverKernel.cpp
    Test_PulseLib_AxoneCanonicalStudy.cpp
    Test_PulseLib_PassiveDendriticTransfer.cpp
    Test_PulseLib_RecognitionSomaLayout.cpp
    Test_PulseLib_AxoneBurstDiagnostic.cpp
    Test_PulseLib_AxoneManualSynchronization.cpp
    Test_PulseLib_AxoneTimeLearner.cpp
    Test_PulseLib_AxoneRecoveryDiagnostic.cpp
    Test_PulseLib_AxoneIdealReceiver.cpp
    Test_PulseLib_AxoneMeasuredVerification.cpp
    Test_PulseLib_AxoneReceiverEdit.cpp
    Test_PulseLib_AxoneNativeProbe.cpp
    Test_PulseLib_AxoneP8ScientificTrainCal.cpp
    Test_PulseLib_AxoneP8ScientificEvaluation.cpp
    Test_PulseLib_AxoneP8LeafReplay.cpp
    Test_PulseLib_AxoneManagedTraining.cpp
    Test_PulseLib_AxoneLocalTraining.cpp
    Test_PulseLib_AxoneManagedPilot.cpp
    Test_PulseLib_AxoneNodeStorageProfile.cpp
    Test_PulseLib_FinalVerification.cpp
    Test_PulseLib_DeclaredWindowBasinAssignment.cpp
    Test_PulseLib_MatchedOmissionEvidence.cpp
    Test_PulseLib_MatchedOmissionAssignment.cpp
    Test_PulseLib_StimulusSubset.cpp
    Test_PulseLib_StorageComponents.cpp
    Test_PulseLib_DatasetFileValidation.cpp
    Test_PulseLib_DatasetClock.cpp
    Test_PulseLib_DendrSource.cpp
    Test_PulseLib_DendrNumericalPreview.cpp
    Test_PulseLib_NeuronGrowth.cpp
    Test_PulseLib_TimeLearnerResistance.cpp
    Test_PulseLib_Observations.cpp
    Test_PulseLib_IsiTemplateValidation.cpp
    Test_PulseLib_LifecycleContracts.cpp
    Test_PulseLib_FrequencyBoundary.cpp
    Test_PulseLib_TimingPropertyContracts.cpp
    Test_PulseLib_ResistanceStepOwnership.cpp
    Test_PulseLib_DelayOwnership.cpp
    Test_PulseLib_HotReadoutReset.cpp
    Test_PulseLib_LegacyLifecycleReturn.cpp
    Test_PulseLib_LoadedLearnerReadout.cpp
    Test_PulseLib_ModelInspection.cpp
    Test_PulseLib_ModelRoundtrip.cpp
    Test_PulseLib_ClassImages.cpp
    Test_PulseLib_StorageProfiles.cpp
    Test_PulseLib_AdditionalStorageProfiles.cpp
    Test_PulseLib_ModelIdentity.cpp
    Test_PulseLib_NativeObserverCost.cpp
    Test_PulseLib_ModelArchive.cpp
    Test_PulseLib_RecordedExportCost.cpp
    Test_PulseLib_NativeLoadHistory.cpp
    Test_PulseLib_ControllerCompatibility.cpp
    Test_PulseLib_ColdComparison.cpp
    Test_PulseLib_MatchedTraining.cpp
    Test_PulseLib_MatchedPhysicalEvaluation.cpp
    Test_PulseLib_LegacyGrowthRouting.cpp
    Test_PulseLib_LegacyController.cpp
    Test_PulseLib_ProbeObservation.cpp
    Test_PulseLib_NativeProbe.cpp
    Test_PulseLib_NativeExecution.cpp
    Test_PulseLib_NativeJobSource.cpp
    Test_PulseLib_NativeJson.cpp
    Test_PulseLib_SinglePulseCharacterization.cpp
    Test_PulseLib_PreparedModel.cpp
    Test_PulseLib_PhysicalModelData.cpp
    Test_Rdk_PortableXml.cpp
    Test_PulseLib_FinalVerification.cpp
    Test_PulseLib_BoundedTraining.cpp
    Test_PulseLib_ClassicInputRoundRobin.cpp
    Test_PulseLib_N0Geometry.cpp
    Test_PulseLib_N0LengthFamily.cpp
    Test_PulseLib_CompositeTraining.cpp
    Test_PulseLib_RawRecordStorage.cpp
    Test_PulseLib_CandidateWindowDeclarations.cpp
    Test_PulseLib_CandidateWindowProposalData.cpp
    Test_PulseLib_MeasuredResistanceSearch.cpp
    Test_PulseLib_MeasuredSynapseCountSearch.cpp
    Test_PulseLib_MeasuredLengthSearch.cpp
    Test_PulseLib_ModerateLengthSearch.cpp
    Test_PulseLib_MeasuredCapacitanceSearch.cpp
    Test_PulseLib_TrainingCapacitance.cpp
    Test_PulseLib_CapacitanceContexts.cpp
    Test_PulseLib_NativeModelEditor.cpp
    Test_PulseLib_InitialThreshold.cpp
    Test_PulseLib_CalibrationOwnership.cpp
    Test_PulseLib_PostTuneConfiguration.cpp
    Test_PulseLib_FixedPostTune.cpp
    Test_PulseLib_PhaseLifecycle.cpp
    Test_PulseLib_PostTuneProbeThreshold.cpp
    Test_PulseLib_FinalizationBoundary.cpp
    Test_PulseLib_SoloThresholdTrace.cpp
    Test_PulseLib_ConfigDialect.cpp
    Test_PulseLib_LearnerModes.cpp
    Test_PulseLib_ParameterLifecycle.cpp
    Test_PulseLib_Main.cpp
)

option(NMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS
    "Enable explicitly staged recorded-model tests for owned native gates" OFF)
set_source_files_properties(Test_PulseLib_AxoneCommonInputCorpus.cpp Test_PulseLib_AxoneCanonicalStudy.cpp
    Test_PulseLib_AxoneNativeProbe.cpp
    Test_PulseLib_PassiveDendriticTransfer.cpp PROPERTIES
    COMPILE_DEFINITIONS "NMSDK_AXONE_CORPUS_ROOT=\"${CMAKE_SOURCE_DIR}\"")
if(NMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS)
    target_compile_definitions(Test_PulseLib_StorageComponents PRIVATE NMSDK_RECORDED_MODEL_INPUT_TESTS=1)
endif()

target_sources(Test_PulseLib_StorageComponents PRIVATE
    ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp
    ${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp
)

target_link_libraries(Test_PulseLib_StorageComponents
    PRIVATE
        rdk.static.qt
        Rdk-HardwareLib.qt
        Nmsdk-MotionControlLib.qt
        Nmsdk-PulseLib.qt
        GTest::gtest
)

if(MSVC)
    # Real model-editor/lifecycle fixtures instantiate enough component and
    # property templates to exceed the standard COFF section count.
    target_compile_options(Test_PulseLib_StorageComponents PRIVATE /bigobj)
endif()

target_include_directories(Test_PulseLib_StorageComponents
    PRIVATE
        ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include
        ${CMAKE_SOURCE_DIR}/Rdk/Core
        ${CMAKE_SOURCE_DIR}/Libraries
)

set_target_properties(Test_PulseLib_StorageComponents PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY                 "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG           "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE         "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO  "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL      "${PULSELIB_TEST_OUTPUT_DIR}"
)

# Owned archive studies require explicit native-gate identities, external
# output and frozen input references. Keep their cases in the executable for
# those gates, without starting hours of experiments through generic CTest.
add_test(NAME PulseLib_StorageComponents COMMAND Test_PulseLib_StorageComponents
    --gtest_filter=-NativeRecordedRecoveryArchive.*:AxoneCanonicalStudy.*:P3Passive/PassiveDendriticTransfer.*:PassiveTransferFeatureCheck.*:RecognitionSomaLayoutCheck.*:P5LocalM4/AxoneLocalM4Study.*:P5AllSpansLocalM4/AxoneLocalM4Study.*:P6LocalM4/AxoneLocalM4Evaluation.*:P6AllSpansLocalM4/AxoneLocalM4Evaluation.*:P4Main/AxoneMainStudy.*:P6Main/AxoneMainEvaluation.*:P4Dendritic/MainDendriticStudy.*:AxoneP8ScientificTrainCal.*:AxoneP8ScientificEvaluation.*:AxoneP8LeafReplay.*)
set_tests_properties(PulseLib_StorageComponents PROPERTIES WORKING_DIRECTORY "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}")

# Historical experiments are controlled externally; production learner/trainer
# implementations are linked unchanged. All replay tooling lives in Scripts.
find_package(nlohmann_json CONFIG REQUIRED)
add_executable(ClassicStructTrainReplay
    ${CMAKE_SOURCE_DIR}/Scripts/ClassicStructTrain/replay.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp
    ${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp
)
target_link_libraries(ClassicStructTrainReplay PRIVATE
    rdk.static.qt Rdk-BasicLib.qt Rdk-CvBasicLib.qt
    Rdk-HardwareLib.qt Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt
    Nmsdk::Qt::Core Nmsdk::Qt::Network Nmsdk::Qt::Sql
    Nmsdk::Qt::Xml Nmsdk::Qt::Concurrent nlohmann_json::nlohmann_json
)
target_include_directories(ClassicStructTrainReplay PRIVATE
    ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include ${CMAKE_SOURCE_DIR}/Libraries
)
if(MSVC)
    target_compile_options(ClassicStructTrainReplay PRIVATE /utf-8)
endif()
include(${CMAKE_SOURCE_DIR}/cmake/DeployVcpkgDlls.cmake)
deploy_vcpkg_dlls(ClassicStructTrainReplay)

# A separate Release executable allows read-only saved-project/context audits
# without replacing the controller while a long inference matrix is running.
add_executable(ClassicSavedStateCheck
    ${CMAKE_SOURCE_DIR}/Scripts/ClassicStructTrain/replay.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp
    ${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp
)
target_link_libraries(ClassicSavedStateCheck PRIVATE
    rdk.static.qt Rdk-BasicLib.qt Rdk-CvBasicLib.qt
    Rdk-HardwareLib.qt Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt
    Nmsdk::Qt::Core Nmsdk::Qt::Network Nmsdk::Qt::Sql
    Nmsdk::Qt::Xml Nmsdk::Qt::Concurrent nlohmann_json::nlohmann_json
)
target_include_directories(ClassicSavedStateCheck PRIVATE
    ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include ${CMAKE_SOURCE_DIR}/Libraries
)
if(MSVC)
    target_compile_options(ClassicSavedStateCheck PRIVATE /utf-8)
endif()
deploy_vcpkg_dlls(ClassicSavedStateCheck)

add_executable(ClassicTrainingRepro
    ${CMAKE_SOURCE_DIR}/Scripts/ClassicStructTrain/replay.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp
    ${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp
)
get_target_property(_classic_repro_links ClassicStructTrainReplay LINK_LIBRARIES)
target_link_libraries(ClassicTrainingRepro PRIVATE ${_classic_repro_links})
target_include_directories(ClassicTrainingRepro PRIVATE
    ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include ${CMAKE_SOURCE_DIR}/Libraries)
if(MSVC)
    target_compile_options(ClassicTrainingRepro PRIVATE /utf-8)
endif()
deploy_vcpkg_dlls(ClassicTrainingRepro)

# Opt-in canonical runtime location for the historical experiment workflow.
# The shared folder is used only by Release, never by a Debug configuration.
set(NMSDK_CLASSIC_RUNTIME_DIR "" CACHE PATH "Classic experiment Release runtime directory")
if(NMSDK_CLASSIC_RUNTIME_DIR)
    if(NOT CMAKE_BUILD_TYPE STREQUAL "Release")
        message(FATAL_ERROR "NMSDK_CLASSIC_RUNTIME_DIR requires a single-config Release build")
    endif()
    foreach(_classic_target NeuroModelerConsole ClassicStructTrainReplay ClassicSavedStateCheck ClassicTrainingRepro Test_PulseLib_StorageComponents)
        set_target_properties(${_classic_target} PROPERTIES
            RUNTIME_OUTPUT_DIRECTORY "${NMSDK_CLASSIC_RUNTIME_DIR}"
            RUNTIME_OUTPUT_DIRECTORY_RELEASE "${NMSDK_CLASSIC_RUNTIME_DIR}")
    endforeach()
endif()
add_executable(Test_IntervalScale Test_IntervalScale.cpp)
target_link_libraries(Test_IntervalScale PRIVATE rdk.static.qt)
add_test(NAME PulseLib_IntervalScale COMMAND Test_IntervalScale
    "${CMAKE_CURRENT_SOURCE_DIR}/data/IntervalScale.xml")

add_executable(Test_PacketLimits Test_PacketLimits.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTimingRule.cpp")
target_include_directories(Test_PacketLimits PRIVATE "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
target_compile_features(Test_PacketLimits PRIVATE cxx_std_17)
add_test(NAME PulseLib_PacketLimits COMMAND Test_PacketLimits)
set_tests_properties(PulseLib_PacketLimits PROPERTIES LABELS "PacketMode")

option(NMSDK_ENABLE_PACKET_PROJECT_TESTS "Run slow Packet25 projects with NeuroModelerConsole" OFF)
if(NMSDK_ENABLE_PACKET_PROJECT_TESTS AND CMAKE_SYSTEM_NAME STREQUAL "Linux")
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    foreach(method IN ITEMS A D)
        add_test(NAME PulseLib_PacketProject_${method}
            COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/Test_PacketProject.py"
                    "${CMAKE_SOURCE_DIR}" "$<TARGET_FILE:NeuroModelerConsole>" "${method}")
        set_tests_properties(PulseLib_PacketProject_${method} PROPERTIES
            LABELS "PacketMode;long" TIMEOUT 2800)
        add_test(NAME PulseLib_PacketPlain_${method}
            COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/Test_PacketPlain.py"
                    "${CMAKE_SOURCE_DIR}" "$<TARGET_FILE:NeuroModelerConsole>" "${method}")
        set_tests_properties(PulseLib_PacketPlain_${method} PROPERTIES
            LABELS "PacketMode;long" TIMEOUT 2400)
    endforeach()
endif()

add_executable(PulseLibIntervalTuner
    PulseLibIntervalTuner.cpp
)

target_sources(PulseLibIntervalTuner PRIVATE
    ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp
    ${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp
)

target_link_libraries(PulseLibIntervalTuner
    PRIVATE
        rdk.static.qt
        Rdk-HardwareLib.qt
        Nmsdk-MotionControlLib.qt
        Nmsdk-PulseLib.qt
)

target_include_directories(PulseLibIntervalTuner
    PRIVATE
        ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include
        ${CMAKE_SOURCE_DIR}/Rdk/Core
        ${CMAKE_SOURCE_DIR}/Libraries
)

set_target_properties(PulseLibIntervalTuner PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY                 "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG           "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE         "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO  "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL      "${PULSELIB_TEST_OUTPUT_DIR}"
)

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_Unified EXCLUDE_FROM_ALL
    Unified/U03/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_Unified PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_Unified PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_Unified PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_SegmentedPattern EXCLUDE_FROM_ALL
    Unified/U04/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_SegmentedPattern PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_SegmentedPattern PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_SegmentedPattern PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_FixedTopology EXCLUDE_FROM_ALL
    Unified/U05/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_FixedTopology PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_FixedTopology PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_FixedTopology PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_OmissionThreshold EXCLUDE_FROM_ALL
    Unified/U05/Threshold/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_OmissionThreshold PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_OmissionThreshold PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_OmissionThreshold PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_ResponseWidth EXCLUDE_FROM_ALL
    Unified/U05/Width/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_ResponseWidth PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_ResponseWidth PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_ResponseWidth PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_ToleranceThreshold EXCLUDE_FROM_ALL
    Unified/U05/Corners/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_ToleranceThreshold PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_ToleranceThreshold PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_ToleranceThreshold PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_RelayProbe EXCLUDE_FROM_ALL
    Unified/U05/Adaptive/queries.cpp)
target_link_libraries(Test_PulseLib_RelayProbe PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_RelayProbe PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_RelayProbe PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_Topology EXCLUDE_FROM_ALL
    Unified/U06/Native.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_Topology PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_Topology PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_Topology PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_Scope EXCLUDE_FROM_ALL
    Unified/U05/Scope/Native.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_Scope PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_Scope PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_Scope PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_ReturnProbe EXCLUDE_FROM_ALL
    Unified/U05/Return/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_ReturnProbe PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_ReturnProbe PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_ReturnProbe PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

add_executable(Test_PulseLib_ProbeInterval EXCLUDE_FROM_ALL
    Unified/U05/Interval/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_ProbeInterval PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_ProbeInterval PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_ProbeInterval PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_ProbeReserve EXCLUDE_FROM_ALL
    Unified/U05/Reserve/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_ProbeReserve PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_ProbeReserve PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_ProbeReserve PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_PathAcceptance EXCLUDE_FROM_ALL
    Unified/U05/Acceptance/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_PathAcceptance PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_PathAcceptance PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_PathAcceptance PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_JointMargin EXCLUDE_FROM_ALL
    Unified/U05/Adaptive/margin.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_JointMargin PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_JointMargin PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_JointMargin PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_RelayDeadline EXCLUDE_FROM_ALL
    Unified/U05/Deadline/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_RelayDeadline PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_RelayDeadline PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_RelayDeadline PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_RelayWindow EXCLUDE_FROM_ALL
    Unified/U05/Window/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_RelayWindow PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_RelayWindow PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_RelayWindow PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_RelayRecovery EXCLUDE_FROM_ALL
    Unified/U05/Recovery/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_RelayRecovery PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_RelayRecovery PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_RelayRecovery PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_IntervalRelay EXCLUDE_FROM_ALL
    Unified/U05/Memory/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_IntervalRelay PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_IntervalRelay PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_IntervalRelay PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_OverlappingRelay EXCLUDE_FROM_ALL
    Unified/U05/Overlap/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_OverlappingRelay PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_OverlappingRelay PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_OverlappingRelay PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_StagedRelay EXCLUDE_FROM_ALL
    Unified/U05/Stages/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_StagedRelay PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_StagedRelay PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_StagedRelay PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_IterativeRelay EXCLUDE_FROM_ALL
    Unified/U05/Iterate/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_IterativeRelay PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_IterativeRelay PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_IterativeRelay PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")

# Opt-in research runner, never executed by the default local build.
add_executable(Test_PulseLib_ActiveStem EXCLUDE_FROM_ALL
    Unified/U05/Stem/test.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Test_PulseLib_ActiveStem PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Test_PulseLib_ActiveStem PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Rdk/Core"
    "${CMAKE_SOURCE_DIR}/Libraries" "${CMAKE_SOURCE_DIR}/Tests/Integration/Support"
    "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Test_PulseLib_ActiveStem PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")
