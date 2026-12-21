#include <QCoreApplication>
#include <QCommandLineParser>
#include <QTimer>
#include <QDir>
#include <QFileInfo>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QString>
#include <QDebug>
#if defined(NMSDK_GENERATED_BUILD_VERSION)
#include "NmsdkBuildVersion.h"
#endif
#include <iostream>
#include <algorithm>
#include <cmath>
#include <utility>
#include <vector>
#include <stdexcept>
#include <boost/program_options/cmdline.hpp>
#include <boost/program_options/variables_map.hpp>
#include <boost/program_options/options_description.hpp>
#include <boost/program_options/parsers.hpp>
#include "ClDescGenerator.h"
#include "TimeLearnerCalibrationJob.h"
#include "ShortPacketCommand.h"
#include "ShortPacketJob.h"
#include "TimeLearnerTrainingJob.h"
#include "TimeLearnerProbeJob.h"
#include "RuntimeCapture.h"
#include "TimeLearnerTransportJob.h"
#include "TimeLearner/ModelInspection.h"
#include "TimeLearner/ModelIdentity.h"
#include "ModelTimeSaveSchedule.h"
#include "../../Rdk/Deploy/Include/rdk_cpp_initdll.h"
#include "../../Rdk/Core/Application/UAppCore.h"
#include "../../Rdk/Core/Utilities/USupport.h"
// Use base RDK classes without Qt dependencies for console build
#include "../../Rdk/Core/Application/UEngineControl.h"
#include "../../Rdk/Core/Application/UServerTransportTcp.h"
#include "../../Rdk/Core/Application/UProjectDeployer.h"
#if defined(NMSDK_EDUCATION_TEST)
#include "../../Scripts/Education/Comparison/probe.h"
#endif
#ifdef NMSDK_CONTROL_TEST
#include "../../Scripts/Develop2/live_steps.h"
using ConsoleControl = live::Control;
#else
using ConsoleControl = RDK::UEngineControl;
#endif
#include "NeuronLabWorker.h"
#include "../../Libraries/Nmsdk-PulseLib/Core/ConstantSourceReset.h"
#include <optional>
using namespace std;

//namespace po = boost::program_options;
//namespace RDK {

//extern po::options_description CmdLineDescription;
//extern po::variables_map CmdVariablesMap;

//}

//std::string Version("0.7.0");

