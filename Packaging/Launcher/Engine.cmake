if(NOT TARGET NeuroModelerLaunchEngine)
    add_library(NeuroModelerLaunchEngine STATIC
        "${CMAKE_CURRENT_LIST_DIR}/Launch.cpp"
        "${CMAKE_CURRENT_LIST_DIR}/Child.cpp"
        "${CMAKE_CURRENT_LIST_DIR}/LaunchCli.cpp")
    target_include_directories(NeuroModelerLaunchEngine PUBLIC "${CMAKE_CURRENT_LIST_DIR}")
    target_link_libraries(NeuroModelerLaunchEngine PUBLIC NeuroModelerInstallCore)
endif()
