cmake_minimum_required(VERSION 3.16)
project(NeuroModeler LANGUAGES CXX)


# For a Qt GUI application on Windows we need subsystem:windows
if(WIN32)
  add_executable(NeuroModeler WIN32)
else()
  add_executable(NeuroModeler)
endif()

nmsdk_add_build_version(NeuroModeler)
target_compile_definitions(NeuroModeler PRIVATE NMSDK_GUI_PRESENCE)
target_link_libraries(NeuroModeler PRIVATE NeuroModelerDesktop NeuroModelerPortalCore)

# Set DLL runtime library for compatibility with vcpkg
# Enable AUTOUIC at the target level to avoid conflicts with global settings
# This is especially important on Windows, where duplicate rule issues may appear
if(MSVC)
  # Use generator expressions for multi-config generators (Visual Studio)
  set_target_properties(NeuroModeler PROPERTIES
    MSVC_RUNTIME_LIBRARY "$<IF:$<CONFIG:Debug>,MultiThreadedDebugDLL,MultiThreadedDLL>"
    AUTOUIC ON
  )
else()
  set_target_properties(NeuroModeler PROPERTIES
    AUTOUIC ON
  )
endif()

# Configure Qt (Qt5/Qt6) via shared module
include(${CMAKE_SOURCE_DIR}/cmake/SelectQt.cmake)

# Qt WebEngine is optional: if absent, the description is shown via QTextEdit::setMarkdown()
set(RDK_USE_QT_WEBENGINE 0)
if(NMSDK_QT_WEBENGINE_AVAILABLE)
  set(RDK_USE_QT_WEBENGINE 1)
endif()

# Enable AUTOMOC for automatic handling of Q_OBJECT classes
set(CMAKE_AUTOMOC ON)

# Use a relative path to the UI file
# AUTOUIC is disabled for MarkdownMermaidTest, so there will be no duplication
set(UI_FILE_NORMALIZED "${CMAKE_CURRENT_SOURCE_DIR}/../../Rdk/GUI/Qt/UComponentsListWidgetModern.ui")
# Normalize the path for consistency
get_filename_component(UI_FILE_NORMALIZED "${UI_FILE_NORMALIZED}" ABSOLUTE)

set(_nm_resources "${CMAKE_SOURCE_DIR}")
if(NMSDK_PUBLIC_PROFILE)
  set(_nm_resources "${NMSDK_PUBLIC_ROOT}")
