if(CMAKE_CURRENT_SOURCE_DIR STREQUAL CMAKE_SOURCE_DIR AND NOT DEFINED stationary_scheduled)
 set(stationary_scheduled ON)
 function(stationary_target)
   add_executable(Figure5Stationary EXCLUDE_FROM_ALL
     "${CMAKE_SOURCE_DIR}/Scripts/Education/Comparison/fig5_stationary.cpp"
     "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include/RdkDummyLibraries.cpp")
   target_include_directories(Figure5Stationary PRIVATE "${CMAKE_SOURCE_DIR}/Rdk/Deploy/Include" "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core")
   target_compile_definitions(Figure5Stationary PRIVATE RDK_QT RDK_LIB_TYPE= RDK_CALL=)
   target_link_libraries(Figure5Stationary PRIVATE Nmsdk-PulseLib.qt Rdk-BasicLib.qt rdk.static.qt)
 endfunction()
 cmake_language(DEFER CALL stationary_target)
endif()
