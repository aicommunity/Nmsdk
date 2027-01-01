cmake_minimum_required(VERSION 3.16)

message(STATUS "ComponentSystem integration tests directory created")

add_executable(RdkFeedbackLinksTest
    FeedbackLinksTest.cpp
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp")
target_link_libraries(RdkFeedbackLinksTest PRIVATE rdk.static.qt)
target_include_directories(RdkFeedbackLinksTest PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include"
    "${CMAKE_SOURCE_DIR}/Rdk/Core")
set_target_properties(RdkFeedbackLinksTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
foreach(case_name IN ITEMS Pool Reconnect Errors PeerError)
    add_test(NAME Rdk.FeedbackLinks.${case_name} COMMAND RdkFeedbackLinksTest "${case_name}")
    set_tests_properties(Rdk.FeedbackLinks.${case_name} PROPERTIES TIMEOUT 30)
    if(WIN32)
        set_tests_properties(Rdk.FeedbackLinks.${case_name} PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
endforeach()

# Exercise static teardown with the real glog registry on Linux.
if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    add_executable(RdkFanoutShutdownTest
        FanoutShutdownTest.cpp
        "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp")
    target_include_directories(RdkFanoutShutdownTest PRIVATE
        "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include"
        "${CMAKE_SOURCE_DIR}/Rdk/Core")
    target_link_libraries(RdkFanoutShutdownTest PRIVATE rdk.static.qt)
    target_link_options(RdkFanoutShutdownTest PRIVATE
        "LINKER:--wrap=_ZN6google10AddLogSinkEPNS_7LogSinkE"
        "LINKER:--wrap=_ZN6google13RemoveLogSinkEPNS_7LogSinkE")
    set_target_properties(RdkFanoutShutdownTest PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    foreach(mode IN ITEMS shutdown detach return exit)
        add_test(NAME Rdk.FanoutShutdown.${mode} COMMAND RdkFanoutShutdownTest "${mode}")
        set_tests_properties(Rdk.FanoutShutdown.${mode} PROPERTIES TIMEOUT 15)
    endforeach()
endif()

add_executable(RdkMatrixResizeTest MatrixResizeTest.cpp
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Math/MMatrixBase.cpp")
target_include_directories(RdkMatrixResizeTest PRIVATE "${CMAKE_SOURCE_DIR}/Rdk/Core")
set_target_properties(RdkMatrixResizeTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
add_test(NAME Rdk.MatrixResize COMMAND RdkMatrixResizeTest)
set_tests_properties(Rdk.MatrixResize PROPERTIES TIMEOUT 30)
