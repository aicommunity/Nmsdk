# Include after Lite.cmake. The shared model has no console or Qt dependencies.
add_library(NeuroModelerSetupModel STATIC SetupModel.h SetupModel.cpp)
target_link_libraries(NeuroModelerSetupModel PUBLIC NeuroModelerLite)
add_executable(NeuroModelerSetup SetupMain.cpp)
include("${CMAKE_CURRENT_LIST_DIR}/../Launcher/Engine.cmake")
target_compile_definitions(NeuroModelerSetup PRIVATE NMSDK_SETUP_LAUNCH=1)
target_link_libraries(NeuroModelerSetup PRIVATE NeuroModelerSetupModel NeuroModelerLaunchEngine)

if(BUILD_TESTING)
    add_executable(InstallSelectionTest tests/SelectionTest.cpp)
    target_link_libraries(InstallSelectionTest PRIVATE NeuroModelerInstallCore)
    add_test(NAME InstallCore.Selection COMMAND InstallSelectionTest)

    add_executable(InstallSetupModelTest tests/InstallSetupModelTest.cpp)
    target_link_libraries(InstallSetupModelTest PRIVATE NeuroModelerSetupModel)
    # Never link this executable with a shipping application.
    add_executable(InstallSetupLoopbackTest SetupMain.cpp SetupModel.cpp LiteDownload.cpp)
    target_compile_definitions(InstallSetupLoopbackTest PRIVATE NMSDK_LITE_LOOPBACK_TEST=1)
    nmsdk_lite_transport(InstallSetupLoopbackTest)
    add_test(NAME InstallCore.Setup
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/setup.py"
            --layout "${NMSDK_LAYOUT_DIR}" --work "${CMAKE_CURRENT_BINARY_DIR}"
            --production "$<TARGET_FILE:NeuroModelerSetup>"
            --model "$<TARGET_FILE:InstallSetupModelTest>"
            --local "$<TARGET_FILE:InstallSetupLoopbackTest>")
    set_tests_properties(InstallCore.Setup PROPERTIES TIMEOUT 150)
endif()

include("${CMAKE_CURRENT_LIST_DIR}/Wizard.cmake")
if(BUILD_TESTING)
    set(_desktop_driver)
    if(TARGET InstallStartUiTest)
        set(_desktop_driver --driver "$<TARGET_FILE:InstallStartUiTest>")
    endif()
    add_test(NAME InstallCore.Standalone
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/desktop_setup.py"
            --layout "${NMSDK_LAYOUT_DIR}" --work "${CMAKE_CURRENT_BINARY_DIR}"
            --production "$<TARGET_FILE:NeuroModelerSetup>" ${_desktop_driver})
    set(_component_args --layout "${NMSDK_LAYOUT_DIR}" --work "${CMAKE_CURRENT_BINARY_DIR}"
                        --production "$<TARGET_FILE:NeuroModelerSetup>")
    add_test(NAME InstallCore.Components
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/parts_setup.py"
            ${_component_args} ${_desktop_driver})
    add_test(NAME InstallCore.ComponentsLite
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/parts_setup.py"
            ${_component_args} --loopback "$<TARGET_FILE:InstallSetupLoopbackTest>")
    add_test(NAME InstallCore.ComponentsIntegrity
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/parts_integrity.py"
            ${_component_args})
    set(_component_tests InstallCore.Standalone InstallCore.Components InstallCore.ComponentsLite InstallCore.ComponentsIntegrity)
    set_tests_properties(${_component_tests} PROPERTIES TIMEOUT 150)
    if(NOT WIN32 AND TARGET InstallStartUiTest)
        set_tests_properties(${_component_tests} PROPERTIES ENVIRONMENT "WIZARD_TEST_QT=${_payload_qt}")
    endif()
endif()
