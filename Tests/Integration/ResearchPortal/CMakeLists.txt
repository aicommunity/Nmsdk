# Use the same class registrations and libraries as the console without installing this tool.
add_executable(PortalComponentInventory EXCLUDE_FROM_ALL
    ComponentInventory.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UEngineControl.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UServerTransportTcp.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UProjectDeployer.cpp")
target_include_directories(PortalComponentInventory PRIVATE
    "$<TARGET_PROPERTY:NeuroModelerConsole,INCLUDE_DIRECTORIES>")
target_link_libraries(PortalComponentInventory PRIVATE
    "$<TARGET_PROPERTY:NeuroModelerConsole,LINK_LIBRARIES>")
set_target_properties(PortalComponentInventory PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")

add_executable(NeuroModelerArchiveCheck ArchiveCheck.cpp)
target_link_libraries(NeuroModelerArchiveCheck PRIVATE Nmsdk::Qt::Core)
set_target_properties(NeuroModelerArchiveCheck PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
add_test(NAME ResearchPortal.ArchiveData
    COMMAND NeuroModelerArchiveCheck "${CMAKE_SOURCE_DIR}")
add_test(NAME ResearchPortal.ArchiveMutations
    COMMAND NeuroModelerArchiveCheck "${CMAKE_SOURCE_DIR}" --self-test)

if(WIN32)
    set_tests_properties(ResearchPortal.ArchiveData ResearchPortal.ArchiveMutations
        PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
endif()

add_executable(ExperimentRecordTest ExperimentRecordTest.cpp)
target_link_libraries(ExperimentRecordTest PRIVATE NeuroModelerExperimentContract)
set_target_properties(ExperimentRecordTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
foreach(group IN ITEMS RoundTrip Schema Addresses Timeline Replay Conditions Outcome)
    add_test(NAME ResearchPortal.Record${group} COMMAND ExperimentRecordTest "${group}")
    if(WIN32)
        set_tests_properties(ResearchPortal.Record${group} PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
endforeach()

add_executable(PilotDataReaderTests PilotDataReaderTests.cpp)
add_executable(PortalServerTest PortalServerTest.cpp)
foreach(tool IN ITEMS PilotDataReaderTests PortalServerTest)
    target_link_libraries(${tool} PRIVATE NeuroModelerPortalCore)
    set_target_properties(${tool} PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
endforeach()
add_dependencies(PilotDataReaderTests NeuroModelerPortalData)
add_test(NAME ResearchPortal.DataReader COMMAND PilotDataReaderTests
    "${CMAKE_BINARY_DIR}/portal/$<CONFIG>/data" "${CMAKE_SOURCE_DIR}/Docs/ResearchPortal/PilotData.json")
set(_portal_cases ResearchPortal.DataReader)
foreach(group IN ITEMS Resources Boundaries Lifecycle Timeout)
    add_test(NAME ResearchPortal.Server.${group} COMMAND PortalServerTest "${group}")
    list(APPEND _portal_cases ResearchPortal.Server.${group})
endforeach()
set_tests_properties(${_portal_cases} PROPERTIES TIMEOUT 20)
if(WIN32)
    set_tests_properties(${_portal_cases} PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
endif()

set(NMSDK_PORTAL_BROWSER_PYTHON "" CACHE FILEPATH "Optional Playwright Python for local portal acceptance tests")
if(NMSDK_PORTAL_BROWSER_PYTHON)
    foreach(browser IN ITEMS chromium firefox)
        add_test(NAME ResearchPortal.Browser.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_fig5.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Browser.${browser} PROPERTIES TIMEOUT 90)
    endforeach()
endif()
