add_executable(Test_ArduinoHardwareLib Test_ArduinoHardwareLib.cpp)

target_link_libraries(Test_ArduinoHardwareLib PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_ArduinoComponentGuiRegistry Test_ArduinoComponentGuiRegistry.cpp)

target_sources(Test_ArduinoComponentGuiRegistry PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UComponentFormRegistry.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UVisualControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGenericComponentControllerWidget.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UGuiTelemetry.cpp
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)

target_compile_definitions(Test_ArduinoComponentGuiRegistry PRIVATE RDK_QT RDK_LIB_TYPE= RDK_CALL=)

target_include_directories(Test_ArduinoComponentGuiRegistry PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt
)

target_link_libraries(Test_ArduinoComponentGuiRegistry PRIVATE
  Rdk-HardwareLib.gui
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Widgets
  Nmsdk::Qt::Gui
)

include(GoogleTest)
add_executable(Test_ArduinoBoardEdges Test_ArduinoBoardEdges.cpp)

target_sources(Test_ArduinoBoardEdges PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)

target_compile_definitions(Test_ArduinoBoardEdges PRIVATE RDK_LIB_TYPE= RDK_CALL=)

target_link_libraries(Test_ArduinoBoardEdges PRIVATE
  Rdk-HardwareLib.qt
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_ArduinoPinMap Test_ArduinoPinMap.cpp)

target_link_libraries(Test_ArduinoPinMap PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_ArduinoFirmataClient Test_ArduinoFirmataClient.cpp)

target_link_libraries(Test_ArduinoFirmataClient PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_ArduinoSampleBuffer Test_ArduinoSampleBuffer.cpp)

target_link_libraries(Test_ArduinoSampleBuffer PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_HardwareCatalog Test_HardwareCatalog.cpp)

target_link_libraries(Test_HardwareCatalog PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_AssemblySceneBuilder Test_AssemblySceneBuilder.cpp)

