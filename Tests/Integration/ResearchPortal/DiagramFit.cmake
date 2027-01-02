# Reuse the real Designer's compile options, linked libraries, and GUI objects.
set(_fit_probe -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
    "${CMAKE_BINARY_DIR}" --diagram-fit --tag Live01)
add_custom_target(DiagramFitTest
    COMMAND "${Python3_EXECUTABLE}" ${_fit_probe}
    DEPENDS NeuroModeler VERBATIM)
add_test(NAME ResearchPortal.DiagramFit.Build COMMAND "${Python3_EXECUTABLE}" ${_fit_probe})
set_tests_properties(ResearchPortal.DiagramFit.Build PROPERTIES
    FIXTURES_SETUP DiagramFit RUN_SERIAL TRUE TIMEOUT 300)
add_test(NAME ResearchPortal.DiagramFit.Viewport
    COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/diagram_fit.py"
        --driver "${CMAKE_BINARY_DIR}/runtime/Release/DiagramFitTestLive01${CMAKE_EXECUTABLE_SUFFIX}"
        --project "${CMAKE_SOURCE_DIR}/Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5")
set_tests_properties(ResearchPortal.DiagramFit.Viewport PROPERTIES FIXTURES_REQUIRED DiagramFit TIMEOUT 140)
if(WIN32)
    set_tests_properties(ResearchPortal.DiagramFit.Viewport PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=set:$ENV{SystemRoot}/Fonts")
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    # The driver is copied into an empty profile. Its $ORIGIN/lib may be empty
    # even when Qt modules are available in the configured build toolchain.
    foreach(_module Core Charts Core5Compat)
        if(TARGET Qt${QT_VERSION_MAJOR}::${_module})
            set_property(TEST ResearchPortal.DiagramFit.Viewport APPEND PROPERTY ENVIRONMENT_MODIFICATION
                "LD_LIBRARY_PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::${_module}>")
        endif()
    endforeach()
endif()
foreach(_language ru en)
    set(_watch_check "ResearchPortal.DiagramFit.Watch.${_language}")
    add_test(NAME ${_watch_check}
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/diagram_fit.py"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/DiagramFitTestLive01${CMAKE_EXECUTABLE_SUFFIX}"
            --project "${CMAKE_SOURCE_DIR}/Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
            --watch ${_language})
    set_tests_properties(${_watch_check} PROPERTIES FIXTURES_REQUIRED DiagramFit TIMEOUT 90)
    get_property(_watch_env TEST ResearchPortal.DiagramFit.Viewport PROPERTY ENVIRONMENT_MODIFICATION)
    if(_watch_env)
        set_property(TEST ${_watch_check} PROPERTY ENVIRONMENT_MODIFICATION "${_watch_env}")
    endif()
endforeach()
unset(_watch_env)
unset(_watch_check)
unset(_fit_probe)
