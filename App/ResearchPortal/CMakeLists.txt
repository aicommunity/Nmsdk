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

set(_nm_portal_assets "${CMAKE_CURRENT_SOURCE_DIR}")
if(NMSDK_PUBLIC_PROFILE)
    if(NOT NMSDK_PUBLIC_ROOT OR CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
        message(FATAL_ERROR "Use the public root configuration")
    endif()
    set(_nm_portal_assets "${NMSDK_PUBLIC_ROOT}/App/ResearchPortal")
endif()
option(NMSDK_PORTAL_COMPONENTS "Build the selectable portal for Lite and Full" OFF)
if(NMSDK_PORTAL_COMPONENTS)
    if(NMSDK_PUBLIC_PROFILE)
        set(_component_assets "${NMSDK_PUBLIC_ROOT}")
    elseif(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR AND IS_ABSOLUTE "${NMSDK_PORTAL_COMPONENT_ASSETS}")
        # A standalone build can reuse a previously prepared public tree.
        set(_component_assets "${NMSDK_PORTAL_COMPONENT_ASSETS}")
        set(_nm_portal_assets "${_component_assets}/App/ResearchPortal")
    else()
        message(FATAL_ERROR "Selectable sections require public assets. Pass NMSDK_PORTAL_COMPONENT_ASSETS for a standalone build.")
    endif()
    if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
        # Match the service layout of cmake/PublicProfile.cmake in standalone builds too.
        set(CMAKE_BUILD_WITH_INSTALL_RPATH TRUE)
        set(CMAKE_INSTALL_RPATH "$ORIGIN/lib")
        set(CMAKE_INSTALL_RPATH_USE_LINK_PATH FALSE)
    endif()
    find_package(Python3 3.9 REQUIRED COMPONENTS Interpreter)
    set(_content_index "${CMAKE_CURRENT_BINARY_DIR}/PortalContent.inc")
    add_custom_target(NeuroModelerPortalContent
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/../../Packaging/web_parts.py"
            --assets "${_component_assets}" --output "${CMAKE_BINARY_DIR}/portal/Content"
            --header "${_content_index}"
        BYPRODUCTS "${_content_index}" VERBATIM)
    if(TARGET PublicResourceCheck)
        add_dependencies(NeuroModelerPortalContent PublicResourceCheck)
    endif()
    add_executable(NeuroModelerPortal main.cpp PortalContent.cpp PortalContent.h
        "${_content_index}" "${_nm_portal_assets}/Guide.qrc")
    target_include_directories(NeuroModelerPortal PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
    target_compile_definitions(NeuroModelerPortal PRIVATE NMSDK_PORTAL_COMPONENTS)
    add_dependencies(NeuroModelerPortal NeuroModelerPortalContent)
else()
    add_executable(NeuroModelerPortal main.cpp "${_nm_portal_assets}/Portal.qrc" "${_nm_portal_assets}/Guide.qrc")
endif()
target_link_libraries(NeuroModelerPortal PRIVATE NeuroModelerPortalCore)
set(_portal_dir "${CMAKE_BINARY_DIR}/portal/$<CONFIG>")
set_target_properties(NeuroModelerPortal PROPERTIES AUTORCC ON RUNTIME_OUTPUT_DIRECTORY "${_portal_dir}")

# Stage only reviewed inputs. The server verifies all three hashes before it starts.
add_custom_target(NeuroModelerPortalData
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${_portal_dir}/data"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different
        "${_nm_portal_assets}/data/Fig5.json"
        "${_nm_portal_assets}/data/Iris2022.json"
        "${_nm_portal_assets}/../../Bin/Configs/NeuronLab/References/Fig5.dat"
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

option(NMSDK_PORTAL_NETWORK "Enable authenticated connections to explicitly selected compute servers" OFF)
if(NMSDK_PORTAL_NETWORK)
    find_package(OpenSSL 3.0 REQUIRED COMPONENTS SSL Crypto)
    add_library(NeuroModelerComputeTransport STATIC ComputeTransport.cpp ComputeTransport.h)
    target_compile_features(NeuroModelerComputeTransport PUBLIC cxx_std_17)
    target_include_directories(NeuroModelerComputeTransport PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
    target_link_libraries(NeuroModelerComputeTransport PUBLIC Nmsdk::Qt::Core Nmsdk::Qt::Network
        PRIVATE OpenSSL::SSL OpenSSL::Crypto)

    add_library(NeuroModelerComputeConfig STATIC ComputeConfig.cpp ComputeConfig.h ComputeProtocol.h)
    target_link_libraries(NeuroModelerComputeConfig PUBLIC NeuroModelerComputeTransport NeuroModelerExperimentContract)
    add_executable(NeuroModelerCompute ComputeMain.cpp SharedProject.cpp SharedProject.h
        RunQueue.cpp RunQueue.h DesktopDirectory.cpp DesktopDirectory.h)
    target_link_libraries(NeuroModelerCompute PRIVATE NeuroModelerComputeConfig
        NeuroModelerPortalCore NeuroModelerDesktop)
    set_target_properties(NeuroModelerCompute PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${_portal_dir}")
    target_sources(NeuroModelerDispatcher PRIVATE ComputeClient.cpp ComputeClient.h)
    target_compile_definitions(NeuroModelerDispatcher PRIVATE NMSDK_PORTAL_NETWORK)
    target_link_libraries(NeuroModelerDispatcher PRIVATE NeuroModelerComputeConfig)
    if(WIN32)
        # FindOpenSSL may expose only the import libraries. Limit automatic
        # staging to the matching SDK prefix, never an arbitrary PATH entry.
        get_filename_component(_ssl_prefix "${OPENSSL_INCLUDE_DIR}" DIRECTORY)
        set(_ssl_bin "${_ssl_prefix}/bin" CACHE PATH "OpenSSL 3 runtime directory for the portal")
        if(EXISTS "${_ssl_bin}/libcrypto-3-x64.dll" AND EXISTS "${_ssl_bin}/libssl-3-x64.dll")
            add_custom_target(NeuroModelerComputeRuntime
                COMMAND "${CMAKE_COMMAND}" -E make_directory "${_portal_dir}"
                COMMAND "${CMAKE_COMMAND}" -E copy_if_different
                    "${_ssl_bin}/libcrypto-3-x64.dll" "${_ssl_bin}/libssl-3-x64.dll" "${_portal_dir}"
                VERBATIM)
            add_dependencies(NeuroModelerCompute NeuroModelerComputeRuntime)
            add_dependencies(NeuroModelerDispatcher NeuroModelerComputeRuntime)
        endif()
        if(NOT QT_FEATURE_static)
            add_dependencies(NeuroModelerCompute NeuroModelerPortal)
        endif()
    endif()
    if(BUILD_TESTING)
        add_executable(ComputeTransportTest EXCLUDE_FROM_ALL
            "../../Tests/Integration/ResearchPortal/ComputeTransportTest.cpp")
        target_link_libraries(ComputeTransportTest PRIVATE NeuroModelerComputeTransport)
        if(TARGET NeuroModelerComputeRuntime)
            add_dependencies(ComputeTransportTest NeuroModelerComputeRuntime)
        endif()
        set_target_properties(ComputeTransportTest PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${_portal_dir}")
        if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
            enable_testing()
        endif()
        find_program(NMSDK_TEST_OPENSSL NAMES openssl)
        find_package(Python3 QUIET COMPONENTS Interpreter)
        if(NMSDK_TEST_OPENSSL AND Python3_Interpreter_FOUND)
            add_test(NAME ResearchPortal.Network.Transport
                COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/../../Scripts/ResearchPortal/network_transport.py"
                    --openssl "${NMSDK_TEST_OPENSSL}" --test "$<TARGET_FILE:ComputeTransportTest>")
            set_tests_properties(ResearchPortal.Network.Transport PROPERTIES TIMEOUT 90)
        endif()
    endif()
endif()
