# Build the test with the same Qt, RDK and Designer objects as the application.
set(_designer_practice_probe -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
    "${CMAKE_BINARY_DIR}" --course-designer --tag Live01)
add_custom_target(DesignerPracticeTest
    COMMAND "${Python3_EXECUTABLE}" ${_designer_practice_probe}
    DEPENDS NeuroModeler VERBATIM)
add_test(NAME ResearchPortal.DesignerPractice.Build
    COMMAND "${Python3_EXECUTABLE}" ${_designer_practice_probe})
set_tests_properties(ResearchPortal.DesignerPractice.Build PROPERTIES
    FIXTURES_SETUP DesignerPractice RUN_SERIAL TRUE TIMEOUT 300)

foreach(_case IN ITEMS pass global default deviation mode gain missing port extra
        different changed late post-file automatic cancel-create cancel-load bad-load external foreign-save watch-cable watch-pca)
    set(_test "ResearchPortal.DesignerPractice.${_case}")
    add_test(NAME "${_test}" COMMAND "${Python3_EXECUTABLE}" ${_designer_practice_probe} --designer-case "${_case}")
    set_tests_properties("${_test}" PROPERTIES FIXTURES_REQUIRED DesignerPractice TIMEOUT 90)
    if(_case MATCHES "^watch-")
        set_tests_properties("${_test}" PROPERTIES TIMEOUT 180)
    endif()
    if(WIN32)
        set_tests_properties("${_test}" PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=set:$ENV{SystemRoot}/Fonts")
    endif()
endforeach()
unset(_test)
unset(_designer_practice_probe)
