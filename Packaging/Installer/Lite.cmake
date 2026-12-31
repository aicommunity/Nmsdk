# Include after defining NeuroModelerInstallCore and its test options.
if(NOT WIN32)
    find_package(CURL 7.55 REQUIRED)
endif()

function(nmsdk_lite_transport target)
    target_link_libraries(${target} PUBLIC NeuroModelerInstallCore)
    if(WIN32)
        target_link_libraries(${target} PRIVATE winhttp)
    else()
        target_link_libraries(${target} PRIVATE CURL::libcurl)
    endif()
endfunction()

add_library(NeuroModelerLite STATIC LiteDownload.h LiteDownload.cpp)
nmsdk_lite_transport(NeuroModelerLite)

if(BUILD_TESTING)
    add_executable(InstallLiteTest tests/InstallLiteTest.cpp)
    target_link_libraries(InstallLiteTest PRIVATE NeuroModelerLite)
    # Private test executable only, never linked by the setup program.
    add_executable(InstallLiteLoopbackTest tests/InstallLiteTest.cpp LiteDownload.cpp)
    target_compile_definitions(InstallLiteLoopbackTest PRIVATE NMSDK_LITE_LOOPBACK_TEST=1)
    nmsdk_lite_transport(InstallLiteLoopbackTest)
    add_test(NAME InstallCore.Lite
        COMMAND "${Python3_EXECUTABLE}" -I -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/lite.py"
            --layout "${NMSDK_LAYOUT_DIR}" --work "${CMAKE_CURRENT_BINARY_DIR}"
            --production "$<TARGET_FILE:InstallLiteTest>" --local "$<TARGET_FILE:InstallLiteLoopbackTest>")
    set_tests_properties(InstallCore.Lite PROPERTIES TIMEOUT 150)
endif()
