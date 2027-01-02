# Configure the internal and public profiles in separate build trees.
if(NOT NMSDK_PUBLIC_PROFILE)
    if(DEFINED NMSDK_PUBLIC_BUILD_KIND)
        message(FATAL_ERROR "Select a fresh build tree for the ordinary profile")
    endif()
    return()
endif()

set(_kind "standard")
if(NMSDK_DEVELOPER_EXAMPLE)
    set(_kind "developer")
endif()
if((DEFINED NMSDK_PUBLIC_BUILD_KIND AND NOT NMSDK_PUBLIC_BUILD_KIND STREQUAL _kind)
    OR (NOT DEFINED NMSDK_PUBLIC_BUILD_KIND AND EXISTS "${CMAKE_BINARY_DIR}/CMakeCache.txt")
    OR NOT NMSDK_DEPLOY_ROOT STREQUAL "${CMAKE_BINARY_DIR}/runtime")
    message(FATAL_ERROR "Select a fresh dedicated public build tree and its default runtime directory")
endif()
set(NMSDK_PUBLIC_BUILD_KIND "${_kind}" CACHE INTERNAL "Dedicated public profile")
if(NOT NO_MOTION_CONTROL OR RDK_USE_ODESOLVER OR RDK_USE_PYTHON OR RDK_USE_TENSORFLOW
    OR RDK_LLM_BUILD_EMBEDDED OR NMSDK_USE_WEBENGINE OR NMSDK_EDUCATION_TEST OR NMSDK_CONTROL_TEST)
    message(FATAL_ERROR "Feature outside the reviewed public profile")
endif()
if(NOT WIN32 AND NOT CMAKE_SYSTEM_NAME STREQUAL "Linux")
    message(FATAL_ERROR "Public profile covers Windows and Linux only")
endif()

include("${CMAKE_CURRENT_LIST_DIR}/PublicPaths.cmake")
nmsdk_map_public_paths()

find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)
set(_nm_rules "${CMAKE_SOURCE_DIR}/Scripts/Distribution")
set(_nm_policy "${_nm_rules}/public_inputs.json")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${_nm_policy}" "${_nm_rules}/public_profile.py")
file(READ "${_nm_policy}" _approved)
string(JSON _count LENGTH "${_approved}" pulse)
math(EXPR _last "${_count}-1")
set(NMSDK_PUBLIC_PULSE_CPP)
foreach(_i RANGE 0 ${_last})
    string(JSON _unit GET "${_approved}" pulse ${_i})
    if(NOT _unit MATCHES "^[A-Za-z0-9_]+[.]cpp$")
        message(FATAL_ERROR "Invalid public translation unit")
    endif()
    list(APPEND NMSDK_PUBLIC_PULSE_CPP "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/${_unit}")
endforeach()
unset(_approved)

file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/Public")
set(NMSDK_PUBLIC_ROOT "${CMAKE_BINARY_DIR}/Public/Assets")
set(NMSDK_RESOURCE_ROOT "${NMSDK_PUBLIC_ROOT}/Bin")
set(_nm_prepare "${Python3_EXECUTABLE}" -I -B "${_nm_rules}/public_profile.py"
    --source "${CMAKE_SOURCE_DIR}" --assets "${NMSDK_PUBLIC_ROOT}")
if(NMSDK_DEVELOPER_EXAMPLE)
    list(APPEND _nm_prepare --developer)
endif()
execute_process(COMMAND ${_nm_prepare} COMMAND_ERROR_IS_FATAL ANY)
add_custom_target(PublicResourceCheck COMMAND ${_nm_prepare} --verify VERBATIM)
option(NMSDK_PUBLIC_TESTS "Build and test the public registry even without GoogleTest" ON)
if(NMSDK_PUBLIC_TESTS)
    enable_testing()
endif()