target_link_libraries(Test_AssemblySceneBuilder PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_executable(Test_ArduinoDeviceIO Test_ArduinoDeviceIO.cpp)

target_link_libraries(Test_ArduinoDeviceIO PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

gtest_discover_tests(Test_ArduinoPinMap)
gtest_discover_tests(Test_ArduinoFirmataClient)
gtest_discover_tests(Test_ArduinoSampleBuffer)
gtest_discover_tests(Test_ArduinoHardwareLib)
gtest_discover_tests(Test_ArduinoBoardEdges)
gtest_discover_tests(Test_ArduinoComponentGuiRegistry)

add_executable(Test_ComponentGuiDockChrome Test_ComponentGuiDockChrome.cpp)

target_include_directories(Test_ComponentGuiDockChrome PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt
)

target_link_libraries(Test_ComponentGuiDockChrome PRIVATE
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Widgets
)

gtest_discover_tests(Test_ComponentGuiDockChrome)
gtest_discover_tests(Test_HardwareCatalog)
gtest_discover_tests(Test_AssemblySceneBuilder)
gtest_discover_tests(Test_ArduinoDeviceIO)

add_executable(Test_ArduinoProtocolPlugins Test_ArduinoProtocolPlugins.cpp)

target_link_libraries(Test_ArduinoProtocolPlugins PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

gtest_discover_tests(Test_ArduinoProtocolPlugins)

add_executable(Test_ArduinoFirmataI2cPending Test_ArduinoFirmataI2cPending.cpp)

target_sources(Test_ArduinoFirmataI2cPending PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)

target_compile_definitions(Test_ArduinoFirmataI2cPending PRIVATE RDK_LIB_TYPE= RDK_CALL=)

target_link_libraries(Test_ArduinoFirmataI2cPending PRIVATE
  Rdk-HardwareLib.qt
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

gtest_discover_tests(Test_ArduinoFirmataI2cPending)

add_executable(Test_FirmwareManifestCatalog Test_FirmwareManifestCatalog.cpp)
target_link_libraries(Test_FirmwareManifestCatalog PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)
gtest_discover_tests(Test_FirmwareManifestCatalog)

find_program(NMSDK_PYTHON NAMES python python3 py)
if(NMSDK_PYTHON)
  add_test(
    NAME ValidateHardwareCatalog
    COMMAND ${NMSDK_PYTHON} ${CMAKE_SOURCE_DIR}/Scripts/validate_hardware_catalog.py
    WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
  )
  set_tests_properties(ValidateHardwareCatalog PROPERTIES LABELS "hardware;catalog")
  add_test(
    NAME ValidateHardwareSpikeConfigs
    COMMAND ${NMSDK_PYTHON} ${CMAKE_SOURCE_DIR}/Scripts/validate_hardware_spike_configs.py
    WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
  )
  set_tests_properties(ValidateHardwareSpikeConfigs PROPERTIES LABELS "hardware;catalog;spike")
endif()

add_executable(Test_WheeledRobotEdges Test_WheeledRobotEdges.cpp)
target_sources(Test_WheeledRobotEdges PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)
target_compile_definitions(Test_WheeledRobotEdges PRIVATE RDK_LIB_TYPE= RDK_CALL=)
target_link_libraries(Test_WheeledRobotEdges PRIVATE
  Rdk-HardwareLib.qt
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)


add_test(NAME Test_WheeledRobotEdges COMMAND Test_WheeledRobotEdges)

add_executable(Test_WheeledDriveLogic Test_WheeledDriveLogic.cpp)
target_link_libraries(Test_WheeledDriveLogic PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)


add_test(NAME Test_WheeledDriveLogic COMMAND Test_WheeledDriveLogic)

add_executable(Test_WaveshareUgvJsonProtocol Test_WaveshareUgvJsonProtocol.cpp)
target_link_libraries(Test_WaveshareUgvJsonProtocol PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)


add_test(NAME Test_WaveshareUgvJsonProtocol COMMAND Test_WaveshareUgvJsonProtocol)

add_executable(Test_NmsdkMotorHubPluginDual Test_NmsdkMotorHubPluginDual.cpp)
target_link_libraries(Test_NmsdkMotorHubPluginDual PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)


add_test(NAME Test_NmsdkMotorHubPluginDual COMMAND Test_NmsdkMotorHubPluginDual)

add_executable(Test_MotorDriverSetPin Test_MotorDriverSetPin.cpp)
target_sources(Test_MotorDriverSetPin PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)
target_compile_definitions(Test_MotorDriverSetPin PRIVATE RDK_LIB_TYPE= RDK_CALL=)
target_link_libraries(Test_MotorDriverSetPin PRIVATE
  Rdk-HardwareLib.qt
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)


add_test(NAME Test_MotorDriverSetPin COMMAND Test_MotorDriverSetPin)

add_executable(Test_HardwareModulesCatalog Test_HardwareModulesCatalog.cpp)
target_sources(Test_HardwareModulesCatalog PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)
target_compile_definitions(Test_HardwareModulesCatalog PRIVATE RDK_LIB_TYPE= RDK_CALL=)
target_link_libraries(Test_HardwareModulesCatalog PRIVATE
  Rdk-HardwareLib.qt
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)



add_test(NAME Test_HardwareModulesCatalog COMMAND Test_HardwareModulesCatalog)

add_executable(Test_DeviceIOModulePins Test_DeviceIOModulePins.cpp)
target_sources(Test_DeviceIOModulePins PRIVATE
  ${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp
)
target_compile_definitions(Test_DeviceIOModulePins PRIVATE RDK_LIB_TYPE= RDK_CALL=)
target_link_libraries(Test_DeviceIOModulePins PRIVATE
  Rdk-HardwareLib.qt
  rdk.static.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)


add_test(NAME Test_DeviceIOModulePins COMMAND Test_DeviceIOModulePins)

add_executable(Test_SensorHubFrameDecode Test_SensorHubFrameDecode.cpp)
target_link_libraries(Test_SensorHubFrameDecode PRIVATE
  Rdk-HardwareLib.qt
  GTest::gtest
  GTest::gtest_main
  Nmsdk::Qt::Core
)

add_test(NAME Test_SensorHubFrameDecode COMMAND Test_SensorHubFrameDecode)
