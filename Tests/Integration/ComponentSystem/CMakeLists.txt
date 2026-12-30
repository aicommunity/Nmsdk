cmake_minimum_required(VERSION 3.16)

message(STATUS "ComponentSystem integration tests directory created")

add_executable(RdkFeedbackLinksTest
    FeedbackLinksTest.cpp
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp")
target_link_libraries(RdkFeedbackLinksTest PRIVATE rdk.static.qt)
target_include_directories(RdkFeedbackLinksTest PRIVATE
    "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include"
    "${CMAKE_SOURCE_DIR}/Rdk/Core")
set_target_properties(RdkFeedbackLinksTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
foreach(case_name IN ITEMS Pool Reconnect Errors PeerError)
    add_test(NAME Rdk.FeedbackLinks.${case_name} COMMAND RdkFeedbackLinksTest "${case_name}")
    set_tests_properties(Rdk.FeedbackLinks.${case_name} PROPERTIES TIMEOUT 30)
    if(WIN32)
        set_tests_properties(Rdk.FeedbackLinks.${case_name} PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
endforeach()
