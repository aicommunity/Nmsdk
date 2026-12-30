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