endif()
target_sources(NeuroModeler PRIVATE
  ${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp
  ${_nm_resources}/Rdk/GUI/Qt/static/res.qrc
  ${_nm_resources}/App/NeuroModeler/ComponentNames.qrc
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/USettingsReaderWidget.h
  ${CMAKE_SOURCE_DIR}/App/NeuroModeler/main.cpp
  ${CMAKE_SOURCE_DIR}/App/NeuroModeler/ScenarioLauncher.cpp
  ${CMAKE_SOURCE_DIR}/App/NeuroModeler/DesignerCommands.cpp
  ${CMAKE_SOURCE_DIR}/App/NeuroModeler/DesignerExperiment.cpp
  ${CMAKE_SOURCE_DIR}/App/NeuroModeler/ApplicationRunDialog.cpp
  ${CMAKE_SOURCE_DIR}/App/NeuroModeler/NativeQueueDialog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/ExperimentCatalog/ExperimentCatalog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/ExperimentCatalog/ExperimentComparison.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UAboutDialog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UHelpWindow.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentFormRegistry.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentGuiService.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentGuiDndPayload.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentGuiTabHostWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGenericComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentGuiBootstrap.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGEngineControlWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGuiShellController.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UEngineControlStripWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMatrixFormDialog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UVisualControllerMainWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UWatch.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UProjectDescriptionWindow.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UWatchChart.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UWatchChartView.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UWatchSerie.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UWatchTab.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/PlotWatchUndoCommands.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/UWatchQuickAddDialog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/WatchPropertyDndPayload.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/WatchTemplateStore.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramLinkRouter.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramExternalSourceItem.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramExternalSinkItem.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/PlotDocument.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/PlotDataAdapter.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/PlotSettingsSidePanel.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/PlotSurface.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/UWatchLayoutDialog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/UWatchMatrixSelector.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/UWatchSourcePickerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/UWatchSeriesWizard.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Plot/WatchPresetCatalog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentsListWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentsListWidgetModern.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UEngineSelectionSync.cpp
  ${UI_FILE_NORMALIZED}
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UBreadcrumbsWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UVisualControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramContainerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UDrawEngineImageWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UClassesListWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentLinksWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UImagesWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/USingleImageWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentPropertySelectionWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UPropertyXMLWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UCalculationChannelsWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UEngineControlQt.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGuiTelemetry.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGuiModelSnapshot.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/ULoggerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UCreateConfigurationWizardWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UImageLoader.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UCreateTestWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentPropertyChanger.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UStatusPanel.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/USingleImagePainter.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UTableInfo.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UTcpServerControlWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UCurlFtpClientTestWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UClassDescriptionDisplay.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UClDescEditor.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UClassFavoritesEditor.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/USingleClassListWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UQuickLinkDialog.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMarkdownViewerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMarkdownDocWindow.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramScene.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramView.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramLinkItem.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramNodeItem.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramDocumentView.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramViewportManager.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramCoordinateManager.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramCacheManager.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramPortManager.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramTooltipGenerator.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UModernDiagramContextMenu.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UiDensity.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UStyleManager.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-MotionControlLib/GUI/Qt/MotionControlComponentGuiRegistration.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-MotionControlLib/GUI/Qt/MotionControlComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-MotionControlLib/GUI/Qt/MotionControlManipulatorComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-MotionControlLib/GUI/Qt/MotionControlAstaticGyroComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-MotionControlLib/GUI/Qt/MotionControlNewPositionControlElementControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/PulseLibComponentGuiRegistration.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/NeuronLabMainWindow.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/NeuronLabWorkspace.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/NeuronMonitorWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/NeuronLabDiagram.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/Editors.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/Series.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab/Archives.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/TrainingPlot.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/TrainingCatalog.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/TrainingComparison.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/HistoricalReplay.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/PatternDatasetWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/NeuronParametersWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/TrainingMonitorWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/ExperimentArchive.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/StructuralTrainingWorkspace.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/StructuralTrainingMainWindow.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/PulseLibComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/PulseLibNeuronTrainerComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/GUI/Qt/PulseLibNeuronLearnerComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Rdk-BasicLib/GUI/Qt/BasicLibComponentGuiRegistration.cpp
  ${CMAKE_SOURCE_DIR}/Libraries/Rdk-CvBasicLib/GUI/Qt/CvBasicLibComponentGuiRegistration.cpp
)

if(RDK_USE_QT_WEBENGINE)
  # A conditional Q_OBJECT header must only enter AUTOMOC when enabled.
  # Keeping its disabled, empty moc output in the graph can leave stale output
  # when WebEngine is subsequently enabled in the same build tree.
  target_sources(NeuroModeler PRIVATE
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMarkdownWebEnginePage.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMarkdownWebEnginePage.h)
endif()

# Explicitly state that the UI file must be processed only once
# This prevents duplicate generation rules on Windows
# Important: this must come AFTER target_sources but BEFORE other commands
# Explicitly enable AUTOUIC for the UI file to guarantee its processing
set_source_files_properties(${UI_FILE_NORMALIZED} PROPERTIES
  AUTOUIC ON
)

# DEFINES from the original .pro file
target_compile_definitions(NeuroModeler
  PRIVATE
    QT_DLL
    QT_WIDGETS_LIB
    RDK_DISABLE_EXT_GUI
)

# Include header with string macros (different syntax for MSVC/GCC)
if (MSVC)
  target_compile_options(NeuroModeler PRIVATE /FI${CMAKE_SOURCE_DIR}/App/NeuroModeler/NeuroModelerAppDefs.h)
else()
  target_compile_options(NeuroModeler PRIVATE -include ${CMAKE_SOURCE_DIR}/App/NeuroModeler/NeuroModelerAppDefs.h)
endif()

if(RDK_USE_LLM)
  target_sources(NeuroModeler PRIVATE
    ${CMAKE_SOURCE_DIR}/App/NeuroModeler/NmsdkBuiltinKnowledgeCatalog.cpp
    ${CMAKE_SOURCE_DIR}/App/NeuroModeler/NmsdkLlmProjectContext.cpp
    ${CMAKE_SOURCE_DIR}/App/NeuroModeler/NmsdkRegisterLlm.cpp
    ${CMAKE_SOURCE_DIR}/App/NeuroModeler/NmsdkLlmSettings.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Rdk-HardwareLib/Llm/RegisterHardwareLibLlmTools.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Rdk-BasicLib/Llm/RegisterBasicLibLlmTools.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Rdk-BasicLib/Llm/UPackBasicDocs.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Rdk-CvBasicLib/Llm/RegisterCvBasicLibLlmTools.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Rdk-CvBasicLib/Llm/UPackCvBasicDocs.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Llm/RegisterPulseLibLlmTools.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Llm/UPackPulseDocs.cpp
    ${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-MotionControlLib/Llm/RegisterMotionControlLibLlmTools.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/LlmGuiBootstrap.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmGuiLocale.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmQtProviderSettingsSource.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmProviderSettingsWidget.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmAssistantDockWidget.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmChatInputCompleter.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmChatMarkdown.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmDetailsHtml.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmCollapsibleDetailsWidget.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmChatHistoryPanel.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmChatHistoryArchive.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmChatHistoryDialog.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmChangePreviewWidget.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmGuiContextBridge.cpp
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm/ULlmQtPresentationSink.cpp
  )
  target_compile_definitions(NeuroModeler PRIVATE RDK_USE_LLM=1)
  target_include_directories(NeuroModeler PRIVATE
    ${CMAKE_SOURCE_DIR}/Rdk/LLM/Core
    ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/Llm
  )
  target_link_libraries(NeuroModeler PRIVATE rdk.llm.core)
  if(RDK_LLM_BUILD_EMBEDDED)
    target_include_directories(NeuroModeler PRIVATE ${CMAKE_SOURCE_DIR}/Rdk/LLM/Embedded)
    target_compile_definitions(NeuroModeler PRIVATE RDK_LLM_EMBEDDED=1)
  endif()
endif()

target_link_libraries(NeuroModeler
  PRIVATE
    Nmsdk::Qt::Core
    Nmsdk::Qt::Widgets
    Nmsdk::Qt::Gui
    Nmsdk::Qt::Network
    Nmsdk::Qt::Charts
    Nmsdk::Qt::Svg
    Nmsdk::Qt::Sql
    Nmsdk::Qt::Xml
    Nmsdk::Qt::Concurrent
    Nmsdk::Qt::Test
    Nmsdk::Qt::WebEngineWidgets
    Nmsdk::Qt::CoreCompat
    Rdk-CvBasicLib.qt
    Rdk-BasicLib.qt
    Rdk-HardwareLib.qt
    Rdk-HardwareLib.gui
    Nmsdk-PulseLib.qt
    Nmsdk-MotionControlLib.qt
    rdk.static.qt
)

target_include_directories(NeuroModeler PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include
  ${CMAKE_SOURCE_DIR}/Rdk/Core/Graphics
)

# Pass version from Git into a compiler definition
# CMake automatically escapes the string when passing it to the preprocessor
# Format: RDK_APP_VERSION="1.2.1.0 (develop:b4ff447)"
target_compile_definitions(NeuroModeler PRIVATE
  RDK_DISABLE_EXT_GUI
  QT_DLL
  QT_WIDGETS_LIB

  $<$<BOOL:${RDK_USE_QT_WEBENGINE}>:RDK_USE_QT_WEBENGINE>
)

# Optional dependencies
if (RDK_USE_OPENCV AND OpenCV_FOUND)
  target_link_libraries(NeuroModeler PRIVATE ${OpenCV_LIBS})
endif()

# App-local GUI assets and shared help preserve the lookup rules
# with isolated runtime/<configuration> output directories.
add_custom_command(TARGET NeuroModeler POST_BUILD
  COMMAND "${CMAKE_COMMAND}" -E copy_directory
    "${_nm_resources}/Rdk/GUI/Qt/Styles" "$<TARGET_FILE_DIR:NeuroModeler>/Styles"
  COMMAND "${CMAKE_COMMAND}" -E copy_directory
    "${_nm_resources}/Bin/WatchPresets" "$<TARGET_FILE_DIR:NeuroModeler>/WatchPresets"
  COMMAND "${CMAKE_COMMAND}" -E copy_directory
    "${_nm_resources}/Bin/WatchTemplates" "$<TARGET_FILE_DIR:NeuroModeler>/WatchTemplates"
  COMMAND "${CMAKE_COMMAND}" -E copy_directory
    "${_nm_resources}/Bin/Help" "$<TARGET_FILE_DIR:NeuroModeler>/../Help"
  VERBATIM COMMENT "Deploy application styles and help")

# Include function for deploying DLLs from vcpkg
include(${CMAKE_SOURCE_DIR}/cmake/DeployVcpkgDlls.cmake)

# Deploy all required DLLs from vcpkg
deploy_vcpkg_dlls(NeuroModeler)

# rdk.llm.embedded after other libs so EnsureEmbeddedLlamaProviderRegistered resolves.
if(RDK_USE_LLM AND RDK_LLM_BUILD_EMBEDDED)
  target_link_libraries(NeuroModeler PRIVATE rdk.llm.embedded)
endif()

option(NMSDK_EDUCATION_TEST "Enable isolated GUI capture and save-cycle tests" OFF)
if(NMSDK_EDUCATION_TEST)
  set_property(SOURCE main.cpp APPEND PROPERTY COMPILE_DEFINITIONS NMSDK_EDUCATION_TEST)
endif()

# Preserve the isolated runtime used by probes and packaging.
if(WIN32 AND NMSDK_QT_PROVIDER STREQUAL "local" AND CMAKE_BUILD_TYPE STREQUAL "Release"
   AND NOT CMAKE_CONFIGURATION_TYPES AND NOT NMSDK_EDUCATION_TEST)
  option(NMSDK_DEPLOY_GUI_TO_BIN "Deploy the Release GUI to Bin/Platform/Win" ON)
  if(NMSDK_DEPLOY_GUI_TO_BIN AND NOT NMSDK_PUBLIC_PROFILE)
    set(_desktop "${CMAKE_SOURCE_DIR}/Bin/Platform/Win")
    deploy_vcpkg_dlls(NeuroModeler "${_desktop}")
    add_custom_command(TARGET NeuroModeler POST_BUILD
      COMMAND "${CMAKE_COMMAND}" -E copy_if_different "$<TARGET_FILE:NeuroModeler>" "${_desktop}/NeuroModeler.exe"
      VERBATIM COMMENT "Publish NeuroModeler to Bin/Platform/Win")
  endif()
endif()
