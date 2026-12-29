# Include from Tests/Integration/Libraries/CMakeLists.txt only in the isolated server tree.
add_executable(Uni01 EXCLUDE_FROM_ALL
    "${CMAKE_CURRENT_LIST_DIR}/probe.cpp"
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support/ConsoleLikeInit.cpp")
target_link_libraries(Uni01 PRIVATE rdk.static.qt Rdk-HardwareLib.qt
    Nmsdk-MotionControlLib.qt Nmsdk-PulseLib.qt GTest::gtest)
target_include_directories(Uni01 PRIVATE "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include"
    "${CMAKE_SOURCE_DIR}/Rdk/Core" "${CMAKE_SOURCE_DIR}/Libraries"
    "${CMAKE_SOURCE_DIR}/Tests/Integration/Support" "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
set_target_properties(Uni01 PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${PULSELIB_TEST_OUTPUT_DIR}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${PULSELIB_TEST_OUTPUT_DIR}")
