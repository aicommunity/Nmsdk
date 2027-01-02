# Reuse the production Designer's actual Qt resources, registration and diagram
# objects. No rebuild or deployment of the GUI is performed by either test.
if(NOT NMSDK_DEVELOPER_EXAMPLE OR NOT CMAKE_BUILD_TYPE STREQUAL "Release" OR
   NOT ((CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_GENERATOR MATCHES "^(Ninja|Unix Makefiles)$") OR
        (WIN32 AND MSVC AND CMAKE_GENERATOR STREQUAL "Ninja")))
    message(STATUS "Developer palette test requires the Release Designer with Ninja (MSVC/Linux) or Unix Makefiles on Linux")
    return()
endif()
set(_palette_probe "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
    "${CMAKE_BINARY_DIR}" --course-palette --tag Live01)
add_custom_target(CoursePulsePalette
    COMMAND ${_palette_probe}
    DEPENDS NeuroModeler VERBATIM)
add_test(NAME Developer.Palette.Build COMMAND ${_palette_probe})
set_tests_properties(Developer.Palette.Build PROPERTIES
    FIXTURES_SETUP CoursePulseQt RUN_SERIAL TRUE TIMEOUT 300)
add_test(NAME Developer.Palette.Connect COMMAND ${_palette_probe} --palette-run)
set_tests_properties(Developer.Palette.Connect PROPERTIES
    FIXTURES_REQUIRED CoursePulseQt TIMEOUT 150)
if(WIN32)
    set_tests_properties(Developer.Palette.Connect PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=set:$ENV{SystemRoot}/Fonts")
endif()
unset(_palette_probe)
