# Entered only in a dedicated developer tree. The library registration lives in
# Libraries.cpp, which the two production targets compile independently.
function(nmsdk_enable_course_source target)
    target_compile_definitions(${target} PRIVATE NMSDK_DEVELOPER_EXAMPLE)
    target_sources(${target} PRIVATE DeveloperLibrary.h NCoursePulse.h PulseShape.h)
endfunction()

nmsdk_enable_course_source(NeuroModeler)
nmsdk_enable_course_source(NeuroModelerConsole)
add_subdirectory(compat)

if(NOT BUILD_TESTING AND NOT NMSDK_DEVELOPER_TESTS)
    return()
endif()

add_executable(CoursePulseShape tests/Shape.cpp)
set_target_properties(CoursePulseShape PROPERTIES AUTOMOC OFF AUTOUIC OFF AUTORCC OFF)
add_test(NAME Developer.CoursePulse.Shape COMMAND CoursePulseShape)

add_executable(CoursePulseRegistry tests/Registry.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UEngineControl.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UServerTransportTcp.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UProjectDeployer.cpp")
nmsdk_enable_course_source(CoursePulseRegistry)
target_include_directories(CoursePulseRegistry PRIVATE
    "$<TARGET_PROPERTY:NeuroModelerConsole,INCLUDE_DIRECTORIES>")
target_link_libraries(CoursePulseRegistry PRIVATE
    "$<TARGET_PROPERTY:NeuroModelerConsole,LINK_LIBRARIES>")
set_target_properties(CoursePulseRegistry CoursePulseShape PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/developer-tests/$<CONFIG>")
add_test(NAME Developer.CoursePulse.Registry COMMAND CoursePulseRegistry)
set_tests_properties(Developer.CoursePulse.Registry PROPERTIES TIMEOUT 60)
if(WIN32)
    set_tests_properties(Developer.CoursePulse.Registry PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerConsole>")
endif()

find_package(Python3 3.10 QUIET COMPONENTS Interpreter)
if(Python3_Interpreter_FOUND)
    include("${CMAKE_CURRENT_LIST_DIR}/Palette.cmake")
    set(NMSDK_DEVELOPER_STANDARD_CONSOLE "" CACHE FILEPATH
        "Optional unmodified console executable for the missing-class check")
    set(_standard)
    if(NMSDK_DEVELOPER_STANDARD_CONSOLE)
        list(APPEND _standard --standard "${NMSDK_DEVELOPER_STANDARD_CONSOLE}")
    endif()
    add_test(NAME Developer.CoursePulse.Rejections
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_roundtrip.py")
    add_test(NAME Developer.CoursePulse.Project
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/roundtrip.py"
            --console "$<TARGET_FILE:NeuroModelerConsole>" --gui "$<TARGET_FILE:NeuroModeler>" ${_standard})
    set_tests_properties(Developer.CoursePulse.Project PROPERTIES TIMEOUT 340)
else()
    message(STATUS "Developer.CoursePulse.Project requires Python 3.10 or later")
endif()