function(nmsdk_public_checks)
    set(_images)
    foreach(_app IN ITEMS NeuroModeler NeuroModelerConsole NeuroModelerPortal NeuroModelerDispatcher
                          NeuroModelerCompute NeuroModelerCourseCompute)
        if(TARGET ${_app})
            # Shipped native libraries live beside each program in lib/.
            # Do not embed the build machine's Qt paths in a Linux package.
            if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
                set_target_properties(${_app} PROPERTIES
                    BUILD_WITH_INSTALL_RPATH TRUE
                    INSTALL_RPATH "$ORIGIN/lib"
                    INSTALL_RPATH_USE_LINK_PATH FALSE)
            endif()
            add_dependencies(${_app} PublicResourceCheck)
            list(APPEND _images --image "$<TARGET_FILE:${_app}>")
        endif()
    endforeach()
    add_dependencies(Nmsdk-PulseLib.core PublicResourceCheck)
    add_dependencies(NeuroModelerPortalData PublicResourceCheck)
    add_custom_target(PublicImages ALL
        COMMAND ${_nm_prepare} --verify ${_images}
            --runtime "$<TARGET_FILE_DIR:NeuroModeler>" --portal "$<TARGET_FILE_DIR:NeuroModelerPortal>"
        VERBATIM)
    if(NOT NMSDK_PUBLIC_TESTS)
        return()
    endif()
    add_executable(PublicRegistryProbe
        Tests/Integration/ResearchPortal/PublicRegistryProbe.cpp
        Tests/Integration/ResearchPortal/PublicStdpCheck.cpp
        Libraries/Libraries.cpp
        Rdk/Core/Application/UEngineControl.cpp Rdk/Core/Application/UServerTransportTcp.cpp
        Rdk/Core/Application/UProjectDeployer.cpp
        "${NMSDK_PUBLIC_ROOT}/App/ResearchPortal/Portal.qrc"
        "${NMSDK_PUBLIC_ROOT}/App/NeuroModeler/ComponentNames.qrc")
    target_include_directories(PublicRegistryProbe PRIVATE "$<TARGET_PROPERTY:NeuroModelerConsole,INCLUDE_DIRECTORIES>")
    target_link_libraries(PublicRegistryProbe PRIVATE "$<TARGET_PROPERTY:NeuroModelerConsole,LINK_LIBRARIES>")
    set_target_properties(PublicRegistryProbe PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/public-tests/$<CONFIG>")
    if(NMSDK_DEVELOPER_EXAMPLE)
        nmsdk_enable_course_source(PublicRegistryProbe)
    endif()
    add_dependencies(PublicRegistryProbe NeuroModelerConsole)
    add_test(NAME PublicProfile.Resources COMMAND ${_nm_prepare} --verify ${_images}
        --runtime "$<TARGET_FILE_DIR:NeuroModeler>" --portal "$<TARGET_FILE_DIR:NeuroModelerPortal>")
    add_test(NAME PublicProfile.Registry COMMAND PublicRegistryProbe "${NMSDK_PUBLIC_ROOT}")
    add_test(NAME PublicProfile.Stdp COMMAND PublicRegistryProbe --check-stdp)
    set(_audit_roots)
    foreach(_root IN LISTS NMSDK_PUBLIC_EXTERNAL_HEADERS)
        list(APPEND _audit_roots --dependency "${_root}")
    endforeach()
    if(CMAKE_CONFIGURATION_TYPES OR CMAKE_BUILD_TYPE STREQUAL "Release")
        set(_only_release)
        if(CMAKE_CONFIGURATION_TYPES)
            set(_only_release CONFIGURATIONS Release)
        endif()
        add_test(NAME PublicProfile.Paths COMMAND "${Python3_EXECUTABLE}" -I -B
            "${_nm_rules}/check_build_paths.py" --config "$<CONFIG>"
            --source "${CMAKE_SOURCE_DIR}" --build "${CMAKE_BINARY_DIR}" ${_audit_roots}
            ${_images} --image "$<TARGET_FILE:PublicRegistryProbe>" ${_only_release})
        set_tests_properties(PublicProfile.Paths PROPERTIES TIMEOUT 420)
    endif()
    add_test(NAME PublicProfile.Rejections COMMAND "${Python3_EXECUTABLE}" -B
        "${_nm_rules}/test_public_profile.py" --source "${CMAKE_SOURCE_DIR}" --assets "${NMSDK_PUBLIC_ROOT}")
    add_test(NAME PublicProfile.Portal COMMAND "${Python3_EXECUTABLE}" -B
        "${_nm_rules}/test_public_portal.py" --source "${CMAKE_SOURCE_DIR}" --assets "${NMSDK_PUBLIC_ROOT}"
        --portal "$<TARGET_FILE:NeuroModelerPortal>")
    set_tests_properties(PublicProfile.Resources PublicProfile.Registry PublicProfile.Stdp PublicProfile.Rejections PublicProfile.Portal
        PROPERTIES TIMEOUT 150)
    if(WIN32)
        set_tests_properties(PublicProfile.Registry PublicProfile.Stdp PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerConsole>")
    endif()
endfunction()
