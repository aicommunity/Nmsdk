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