int main(int argc, char* argv[])
{
 using namespace RDK;
 QCoreApplication a(argc, argv);
#if defined(NMSDK_GENERATED_BUILD_VERSION)
 QCoreApplication::setApplicationVersion(QString::fromUtf8(nmsdk::build_version()));
#endif

 QCommandLineParser parser;
 parser.setApplicationDescription("NeuroModelerConsole automation arguments. Native recording: recording-envelope-v1 nmrec-v1 legacy-recording-v1 addressed-component-numeric-v1 recording-proof-sources-v1 (explicit opt-in).");
 parser.addHelpOption();
#if defined(NMSDK_GENERATED_BUILD_VERSION)
 parser.addVersionOption();
#endif
 const QCommandLineOption configOption(QStringList() << "c" << "config",
                                       "Path to project ini to open.",
                                       "path");
 const QCommandLineOption startCalcOption(QStringList() << "s" << "start-calc",
                                          "Start calculations immediately after launch.");
 const QCommandLineOption calcTimeOption(QStringList() << "t" << "calc-time",
                                         "Positive calculation time in seconds (decimal point or comma).",
                                         "seconds");
const QCommandLineOption exitAfterOption(QStringList() << "x" << "exit-after-calc",
                                         "Exit application after calculations finish.");
const QCommandLineOption saveProjectOption(QStringList() << "S" << "save-project",
                                           "Save project (Model + Parameters + Interface) before exit.");
const QCommandLineOption generateClDescOption(QStringList() << "g" << "generate-cldesc",
                                              "Generate XML descriptions for loaded component classes and exit.");
const QCommandLineOption lexiconOption(QStringList() << "l" << "cldesc-lexicon",
                                       "Optional path to custom lexicon JSON used during description generation.",
                                       "path");
const QCommandLineOption clDescLibraryOption(QStringList() << "C" << "cldesc-library",
                                             "Limit generation to the specified library name (can be repeated).",
                                             "name");
const QCommandLineOption clDescClassOption(QStringList() << "K" << "cldesc-class",
                                           "Limit generation to the specified component class name (can be repeated).",
                                           "class");
const QCommandLineOption clDescForceOption(QStringList() << "F" << "cldesc-force",
                                           "Force overwrite of existing headers/descriptions when generating ClDesc.");
const QCommandLineOption checkConfigOption(QStringList() << "check-config" << "validate-config",
                                          "Validate configuration file and exit with error code.",
                                          "path");
const QCommandLineOption appIniOption(QStringList() << "app-ini",
                                     "Application ini containing explicit resource paths.", "path");
const QCommandLineOption inspectModelOption(QStringList() << "inspect-model",
                                           "Write effective loaded model readback and exit without calculation.", "json-path");
const QCommandLineOption identityModelOption(QStringList() << "model-identity",
                                            "Write semantic model identity and exit without calculation.", "json-path");
const QCommandLineOption timeLearnerJobOption(QStringList() << "timelearner-calibrate",
                                            "Execute a declared native threshold calibration job.", "json-path");
const QCommandLineOption timeLearnerPostTuneOption(QStringList() << "timelearner-posttune",
                                                "Execute declared measured PostTune and real threshold confirmation.", "json-path");
const QCommandLineOption timeLearnerOutputOption(QStringList() << "timelearner-output",
                                               "New native TimeLearner artifact directory.", "directory");
const QCommandLineOption runtimeCaptureOption(QStringList() << "timelearner-capture-directory", "Owned supervisor capture directory; native jobs only.", "directory");
const QCommandLineOption timeLearnerPreflightOption(QStringList() << "timelearner-preflight", "Build and validate a cold native training job without calculating or starting Train.", "json-path");
const QCommandLineOption timeLearnerNumericalAdmissionOption(QStringList() << "timelearner-numerical-admission", "Read actual cold model integration bounds, preserving numerical rejection; no model ticks or Train.", "json-path");
const QCommandLineOption timeLearnerProbeOption(QStringList() << "timelearner-probe", "Measure one native input on an explicit cold model without training or certification.", "json-path");
const QCommandLineOption timeLearnerTrainOption(QStringList() << "timelearner-train", "Execute a declared cold native training job.", "json-path");
const QCommandLineOption timeLearnerExportOption(QStringList() << "timelearner-export", "Export a completed solo model to recognition state. Accepts checked-file-source-v1 envelopes.", "json-path");
const QCommandLineOption timeLearnerPhysicalModelExportOption(QStringList() << "timelearner-physical-model-export", "Export complete physical DATA, explicitly convert solo DATA or create a physical-data-threshold-v1 candidate; no training/calibration proof or checkpoint authority. Accepts checked-file-source-v1 envelopes.", "json-path");
const QCommandLineOption timeLearnerPhysicalModelEvaluateOption(QStringList() << "timelearner-physical-model-evaluate", "Evaluate complete frozen physical recognition DATA; no training/calibration proof. Accepts checked-file-source-v1 envelopes.", "json-path");
const QCommandLineOption timeLearnerEvaluateOption(QStringList() << "timelearner-evaluate", "Execute a declared frozen evaluation job. Accepts checked-file-source-v1 envelopes.", "json-path");
const QCommandLineOption timeLearnerDiagnosticEvaluateOption(QStringList() << "timelearner-diagnostic-evaluate", "Measure an explicitly diagnostic frozen model from stopped Train; never a completed-training result. Accepts checked-file-source-v1 envelopes.", "json-path");
parser.addOption(configOption);
parser.addOption(startCalcOption);
parser.addOption(calcTimeOption);
parser.addOption(exitAfterOption);
parser.addOption(saveProjectOption);
parser.addOption(generateClDescOption);
parser.addOption(lexiconOption);
parser.addOption(clDescLibraryOption);
parser.addOption(clDescClassOption);
parser.addOption(clDescForceOption);
parser.addOption(checkConfigOption);
parser.addOption(appIniOption);
parser.addOption(inspectModelOption);
parser.addOption(identityModelOption);
parser.addOption(timeLearnerJobOption);
parser.addOption(timeLearnerPostTuneOption);
parser.addOption(timeLearnerOutputOption);
parser.addOption(timeLearnerTrainOption);
parser.addOption(timeLearnerProbeOption);
parser.addOption(timeLearnerPreflightOption);
parser.addOption(timeLearnerNumericalAdmissionOption);
parser.addOption(runtimeCaptureOption);
parser.addOption(timeLearnerExportOption);
parser.addOption(timeLearnerPhysicalModelExportOption);
parser.addOption(timeLearnerPhysicalModelEvaluateOption);
parser.addOption(timeLearnerEvaluateOption);
parser.addOption(timeLearnerDiagnosticEvaluateOption);
 const QCommandLineOption shortPacketOption(QStringList() << "timelearner-short",
     "Autonomous 20 kHz fit (branch or stem and four ticks), or calibration from silent peaks.",
     "method,values");
 parser.addOption(shortPacketOption);
 const QCommandLineOption packetJob("timelearner-packet-job","Build or evaluate a short-packet model.","json-path");
 parser.addOption(packetJob);
 parser.addOption(QCommandLineOption("neuron-lab","Read isolated lab commands from stdin."));
 parser.process(a);
 // NeuronLab is an isolated worker. Scope its historical initial conditions
 // across loading, native reset and calculation (which can also rebuild).
 std::optional<NMSDK::ConstantSourceResetScope> labReset;
 if(parser.isSet("neuron-lab"))
 {
  // Lab commands use stdin and stdout exclusively. Only the project and
  // application settings may be shared with the ordinary launch mode.
  for(const QString& name : parser.optionNames())
   if(name != "neuron-lab" && name != "config" && name != "c" && name != "app-ini")
    return 2;
  if(!parser.positionalArguments().isEmpty()) return 2;
  labReset.emplace(NMSDK::ConstantSourceStart::ZeroUntilCalculation);
 }
 if(parser.isSet(shortPacketOption)) {
     if(parser.optionNames().size()!=1 || !parser.positionalArguments().isEmpty()) return 2;
     return ShortPacketCommand::execute(parser.value(shortPacketOption));
 }

 auto buildForwardArgs = [&parser]() {
  QStringList original = QCoreApplication::arguments();
  std::vector<std::string> storage;
  storage.reserve(original.size());
  std::vector<char*> pointers;

  auto push_arg = [&](const QString& value) {
   storage.emplace_back(value.toLocal8Bit().constData());
   pointers.push_back(storage.back().data());
  };

  if(!original.isEmpty())
   push_arg(original.front());

 auto shouldSkipValue = [](const QString& option) {
  return option == "--config" || option == "-c" ||
         option == "--calc-time" || option == "-t" ||
         option == "--cldesc-lexicon" || option == "-l" ||
         option == "--cldesc-library" || option == "-C" ||
         option == "--cldesc-class" || option == "-K" ||
         option == "--check-config" || option == "--validate-config" || option == "--app-ini" || option == "--inspect-model" || option == "--model-identity" || option == "--timelearner-calibrate" || option == "--timelearner-posttune" || option == "--timelearner-output" || option == "--timelearner-capture-directory" || option == "--timelearner-packet-job" || option == "--timelearner-preflight" || option == "--timelearner-numerical-admission" || option == "--timelearner-train" || option == "--timelearner-export" || option == "--timelearner-physical-model-export" || option == "--timelearner-physical-model-evaluate" || option == "--timelearner-evaluate" || option == "--timelearner-probe" || option == "--timelearner-diagnostic-evaluate";
  };

  for(int i=1; i<original.size(); ++i)
  {
   const QString token = original[i];
   if(token == "--neuron-lab" || (token.startsWith("-t") && token.size() > 2))
    continue;
   const QString option = token.section('=', 0, 0);
   if(option == "--config" || option == "-c" ||
      option == "--start-calc" || option == "-s" ||
      option == "--calc-time" || option == "-t" ||
      option == "--exit-after-calc" || option == "-x" ||
      option == "--save-project" || option == "-S" ||
      option == "--generate-cldesc" || option == "-g" ||
      option == "--cldesc-lexicon" || option == "-l" ||
      option == "--cldesc-library" || option == "-C" ||
      option == "--cldesc-class" || option == "-K" ||
      option == "--check-config" || option == "--validate-config" || option == "--app-ini" || option == "--inspect-model" || option == "--model-identity" || option == "--timelearner-calibrate" || option == "--timelearner-posttune" || option == "--timelearner-output" || option == "--timelearner-capture-directory" || option == "--timelearner-packet-job" || option == "--timelearner-preflight" || option == "--timelearner-numerical-admission" || option == "--timelearner-train" || option == "--timelearner-export" || option == "--timelearner-physical-model-export" || option == "--timelearner-physical-model-evaluate" || option == "--timelearner-evaluate" || option == "--timelearner-probe" || option == "--timelearner-diagnostic-evaluate")
   {
    if(shouldSkipValue(option) && !token.contains('=') && i + 1 < original.size())
     ++i;
    continue;
   }
   push_arg(token);
  }

  return std::pair<std::vector<std::string>, std::vector<char*>>{std::move(storage), std::move(pointers)};
 };

 auto [forwardStorage, forwardPointers] = buildForwardArgs();
 int forwardedArgc = static_cast<int>(forwardPointers.size());
 char** forwardedArgv = forwardPointers.data();

 const QString cliConfigPath = parser.value(configOption).trimmed();
 const bool cliStartCalc = parser.isSet(startCalcOption);
 const bool cliExitAfterCalc = parser.isSet(exitAfterOption);
 const bool cliSaveProject = parser.isSet(saveProjectOption);
const bool cliGenerateClDesc = parser.isSet(generateClDescOption);
const QString cliCheckConfig = parser.value(checkConfigOption).trimmed();
const QString cliLexiconPath = parser.value(lexiconOption).trimmed();
const bool wantIdentity = parser.isSet(identityModelOption);
const QString inspectionPath = parser.value(wantIdentity ? identityModelOption : inspectModelOption).trimmed();
const int nativeOperations = int(parser.isSet(packetJob))+int(parser.isSet(timeLearnerProbeOption))+int(parser.isSet(timeLearnerPreflightOption))+int(parser.isSet(timeLearnerNumericalAdmissionOption))+int(parser.isSet(timeLearnerJobOption))+int(parser.isSet(timeLearnerTrainOption))+
    int(parser.isSet(timeLearnerExportOption))+int(parser.isSet(timeLearnerPhysicalModelExportOption))+int(parser.isSet(timeLearnerPhysicalModelEvaluateOption))+int(parser.isSet(timeLearnerDiagnosticEvaluateOption))+int(parser.isSet(timeLearnerEvaluateOption))+int(parser.isSet(timeLearnerPostTuneOption));
const bool nativeJob = nativeOperations>0 || parser.isSet(timeLearnerOutputOption) || parser.isSet(runtimeCaptureOption);
const auto& nativeOption = parser.isSet(packetJob)?packetJob:parser.isSet(timeLearnerProbeOption)?timeLearnerProbeOption:parser.isSet(timeLearnerPreflightOption)?timeLearnerPreflightOption:parser.isSet(timeLearnerNumericalAdmissionOption)?timeLearnerNumericalAdmissionOption:parser.isSet(timeLearnerTrainOption)?timeLearnerTrainOption:parser.isSet(timeLearnerPhysicalModelEvaluateOption)?timeLearnerPhysicalModelEvaluateOption:parser.isSet(timeLearnerPhysicalModelExportOption)?timeLearnerPhysicalModelExportOption:parser.isSet(timeLearnerExportOption)?
    timeLearnerExportOption:parser.isSet(timeLearnerEvaluateOption)?timeLearnerEvaluateOption:parser.isSet(timeLearnerDiagnosticEvaluateOption)?timeLearnerDiagnosticEvaluateOption:
    parser.isSet(timeLearnerPostTuneOption)?timeLearnerPostTuneOption:timeLearnerJobOption;
if(nativeJob && (nativeOperations!=1 || !parser.isSet(timeLearnerOutputOption) ||
   parser.value(nativeOption).trimmed().isEmpty() || parser.value(timeLearnerOutputOption).trimmed().isEmpty() ||
   (parser.isSet(runtimeCaptureOption) && parser.value(runtimeCaptureOption).trimmed().isEmpty()) ||
   parser.isSet(configOption) || cliStartCalc || cliSaveProject || cliExitAfterCalc || parser.isSet(calcTimeOption) ||
   cliGenerateClDesc || parser.isSet(checkConfigOption) || parser.isSet(inspectModelOption) || wantIdentity ||
   parser.isSet(lexiconOption) || parser.isSet(clDescLibraryOption) || parser.isSet(clDescClassOption) || parser.isSet(clDescForceOption)))
{
 qCritical() << "Native TimeLearner job requires one operation and --timelearner-output and excludes project execution/inspection modes";
 return 2;
}
if((parser.isSet(inspectModelOption) || wantIdentity) &&
   (inspectionPath.isEmpty() || cliConfigPath.isEmpty() || cliStartCalc || cliSaveProject || cliExitAfterCalc ||
    parser.isSet(calcTimeOption) || cliGenerateClDesc || !cliCheckConfig.isEmpty() ||
    (parser.isSet(inspectModelOption) && wantIdentity)))
{
 qCritical() << "Model inspection requires --config and cannot be combined with calculation or another inspection mode";
 return 2;
}
const QStringList cliLibraryFilters = parser.values(clDescLibraryOption);
const QStringList cliClassFilters = parser.values(clDescClassOption);
 double cliCalcTimeSec = 0.0;
 if(parser.isSet(calcTimeOption))
 {
  if(!RDK::ParseXmlNumber(parser.value(calcTimeOption).toStdString(), cliCalcTimeSec) ||
     cliCalcTimeSec <= 0.0)
  {
   std::cerr << "Invalid --calc-time: expected a finite positive interval in seconds." << std::endl;
   return 2;
  }
 }

 RDK::UAppCore<RDK::UApplication, ConsoleControl, RDK::UProject, RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal, RDK::URpcDecoderCommon, RDK::UServerTransportTcp, RDK::UProjectDeployer> AppCore;

 std::string default_user_name;
 QString applicationIni = parser.value(appIniOption).trimmed();
 if(applicationIni.isEmpty() && !parser.isSet(appIniOption))
  applicationIni = qEnvironmentVariable("NMSDK_APP_INI").trimmed();
 const bool explicitApplicationIni = parser.isSet(appIniOption) || !applicationIni.isEmpty();
 if(explicitApplicationIni && (applicationIni.isEmpty() || !QFileInfo(applicationIni).isFile()))
 {
  qCritical() << "Error: application ini does not exist:" << applicationIni;
  return 2;
 }
 if(applicationIni.isEmpty())
 {
  const QString adjacentIni = QCoreApplication::applicationDirPath() + "/NeuroModelerConsole.ini";
  applicationIni = QFileInfo(adjacentIni).isFile() ? adjacentIni : "NeuroModelerConsole.ini";
 }
 QString name = qgetenv("USER");
 if (name.isEmpty())
     name = qgetenv("USERNAME");
 default_user_name = name.toLocal8Bit().constData();

 QString eventLogDirectory=QCoreApplication::applicationDirPath()+"/EventsLog/";
 if(nativeJob)
 {
  const auto logConfigurationError=[](const char* reason) {
   std::cerr<<QJsonDocument(QJsonObject{{"kind","timelearner_native_configuration_error"},{"schema_version",1},
       {"execution","not_started"},{"validity","invalid_config"},{"reason",reason},
       {"scientific_verdict",QJsonValue(QJsonValue::Null)}}).toJson(QJsonDocument::Compact).constData()<<std::endl;
   return 2;
  };
  const QFileInfo outputInfo(QDir::cleanPath(QFileInfo(parser.value(timeLearnerOutputOption).trimmed()).absoluteFilePath()));
  const QString parent=outputInfo.absoluteDir().canonicalPath();
  const QString runtime=QFileInfo(QCoreApplication::applicationDirPath()).canonicalFilePath();
  const QString relative=QDir(runtime).relativeFilePath(parent);
  const bool insideRuntime=relative=="." || (!QDir::isAbsolutePath(relative) && relative!=".." && !relative.startsWith("../"));
  eventLogDirectory=outputInfo.absoluteFilePath()+".events-log";
  const QFileInfo logInfo(eventLogDirectory);
  // Native output is new and immutable. Keep startup logs alongside that
  // operation, without pre-creating its native result directory or touching
  // the executable/resources. Refuse reuse before logger initialization.
  if(parent.isEmpty() || runtime.isEmpty() || insideRuntime || outputInfo.fileName().isEmpty() ||
     outputInfo.exists() || outputInfo.isSymLink() || logInfo.exists() || logInfo.isSymLink())
  {
   return logConfigurationError("invalid_native_output_or_event_log_path");
  }
  UIniFile<char> settings;
  if(!settings.LoadFromFile(applicationIni.toLocal8Bit().constData()) ||
     !settings("Log","Dir","").empty() || !settings("Log","FixedLogPath","").empty())
  {
   return logConfigurationError("native_event_log_ini_override_not_allowed");
  }
  // mkdir is the per-output reservation: concurrent launches may not share
  // a logger before the native job itself claims its result directory.
  if(!QDir(parent).mkdir(outputInfo.fileName()+".events-log"))
   return logConfigurationError("native_event_log_path_reservation_failed");
  // Rdk's file logger follows WorkDirectory/EventsLog, not FixedLogPath.
  // Select its standard working directory before AppCore initializes it.
  AppCore.application.SetWorkDirectory(eventLogDirectory.toLocal8Bit().constData());
  eventLogDirectory=QDir(eventLogDirectory).filePath("EventsLog/");
 }

 int init_res=AppCore.Init(QCoreApplication::applicationFilePath().toLocal8Bit().constData(), applicationIni.toLocal8Bit().constData(),
               eventLogDirectory.toLocal8Bit().constData(), default_user_name,
               forwardedArgc, forwardedArgv);

 if(init_res != 0)
  return init_res;

 if(nativeJob)
 {
  const auto input=parser.value(nativeOption).trimmed(),output=parser.value(timeLearnerOutputOption).trimmed();
  int result=2;
  if(parser.isSet(packetJob))result=RunShortPacketJob(input,output);
  else if(parser.isSet(timeLearnerProbeOption))result=RunTimeLearnerProbeJob(input,output);
  else if(parser.isSet(timeLearnerPreflightOption))result=RunTimeLearnerPreflightJob(input,output);
  else if(parser.isSet(timeLearnerNumericalAdmissionOption))result=RunTimeLearnerNumericalAdmissionJob(input,output);
  else if(parser.isSet(timeLearnerTrainOption))result=RunTimeLearnerTrainingJob(input,output);
  else if(parser.isSet(timeLearnerExportOption))result=RunTimeLearnerExportJob(input,output);
  else if(parser.isSet(timeLearnerPhysicalModelExportOption))result=RunTimeLearnerPhysicalModelExportJob(input,output);
  else if(parser.isSet(timeLearnerPhysicalModelEvaluateOption))result=RunTimeLearnerPhysicalModelEvaluationJob(input,output);
  else if(parser.isSet(timeLearnerDiagnosticEvaluateOption))result=RunTimeLearnerDiagnosticEvaluationJob(input,output);
  else if(parser.isSet(timeLearnerEvaluateOption))result=RunTimeLearnerEvaluationJob(input,output);
  else if(parser.isSet(timeLearnerPostTuneOption))result=RunTimeLearnerPostTuneJob(input,output);
  else result=RunTimeLearnerCalibrationJob(input,output);
  if(parser.isSet(runtimeCaptureOption) && !AwaitNativeRuntimeCapture(parser.value(runtimeCaptureOption).trimmed()))
  { qCritical()<<"native_runtime_capture_not_acknowledged";return 2; }
  return result;
 }

 // Обработка проверки конфигурации
 if(!cliCheckConfig.isEmpty())
 {
  QString configPath = cliCheckConfig;
  if(configPath.isEmpty() && !cliConfigPath.isEmpty())
  {
   configPath = cliConfigPath;
  }
  
  if(configPath.isEmpty())
  {
   qCritical() << "Error: Configuration file path is required for --check-config";
   return 1;
  }

  RDK::TProjectLoadDiagnostics diagnostics = AppCore.application.ValidateProject(configPath.toLocal8Bit().constData());
  
  // Выводим результаты
  std::cout << "Configuration validation results:" << std::endl;
  std::cout << "  Model exists: " << (diagnostics.modelExists ? "Yes" : "No") << std::endl;
  std::cout << "  Model empty: " << (diagnostics.modelEmpty ? "Yes" : "No") << std::endl;
  
  if(!diagnostics.componentsCount.empty())
  {
   std::cout << "  Components count per channel:";
   for(size_t i = 0; i < diagnostics.componentsCount.size(); ++i)
   {
	std::cout << " [" << i << "]=" << diagnostics.componentsCount[i];
   }
   std::cout << std::endl;
  }
  
  std::cout << "  Channels loaded: " << diagnostics.channelsLoaded << "/" << diagnostics.channelsTotal << std::endl;
  std::cout << "  Errors: " << diagnostics.errors.size() << std::endl;
  std::cout << "  Warnings: " << diagnostics.warnings.size() << std::endl;
  
  if(!diagnostics.errors.empty())
  {
   std::cerr << std::endl << "Errors:" << std::endl;
   for(const std::string& error : diagnostics.errors)
   {
	std::cerr << "  - " << error << std::endl;
   }
  }
  
  if(!diagnostics.warnings.empty())
  {
   std::cout << std::endl << "Warnings:" << std::endl;
   for(const std::string& warning : diagnostics.warnings)
   {
	std::cout << "  - " << warning << std::endl;
   }
  }
  
  if(!diagnostics.missingFiles.empty())
  {
   std::cerr << std::endl << "Missing files:" << std::endl;
   for(const std::string& file : diagnostics.missingFiles)
   {
	std::cerr << "  - " << file << std::endl;
   }
  }
  
  if(!diagnostics.failedChannels.empty())
  {
   std::cerr << std::endl << "Failed channels:";
   for(int channel : diagnostics.failedChannels)
   {
	std::cerr << " " << channel;
   }
   std::cerr << std::endl;
  }
  
  std::cout << std::endl << "Configuration is " << (diagnostics.isValid ? "VALID" : "INVALID") << std::endl;
  
  // Возвращаем код ошибки
  if(!diagnostics.isValid || !diagnostics.errors.empty())
  {
   return 1; // Есть ошибки
  }
  else if(!diagnostics.warnings.empty())
  {
   return 2; // Есть только предупреждения
  }
  else
  {
   return 0; // Всё в порядке
  }
 }

 if(!cliConfigPath.isEmpty())
 {
  AppCore.startProjectName = cliConfigPath.toLocal8Bit().constData();
  AppCore.autoexecLastProjectFlag = 0;
 }
 // Defer StartChannel until after MaxCalcTime is applied (see below).
 if(!inspectionPath.isEmpty())
  AppCore.autoStartProjectFlag = 0;
 const bool wantStartCalc = cliStartCalc || AppCore.autoStartProjectFlag;
 AppCore.autoStartProjectFlag = 0;
 if(cliCalcTimeSec > 0.0)
  AppCore.calcTimeIntervalSec = cliCalcTimeSec;
 if(cliExitAfterCalc)
  AppCore.exitAfterCalcFlag = 1;

 if(parser.isSet("neuron-lab") && cliConfigPath.isEmpty())return 62;
 AppCore.PostInit();

 if(!cliConfigPath.isEmpty() && !AppCore.application.GetProjectOpenFlag())
 {
  qCritical() << "Error: failed to open project:" << cliConfigPath;
  return 1;
 }

 if(!inspectionPath.isEmpty())
 {
  try
  {
   QJsonArray channels;
   bool valid = true;
   const int count = std::max(1, AppCore.application.GetProjectConfig().NumChannels);
   for(int channel = 0; channel < count; ++channel)
   {
    auto environment = RDK::GetEnvironmentLock(channel);
    if(!environment || !environment->GetModel())
     throw std::runtime_error("project channel has no loaded model");
    // Use the same native initialization boundary as execution. The readback
    // routine itself never rebuilds or resets a model and never calculates.
    environment->ModelInit();
    auto snapshot = wantIdentity ? NmsdkTools::IdentifyModel(environment->GetModel())
                                 : NmsdkTools::InspectModel(environment->GetModel());
    snapshot["channel"] = channel;
    snapshot["inspection_phase"] = "post_native_init_without_calculation";
    valid = valid && snapshot["valid"].toBool() && environment->GetModel()->IsInit();
    channels.append(snapshot);
   }
   QJsonObject document;
   document["schema_version"] = 1;
   document["kind"] = wantIdentity ? "project_semantic_model_identity" : "project_effective_model_readback";
   document["valid"] = valid;
   document["channels"] = channels;
   if(!QDir().mkpath(QFileInfo(inspectionPath).absolutePath()))
    throw std::runtime_error("cannot create inspection directory");
   QFile output(inspectionPath);
   if(!output.open(QIODevice::WriteOnly | QIODevice::NewOnly))
    throw std::runtime_error("inspection output exists or cannot be created");
   const QByteArray bytes = QJsonDocument(document).toJson(QJsonDocument::Indented);
   if(output.write(bytes) != bytes.size() || !output.flush())
    throw std::runtime_error("cannot write complete inspection output");
   return valid ? 0 : 3;
  }
  catch(const std::exception& exception)
  {
   qCritical() << "Model inspection failed:" << exception.what();
   return 3;
  }
 }

 if(parser.isSet("neuron-lab"))return labworker::run(AppCore.application);
#ifdef NMSDK_CONTROL_TEST
 if(!AppCore.application.GetProjectOpenFlag() || AppCore.application.GetProjectConfig().NumChannels != 2) return 30;
 return live::verifySteps(AppCore.engineControl);
#endif
#if defined(NMSDK_EDUCATION_TEST)
 if(qEnvironmentVariableIsSet("NMSDK_EDUCATION_STEPS"))
 {
  const int count=qEnvironmentVariableIntValue("NMSDK_EDUCATION_STEPS");
  if(cliConfigPath.isEmpty() || count<1 || count>10000000) return 14;
  MEnv_Reset(0,0);
  if(const char *file=std::getenv("NMSDK_EDUCATION_TRACE"))
   return education::trace(file,count);
  for(int i=0;i<count;++i) MEnv_Calculate(0,0);
  return 0;
 }
 if(const char *output=std::getenv("NMSDK_EDUCATION_PROBE"))
 {
  if(cliConfigPath.isEmpty()) return 10;
  return education::probe(output,qEnvironmentVariableIntValue("NMSDK_EDUCATION_HZ"));
 }
#endif
 // Apply calc-time before starting channels so --calc-time / --exit-after-calc work.
 const int saveInterval = AppCore.application.GetProjectOpenFlag()
     ? AppCore.application.GetProjectConfig().ProjectAutoSaveModelTimeInterval : 0;
 auto configureAutomation = [&AppCore, cliSaveProject, saveInterval]()
 {
  if(AppCore.calcTimeIntervalSec > 0.0 && AppCore.application.GetProjectOpenFlag())
  {
   const auto& config = AppCore.application.GetProjectConfig();
   const int channel_count = std::max(1, config.NumChannels);
   for(int channel = 0; channel < channel_count; ++channel)
   {
    auto env = RDK::GetEnvironmentLock(channel);
    if(env)
     env->SetMaxCalcTime(AppCore.calcTimeIntervalSec);
   }
  }
  if(AppCore.exitAfterCalcFlag || cliSaveProject || saveInterval > 0)
  {
   if(AppCore.exitAfterCalcFlag && AppCore.calcTimeIntervalSec <= 0.0)
   {
    qWarning() << "--exit-after-calc without --calc-time may never quit"
               << "(MaxCalcTime stays 0 / IsCalcFinished never becomes true).";
   }
   QTimer* monitor = new QTimer(QCoreApplication::instance());
   ModelTimeSaveSchedule schedule(saveInterval);
   if(saveInterval > 0)
    for(int channel = 0; channel < std::max(1, AppCore.application.GetProjectConfig().NumChannels); ++channel)
     schedule.observe(channel, MModel_GetDoubleTime(channel));
   QObject::connect(monitor, &QTimer::timeout, monitor,
       [&AppCore, cliSaveProject, monitor, saveInterval, schedule]() mutable
   {
    if(!monitor->isActive() || !AppCore.application.GetProjectOpenFlag())
     return;
    const auto& cfg = AppCore.application.GetProjectConfig();
    const int channel_count = std::max(1, cfg.NumChannels);
    bool finished = true;
    bool due = false;
    for(int channel = 0; channel < channel_count; ++channel)
    {
     {
      auto env = RDK::GetEnvironmentLock(channel);
      if(!env)
       continue;
      if(!env->IsCalcFinished())
       finished = false;
     }
     if(saveInterval > 0 && schedule.observe(channel, MModel_GetDoubleTime(channel)))
      due = true;
    }
    if(!finished && !due)
     return;
    // Stop first so nested events cannot re-enter SaveProject. A final save
    // requested by the user also covers any coincident periodic deadline.
    monitor->stop();
    if(finished && cliSaveProject)
    {
     if(!AppCore.application.SaveProject())
     {
      qCritical() << "Error: --save-project failed.";
      QCoreApplication::exit(1);
      return;
     }
     qInfo() << "Project saved.";
    }
    else if(due)
    {
     if(!AppCore.application.SaveProject())
      qCritical() << "Error: model-time auto-save failed.";
     else
      qInfo() << "Project saved at model-time interval.";
    }
    if(!finished)
     monitor->start();
    else if(AppCore.exitAfterCalcFlag)
     QCoreApplication::quit();
   });
   monitor->start(500);
  }
 };

 configureAutomation();

 // The console uses the base controller, without the GUI's calculation timer.
 // Schedule one pass at a time so nested Qt events cannot re-enter a step.
 QTimer singleThreadStep;
 singleThreadStep.setSingleShot(true);
 if(wantStartCalc)
 {
  if(!AppCore.application.GetProjectOpenFlag())
  {
   qCritical() << "Error: --start-calc requested but project is not open.";
   return 1;
  }
  AppCore.application.StartChannel(-1);
  if(AppCore.engineControl.GetThreadMode()==0 && (AppCore.exitAfterCalcFlag || cliSaveProject || saveInterval > 0))
  {
   QObject::connect(&singleThreadStep, &QTimer::timeout, &a, [&AppCore, &singleThreadStep]()
   {
    if(!AppCore.application.GetProjectOpenFlag() || AppCore.engineControl.GetThreadMode()!=0)
     return;
    try
    {
     const int count=std::max(1, AppCore.application.GetProjectConfig().NumChannels);
     std::vector<int> active;
     for(int i=0;i<count;++i)
     {
      auto env=RDK::GetEnvironmentLock(i);
      if(env && !env->IsCalcFinished())
       active.push_back(i);
     }
     if(active.empty()) return;
     if(static_cast<int>(active.size())==count)
      AppCore.application.StepChannel(-1);
     else
      for(int i:active) AppCore.application.StepChannel(i);
     singleThreadStep.start(1);
    }
    catch(...)
    {
     qCritical() << "Single-thread calculation failed.";
     QCoreApplication::exit(1);
    }
   });
   singleThreadStep.start(0);
  }
 }

if(cliGenerateClDesc)
{
 auto storageLock = RDK::GetStorageLock();
 if(!storageLock)
 {
  qCritical() << "Не удалось получить доступ к UStorage для генерации описаний.";
  return 2;
 }

 const QString libsPath = QString::fromStdString(AppCore.application.GetLibrariesPath());
 const QString clDescPath = QString::fromStdString(AppCore.application.GetClDescPath());
 const QString workspaceRoot = QDir(libsPath).absoluteFilePath(QStringLiteral("../"));
 QDir().mkpath(clDescPath);

 AppCore.application.SetClDescPath(clDescPath.toStdString());
 AppCore.application.SetLibrariesPath(libsPath.toStdString());

 if(auto coreLock = RDK::GetCoreLock())
 {
  coreLock->SetClDescPath(clDescPath.toStdString());
  coreLock->SetLibrariesPath(libsPath.toStdString());
 }
 storageLock->SetClDescPath(clDescPath.toStdString());

 NeuroModeler::ClDescGenerator generator;
 NeuroModeler::ClDescGeneratorOptions options;
 if(!cliLexiconPath.isEmpty())
  options.lexiconCandidatePaths << cliLexiconPath;
 const QString defaultLexiconPath = QDir(workspaceRoot).absoluteFilePath(QStringLiteral("Docs/ClDescLexicon.json"));
 options.lexiconCandidatePaths << defaultLexiconPath
                               << QStringLiteral("Docs/ClDescLexicon.json");
 if(!cliLibraryFilters.isEmpty())
  options.libraryFilters = cliLibraryFilters;
if(!cliClassFilters.isEmpty())
 options.classFilters = cliClassFilters;
 options.verbose = true;
// В этом режиме всегда принудительно обновляем заголовки и описания,
// опираясь на словарь и автогенерацию.
options.forceOverride = true;

 QString errorMessage;
 if(!generator.Generate(storageLock, options, &errorMessage))
 {
  if(!errorMessage.isEmpty())
   qCritical() << errorMessage;
  return 2;
 }

 qInfo() << "Генерация описаний классов успешно завершена.";
 return 0;
}

 return a.exec();

 /*
 RDK::UAppCore<RDK::UApplication, UEngineControlQt, RDK::UProject, RDK::UServerControl, RDK::UTestManager, RDK::URpcDispatcher, RDK::URpcDecoderInternal, RDK::URpcDecoderCommon, UServerTransportTcpQt, RDK::UProjectDeployerQt> AppCore;

 if (CmdVariablesMap.count("help"))
 {
  cout << CmdLineDescription << "\n";
  return 1;
 }

 int res(RDK_SUCCESS);

 cout << "NMSDK console version "<<Version<<endl;

 std::string configuration_name;

 int init_res=AppCore.Init(QCoreApplication::applicationFilePath().toLocal8Bit().constData(), "NeuroModelerConsole.ini",
              (QCoreApplication::applicationDirPath()+"/EventsLog/").toLocal8Bit().constData(),
              argc, argv);

 if(init_res != RDK_SUCCESS)
 {
  cout<<"Init: Fail!"<<endl;
  return res;
 }
 cout<<"Init: Success."<<endl;

 if(CmdVariablesMap.count("info"))
 {
  std::string info_target= CmdVariablesMap["info"].as<std::string>();
  std::string result;
  if(info_target == "CollectionsList")
  {
   const char * buf=Storage_GetClassLibrariesList();
   if(buf)
    result=RDK::replace_substring(buf, ",", "\n");
   Engine_FreeBufString(buf);
  }
  else
  if(info_target == "ClassesList")
  {
   const char * buf=Storage_GetClassesNameList();
   if(buf)
    result=RDK::replace_substring(buf, ",", "\n");
   Engine_FreeBufString(buf);
  }
  else
  if(info_target == "CollectionClassesList")
  {
   std::string collection_name;
   if(CmdVariablesMap.count("collection"))
    collection_name=CmdVariablesMap["collection"].as<std::string>();

   const char * buf(0);

   if(collection_name.empty())
    buf=Storage_GetClassesNameList();
   else
    buf=Storage_GetLibraryClassNames(collection_name.c_str());

   if(buf)
    result=RDK::replace_substring(buf, ",", "\n");
   Engine_FreeBufString(buf);
  }
  else
  if(info_target == "ClassProperties")
  {
   std::string class_name=CmdVariablesMap["class"].as<std::string>();
   unsigned mask(0xFFFFFFFF);

   if(CmdVariablesMap.count("mask"))
    mask=CmdVariablesMap["mask"].as<unsigned>();

   const char * buf=Storage_GetClassProperties(class_name.c_str(), mask);
   if(buf)
    result=buf;
   Engine_FreeBufString(buf);
   cout<<"<"<<class_name<<">"<<endl<<result<<"</"<<class_name<<">"<<endl;
   result.clear();
  }
  else
  if(info_target == "ClassStructure")
  {
   std::string class_name=CmdVariablesMap["class"].as<std::string>();
   unsigned mask(0xFFFFFFFF);

   if(CmdVariablesMap.count("mask"))
    mask=CmdVariablesMap["mask"].as<unsigned>();

   const char * buf=Storage_GetClassStructure(class_name.c_str(), mask);
   if(buf)
    result=buf;
   Engine_FreeBufString(buf);
   cout<<"<"<<class_name<<">"<<endl<<result<<"</"<<class_name<<">"<<endl;
   result.clear();
  }
  if(!result.empty())
   cout<<result<<endl;
  MCore_ChannelUnInit(0);
  return 0;
 }

 if (CmdVariablesMap.count("session"))
 {
  unsigned session_id=CmdVariablesMap["session"].as<unsigned>();
  cout << "Session Id=" << session_id<<" has been started"<<endl;
  while(true)
  {
   RDK::Sleep(1);
  }
  cout << "Session Id=" << session_id<<" has been stopped"<<endl;
  return a.exec();
 }

 double calc_time_interval(0.0);
 if (CmdVariablesMap.count("conf"))
 {
  configuration_name = CmdVariablesMap["conf"].as<std::string>();
 }
 else
 {
  cout<<"Configuration name is empty or doesn't set!"<<endl;
  MCore_ChannelUnInit(0);
  return 9000003;
 }

 if(CmdVariablesMap.count("ctime"))
 {
  calc_time_interval = CmdVariablesMap["ctime"].as<double>();
 }

 // Loading configuration
 bool open_res=AppCore.application.OpenProject(configuration_name);
 RDK::GetEnvironmentLock(0)->SetMaxCalcTime(calc_time_interval);
 if(open_res != true)
 {
  cout<<"Open configuration: Fail!"<<endl;
  MCore_ChannelUnInit(0);
  return res;
 }
 cout<<"Open configuration: Success."<<endl;

 if(CmdVariablesMap.count("save_model_bmp"))
 {
  std::string component_name = CmdVariablesMap["save_model_bmp"].as<string>();

  cout<<"Draw component scheme by name: "<<component_name<<endl;

  /// ����� ��������� ��������� ����
  RDK::UDrawEngine DrawEngine;

  /// ����������� ������
  RDK::UGraphics Graph;

  /// ��� ������
  std::string FontType;

  /// ������ ������
  int FontSize;

  /// �����
  RDK::UBitmapFont Font;

  /// ����� ���������
  RDK::UBitmap GraphCanvas;

  /// Xml �������� ����
  RDK::USerStorageXML NetXml;

  Graph.SetCanvas(&GraphCanvas);
  FontType = "Tahoma";
  FontSize = 15;
  RDK::UBitmapFont* font=dynamic_cast<RDK::UBitmapFont*>(RDK::GetCoreLock()->GetFonts().GetFont(FontType,FontSize));
  if(font)
   Font=*font;
  Graph.SetFont(&Font);
  DrawEngine.SetEngine(&Graph);
  DrawEngine.SetFonts(RDK::GetCoreLock()->GetFonts());
      const char *xml=Model_SaveComponentDrawInfo(component_name.c_str());
      if(xml)
          NetXml.Load(xml,"");
      else
          NetXml.Destroy();
      Engine_FreeBufString(xml);
      DrawEngine.SetNetXml(NetXml);

      int rec_width(1024), rec_height(768);
      DrawEngine.CalcRecommendSize(rec_width,rec_height);
  GraphCanvas.SetRes(rec_width, rec_height,RDK::ubmRGB24);
  Graph.SetCanvas(&GraphCanvas);
  DrawEngine.Draw();

  GraphCanvas.ReflectionX();
  SaveBitmapToFile("DrawCanvas.bmp", GraphCanvas);


  MCore_ChannelUnInit(0);
  return 0;
 }


 if(calc_time_interval<=0 || calc_time_interval>10e8)
 {
  cout<<"CalcTimeInterval: Incorrect value "<<calc_time_interval<<"!"<<endl;
  MCore_ChannelUnInit(0);
  return 9000004;
 }
 cout<<"CalcTimeInterval: "<<calc_time_interval<<" sec"<<endl;
 cout<<"Ready to calc."<<endl;


 AppCore.application.StartChannel(0);
 double calc_time(0.0);
 while(!RDK::GetEnvironmentLock(0)->IsCalcFinished())
 {
  calc_time=RDK::GetModelLock(0)->GetTime().GetDoubleTime();
  cout<<"Model time: "<<calc_time<<endl;
  RDK::Sleep(1);
//  if(calc_time>=calc_time_interval)
//   break;
 }
 calc_time=RDK::GetModelLock(0)->GetTime().GetDoubleTime();
 cout<<"Model time: "<<calc_time<<endl;
 AppCore.application.PauseChannel(0);
 RDK::Sleep(100);
 MCore_ChannelUnInit(0);
 return a.exec();*/
}
