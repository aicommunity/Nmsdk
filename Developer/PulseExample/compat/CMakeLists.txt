# Include from Developer/PulseExample after the main portal targets exist.
if(NOT NMSDK_DEVELOPER_EXAMPLE OR NOT TARGET NeuroModelerComputeConfig)
    return()
endif()

set(_nm_course_resource "${CMAKE_CURRENT_SOURCE_DIR}/CourseExample.qrc")
if(NMSDK_PUBLIC_PROFILE)
    set(_nm_course_resource "${NMSDK_PUBLIC_ROOT}/Developer/PulseExample/compat/CourseExample.qrc")
endif()
add_executable(NeuroModelerCourseCompute CourseCompute.cpp CourseProtocol.h "${_nm_course_resource}")
target_link_libraries(NeuroModelerCourseCompute PRIVATE NeuroModelerComputeConfig)
set_target_properties(NeuroModelerCourseCompute PROPERTIES
    AUTORCC ON RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal/$<CONFIG>")

if(WIN32)
    if(TARGET NeuroModelerComputeRuntime)
        add_dependencies(NeuroModelerCourseCompute NeuroModelerComputeRuntime)
    endif()
    if(TARGET NeuroModelerPortal AND NOT QT_FEATURE_static)
        add_dependencies(NeuroModelerCourseCompute NeuroModelerPortal)
    endif()
endif()

if(BUILD_TESTING OR NMSDK_DEVELOPER_TESTS)
    add_executable(CourseProtocolTest CourseProtocolTest.cpp "${_nm_course_resource}")
    target_link_libraries(CourseProtocolTest PRIVATE NeuroModelerComputeConfig)
    set_target_properties(CourseProtocolTest PROPERTIES
        AUTORCC ON RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/developer-tests/$<CONFIG>")
    add_executable(CourseSlowConsole CourseSlowConsole.cpp)
    add_executable(CourseSlowRun CourseSlowConsole.cpp)
    target_compile_definitions(CourseSlowRun PRIVATE COURSE_STALL_DURING_RUN)
    set_target_properties(CourseSlowConsole CourseSlowRun PROPERTIES AUTOMOC OFF AUTOUIC OFF AUTORCC OFF
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/developer-tests/$<CONFIG>")
    add_test(NAME Developer.CoursePulse.Protocol COMMAND CourseProtocolTest)
    if(WIN32)
        add_dependencies(CourseProtocolTest NeuroModelerCourseCompute)
        set_tests_properties(Developer.CoursePulse.Protocol PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerCourseCompute>")
    endif()
endif()
