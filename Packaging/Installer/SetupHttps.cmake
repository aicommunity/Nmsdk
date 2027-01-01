# Include after Setup.cmake for local transport tests only.
if(NOT BUILD_TESTING)
    return()
endif()
function(nmsdk_setup_resume_test name binary)
    add_test(NAME ${name} COMMAND "${Python3_EXECUTABLE}" -I -B
        "${CMAKE_CURRENT_SOURCE_DIR}/tests/setup_resume.py"
        --setup "$<TARGET_FILE:${binary}>" --layout "${NMSDK_LAYOUT_DIR}"
        --work "${CMAKE_CURRENT_BINARY_DIR}" ${ARGN})
    set_tests_properties(${name} PROPERTIES TIMEOUT 180)
endfunction()

nmsdk_setup_resume_test(InstallCore.ResumeLoopback InstallSetupLoopbackTest --loopback)
find_program(NMSDK_TEST_OPENSSL NAMES openssl)
if(NOT NMSDK_TEST_OPENSSL)
    message(STATUS "InstallCore HTTPS controls need a local openssl executable")
    return()
endif()

function(nmsdk_setup_https_test name binary)
    add_test(NAME ${name} COMMAND "${Python3_EXECUTABLE}" -I -B
        "${CMAKE_CURRENT_SOURCE_DIR}/tests/setup_https.py"
        --setup "$<TARGET_FILE:${binary}>" --layout "${NMSDK_LAYOUT_DIR}"
        --openssl "${NMSDK_TEST_OPENSSL}" --work "${CMAKE_CURRENT_BINARY_DIR}"
        ${ARGN})
    set_tests_properties(${name} PROPERTIES TIMEOUT 150)
endfunction()

nmsdk_setup_https_test(InstallCore.HttpsStock NeuroModelerSetup)
# No process-local trust is an explicitly reported limitation, never a pass.
nmsdk_setup_resume_test(InstallCore.ResumeHttpsStock NeuroModelerSetup --openssl "${NMSDK_TEST_OPENSSL}")
set_tests_properties(InstallCore.HttpsStock InstallCore.ResumeHttpsStock PROPERTIES SKIP_RETURN_CODE 77)

if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    # Keep the instrumented client separate. Neither this define nor its CA
    # option belongs to the production library, the UI or the shipped setup.
    add_executable(InstallSetupHttpsTest SetupMain.cpp SetupModel.cpp LiteDownload.cpp)
    target_compile_definitions(InstallSetupHttpsTest PRIVATE NMSDK_LITE_TEST_CAFILE=1)
    nmsdk_lite_transport(InstallSetupHttpsTest)
    set_target_properties(InstallSetupHttpsTest PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/private-tests/https"
        OUTPUT_NAME NeuroModelerSetup)
    nmsdk_setup_https_test(InstallCore.Https InstallSetupHttpsTest --test-ca)
    nmsdk_setup_resume_test(InstallCore.ResumeHttps InstallSetupHttpsTest --openssl "${NMSDK_TEST_OPENSSL}" --test-ca)
endif()
