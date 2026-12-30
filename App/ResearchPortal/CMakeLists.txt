cmake_minimum_required(VERSION 3.20)
if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    project(NeuroModelerPortal LANGUAGES CXX)
    find_package(QT NAMES Qt6 Qt5 REQUIRED COMPONENTS Core Network)
    find_package(Qt${QT_VERSION_MAJOR} REQUIRED COMPONENTS Core Network)
    foreach(module IN ITEMS Core Network)
        add_library(Nmsdk::Qt::${module} ALIAS Qt${QT_VERSION_MAJOR}::${module})
    endforeach()
endif()

add_library(NeuroModelerExperimentContract STATIC ExperimentRecord.cpp ExperimentRecord.h
    Fig5Compare.cpp Fig5Compare.h
    Fig5Journal.cpp Fig5Journal.h Fig5Stimulus.h Fig5Schedule.cpp Fig5Schedule.h
    RunFiles.cpp RunFiles.h ApplicationFiles.cpp ApplicationFiles.h)
target_compile_features(NeuroModelerExperimentContract PUBLIC cxx_std_17)
target_link_libraries(NeuroModelerExperimentContract PUBLIC Nmsdk::Qt::Core)
target_include_directories(NeuroModelerExperimentContract PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")

find_package(ZLIB 1.2.9 REQUIRED)
add_library(NeuroModelerPortalCore STATIC PilotDataReader.cpp PilotDataReader.h PortalServer.cpp PortalServer.h PortalBridge.cpp PortalBridge.h)
target_compile_features(NeuroModelerPortalCore PUBLIC cxx_std_17)
target_include_directories(NeuroModelerPortalCore PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(NeuroModelerPortalCore PUBLIC Nmsdk::Qt::Core Nmsdk::Qt::Network NeuroModelerExperimentContract PRIVATE ZLIB::ZLIB)

add_executable(NeuroModelerPortal main.cpp Portal.qrc)
target_link_libraries(NeuroModelerPortal PRIVATE NeuroModelerPortalCore)
set(_portal_dir "${CMAKE_BINARY_DIR}/portal/$<CONFIG>")
set_target_properties(NeuroModelerPortal PROPERTIES AUTORCC ON RUNTIME_OUTPUT_DIRECTORY "${_portal_dir}")

# Stage only reviewed inputs. The server verifies all three hashes before it starts.
add_custom_target(NeuroModelerPortalData
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${_portal_dir}/data"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different
        "${CMAKE_CURRENT_SOURCE_DIR}/data/Fig5.json"
        "${CMAKE_CURRENT_SOURCE_DIR}/data/Iris2022.json"
        "${CMAKE_CURRENT_SOURCE_DIR}/../../Bin/Configs/NeuronLab/References/Fig5.dat"
        "${_portal_dir}/data"
    VERBATIM)
add_dependencies(NeuroModelerPortal NeuroModelerPortalData)

add_library(NeuroModelerDesktop STATIC DesktopPresence.h DesktopPresence.cpp DesktopState.protocol.h
    DesktopPresence.protocol.h LabCommand.protocol.h LabCommands.h)
target_compile_features(NeuroModelerDesktop PUBLIC cxx_std_17)
target_include_directories(NeuroModelerDesktop PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(NeuroModelerDesktop PUBLIC Nmsdk::Qt::Core Nmsdk::Qt::Network)

add_executable(NeuroModelerDispatcher DispatcherMain.cpp RunQueue.h RunQueue.cpp
    IrisProtocol.h IrisSeries.cpp IrisSeries.h
    DesktopDirectory.h DesktopDirectory.cpp DesignerOpening.h DesignerOpening.cpp DesignerOpening.protocol.h)
target_link_libraries(NeuroModelerDispatcher PRIVATE NeuroModelerPortalCore NeuroModelerDesktop)
set_target_properties(NeuroModelerDispatcher PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${_portal_dir}")
# Both tools run from the same directory and share one verified data and DLL set.
add_dependencies(NeuroModelerDispatcher NeuroModelerPortal)

if(WIN32 AND NOT QT_FEATURE_static)
    add_custom_command(TARGET NeuroModelerPortal POST_BUILD
        COMMAND "${CMAKE_COMMAND}" -E copy_if_different
            "$<TARGET_FILE:Qt${QT_VERSION_MAJOR}::Core>"
            "$<TARGET_FILE:Qt${QT_VERSION_MAJOR}::Network>"
            "$<TARGET_FILE_DIR:NeuroModelerPortal>"
        VERBATIM)
endif()

if(WIN32)
    # FindZLIB imports a .lib on Windows. The corresponding runtime, when dynamic,
    # belongs to the same prefix (including debug/bin for a debug configuration).
    add_custom_command(TARGET NeuroModelerPortal POST_BUILD
        COMMAND "${CMAKE_COMMAND}"
            "-DLINKED_ZLIB=$<TARGET_FILE:ZLIB::ZLIB>"
            "-DPORTAL_DIR=$<TARGET_FILE_DIR:NeuroModelerPortal>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/CopyZlib.cmake"
        VERBATIM)
endif()
