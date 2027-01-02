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

add_executable(DesignerInitialSizeTest DesignerInitialSizeTest.cpp)
target_include_directories(DesignerInitialSizeTest PRIVATE "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt")
target_link_libraries(DesignerInitialSizeTest PRIVATE Nmsdk::Qt::Core)
set_target_properties(DesignerInitialSizeTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
add_test(NAME ResearchPortal.Designer.InitialSize COMMAND DesignerInitialSizeTest)
if(WIN32)
    set_tests_properties(ResearchPortal.Designer.InitialSize PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
endif()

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

foreach(name IN ITEMS Fig5PulseTrace Fig5Journal Fig5Schedule Fig5Compare)
    add_executable(${name}Test ${name}Test.cpp)
    target_link_libraries(${name}Test PRIVATE NeuroModelerExperimentContract)
    set_target_properties(${name}Test PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.${name} COMMAND ${name}Test)
    if(WIN32)
        set_tests_properties(ResearchPortal.${name} PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
endforeach()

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
find_package(Python3 3.10 QUIET COMPONENTS Interpreter)
find_program(NMSDK_PORTAL_NODE NAMES node)
if(NMSDK_PORTAL_NODE)
    execute_process(COMMAND "${NMSDK_PORTAL_NODE}" -p "process.versions.node"
        OUTPUT_VARIABLE _course_node_version OUTPUT_STRIP_TRAILING_WHITESPACE)
    if(_course_node_version VERSION_GREATER_EQUAL "22.7")
        add_test(NAME ResearchPortal.Course.Model COMMAND "${NMSDK_PORTAL_NODE}" --test
            "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/course.test.mjs")
        if(Python3_Interpreter_FOUND)
            add_test(NAME ResearchPortal.Course.DeveloperModel
                COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/test_course_developer.py"
                    --node "${NMSDK_PORTAL_NODE}")
        endif()
    endif()
endif()
foreach(group IN ITEMS Resources Boundaries Lifecycle Timeout Bridge IrisBridge)
    add_test(NAME ResearchPortal.Server.${group} COMMAND PortalServerTest "${group}")
    list(APPEND _portal_cases ResearchPortal.Server.${group})
endforeach()
set_tests_properties(${_portal_cases} PROPERTIES TIMEOUT 20)
set_tests_properties(ResearchPortal.Server.Bridge PROPERTIES TIMEOUT 30)
if(WIN32)
    set_tests_properties(${_portal_cases} PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
endif()

set(NMSDK_PORTAL_BROWSER_PYTHON "" CACHE FILEPATH "Optional Playwright Python for local portal acceptance tests")
if(NMSDK_PORTAL_BROWSER_PYTHON)
    foreach(browser IN ITEMS chromium firefox)
        add_test(NAME ResearchPortal.Guide.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_guide.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Guide.${browser} PROPERTIES TIMEOUT 150)
        add_test(NAME ResearchPortal.Components.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_components.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Components.${browser} PROPERTIES TIMEOUT 240)
        add_test(NAME ResearchPortal.Course.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_course.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Course.${browser} PROPERTIES TIMEOUT 180)
        add_test(NAME ResearchPortal.Course.Developer.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_course_developer.py"
                --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Course.Developer.${browser} PROPERTIES TIMEOUT 180)
        add_test(NAME ResearchPortal.Research.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_research.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Research.${browser} PROPERTIES TIMEOUT 180)
        add_test(NAME ResearchPortal.Browser.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_fig5.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Browser.${browser} PROPERTIES TIMEOUT 90)
        add_test(NAME ResearchPortal.Fig5.Signals.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_fig5_signals.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Fig5.Signals.${browser} PROPERTIES TIMEOUT 150)
        add_test(NAME ResearchPortal.Iris2022.Archive.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_iris.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        add_test(NAME ResearchPortal.Iris2022.Order.${browser}
            COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_iris_order.py"
                    --exe "$<TARGET_FILE:NeuroModelerPortal>" --browser "${browser}")
        set_tests_properties(ResearchPortal.Iris2022.Archive.${browser} ResearchPortal.Iris2022.Order.${browser}
                             PROPERTIES TIMEOUT 150)
    endforeach()
endif()

set(_portal_fig5 "${CMAKE_SOURCE_DIR}/Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5")

if(Python3_Interpreter_FOUND)
    add_test(NAME ResearchPortal.Guide.DesktopStart
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/test_gui_start.py")
    add_test(NAME ResearchPortal.Guide.ServiceStart
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/test_service_start.py")
    add_test(NAME ResearchPortal.PublishedAssets
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/portal_assets.py"
                --exe "$<TARGET_FILE:NeuroModelerPortal>")
    set_tests_properties(ResearchPortal.PublishedAssets PROPERTIES TIMEOUT 90)
    if(WIN32)
        set_tests_properties(ResearchPortal.PublishedAssets PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
    add_test(NAME ResearchPortal.Guide.Source
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/guide_bundle.py")
    add_test(NAME ResearchPortal.Guide.Console
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/console_help.py"
                --console "$<TARGET_FILE:NeuroModelerConsole>" --project "${_portal_fig5}"
                --help-root "${CMAKE_SOURCE_DIR}/Bin/Help")
    set_tests_properties(ResearchPortal.Guide.Console PROPERTIES TIMEOUT 180)
endif()

# The negative fixture links an independent copy of the console with the same
# descriptors but one fewer live registration. Never package either test binary.
if(NMSDK_PORTAL_NETWORK)
    add_executable(Fig5SegmentsTest EXCLUDE_FROM_ALL Fig5SegmentsTest.cpp)
    target_link_libraries(Fig5SegmentsTest PRIVATE NeuroModelerExperimentContract)
    set_target_properties(Fig5SegmentsTest PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.Network.Segments
        COMMAND Fig5SegmentsTest "${_portal_fig5}" "$<TARGET_FILE:NeuroModelerConsole>")

    set(_pulse_source "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/NPulseLibrary.cpp")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${_pulse_source}")
    file(READ "${_pulse_source}" _pulse)
    set(_prototype "cont=new NArticleNeuron;\n cont->SetName(\"ArticleNeuron\");\n cont->Default();\n UploadClass(\"NArticleNeuron\",cont);")
    string(REPLACE "${_prototype}" "" _partial "${_pulse}")
    if(_pulse STREQUAL _partial)
        message(FATAL_ERROR "Cannot build the test console without NArticleNeuron")
    endif()
    file(CONFIGURE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/PartialPulseLibrary.cpp" CONTENT "${_partial}" @ONLY)
    get_target_property(_console_sources NeuroModelerConsole SOURCES)
    # GENERATED is directory-scoped in older CMake projects. Attach the
    # producer to this test target too, including on an empty build tree.
    list(REMOVE_ITEM _console_sources "${CMAKE_BINARY_DIR}/generated/nmsdk_build_version/NmsdkBuildVersion.cpp")
    add_executable(PortalPartialConsole EXCLUDE_FROM_ALL
        "${CMAKE_CURRENT_BINARY_DIR}/PartialPulseLibrary.cpp" ${_console_sources})
    nmsdk_add_build_version(PortalPartialConsole)
    target_compile_definitions(PortalPartialConsole PRIVATE QT_DLL NMSDK_PORTAL_WORKER)
    target_include_directories(PortalPartialConsole PRIVATE
        "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core"
        "$<TARGET_PROPERTY:NeuroModelerConsole,INCLUDE_DIRECTORIES>")
    target_link_libraries(PortalPartialConsole PRIVATE "$<TARGET_PROPERTY:NeuroModelerConsole,LINK_LIBRARIES>")
    set_target_properties(PortalPartialConsole PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.Network.MissingClass
        COMMAND Fig5SegmentsTest "${_portal_fig5}" "$<TARGET_FILE:PortalPartialConsole>" --missing-article)
    if(WIN32)
        set_tests_properties(ResearchPortal.Network.Segments ResearchPortal.Network.MissingClass
            PROPERTIES ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerConsole>")
    endif()
endif()

add_executable(RunFilesTest RunFilesTest.cpp)
target_link_libraries(RunFilesTest PRIVATE NeuroModelerExperimentContract)
set_target_properties(RunFilesTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
foreach(group IN ITEMS Inputs Receipts Failures Stimulus Designer Interactive Replay)
    add_test(NAME ResearchPortal.RunFiles.${group} COMMAND RunFilesTest "${_portal_fig5}" "${group}")
    if(WIN32)
        set_tests_properties(ResearchPortal.RunFiles.${group} PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
endforeach()

add_executable(ApplicationFilesTest ApplicationFilesTest.cpp)
target_link_libraries(ApplicationFilesTest PRIVATE NeuroModelerExperimentContract)
set_target_properties(ApplicationFilesTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
add_test(NAME ResearchPortal.Application.Files COMMAND ApplicationFilesTest)
if(WIN32)
    set_tests_properties(ResearchPortal.Application.Files PROPERTIES
        ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
endif()

if(TARGET NeuroModelerConsole AND NOT NMSDK_EDUCATION_TEST AND NOT NMSDK_CONTROL_TEST)
    set(_direct_fig5 --console "$<TARGET_FILE:NeuroModelerConsole>" --project "${_portal_fig5}"
        --archive "$<TARGET_FILE_DIR:NeuroModelerPortal>/data/Fig5.dat")
    add_test(NAME ResearchPortal.Course.Console
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/course_console.py"
            ${_direct_fig5})
    set_tests_properties(ResearchPortal.Course.Console PROPERTIES TIMEOUT 180)
    if(NMSDK_PORTAL_BROWSER_PYTHON)
        foreach(browser IN ITEMS chromium firefox)
            add_test(NAME ResearchPortal.Course.Console.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_course_console.py"
                    --portal "$<TARGET_FILE:NeuroModelerPortal>" ${_direct_fig5} --browser "${browser}")
            set_tests_properties(ResearchPortal.Course.Console.${browser} PROPERTIES TIMEOUT 210)
        endforeach()
    endif()
    set(_dispatch_args --portal "$<TARGET_FILE:NeuroModelerPortal>"
        --console "$<TARGET_FILE:NeuroModelerConsole>"
        --dispatcher "$<TARGET_FILE:NeuroModelerDispatcher>" --project "${_portal_fig5}")
    if(NMSDK_PORTAL_NETWORK AND NMSDK_TEST_OPENSSL AND Python3_Interpreter_FOUND)
        set(_net_args ${_dispatch_args} --compute "$<TARGET_FILE:NeuroModelerCompute>"
            --partial "$<TARGET_FILE:PortalPartialConsole>" --openssl "${NMSDK_TEST_OPENSSL}")
        add_test(NAME ResearchPortal.Network.Selection
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_inspect.py"
                ${_net_args})
        set_tests_properties(ResearchPortal.Network.Selection PROPERTIES TIMEOUT 150)
        add_test(NAME ResearchPortal.Network.Shared
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_shared.py"
                ${_net_args})
        set_tests_properties(ResearchPortal.Network.Shared PROPERTIES TIMEOUT 180)
        add_test(NAME ResearchPortal.Network.Recovery
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_recovery.py"
                ${_net_args})
        set_tests_properties(ResearchPortal.Network.Recovery PROPERTIES TIMEOUT 240)
        if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND Python3_VERSION VERSION_GREATER_EQUAL "3.9")
            add_test(NAME ResearchPortal.Network.WorkerLoss
                COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_worker_loss.py"
                    ${_net_args})
            set_tests_properties(ResearchPortal.Network.WorkerLoss PROPERTIES TIMEOUT 240)
        endif()
        add_test(NAME ResearchPortal.Network.LostReply
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_disconnect.py"
                ${_net_args})
        set_tests_properties(ResearchPortal.Network.LostReply PROPERTIES TIMEOUT 120)
        if(NMSDK_PORTAL_BROWSER_PYTHON)
            add_test(NAME ResearchPortal.Network.Browsers
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_inspect.py" ${_net_args}
                    --browser chromium --browser firefox)
            set_tests_properties(ResearchPortal.Network.Browsers PROPERTIES TIMEOUT 240)
            add_test(NAME ResearchPortal.Network.SharedBrowsers
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_shared.py" ${_net_args}
                    --browser chromium --browser firefox)
            set_tests_properties(ResearchPortal.Network.SharedBrowsers PROPERTIES TIMEOUT 300)
            add_test(NAME ResearchPortal.Network.MissingReceiptBrowsers
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_worker_loss.py" ${_net_args}
                    --browser chromium --browser firefox)
            set_tests_properties(ResearchPortal.Network.MissingReceiptBrowsers PROPERTIES TIMEOUT 240)
            add_test(NAME ResearchPortal.Network.RecoveryBrowsers
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/network_recovery.py" ${_net_args}
                    --browser chromium --browser firefox)
            set_tests_properties(ResearchPortal.Network.RecoveryBrowsers PROPERTIES TIMEOUT 300)
        endif()
    endif()
    if(Python3_Interpreter_FOUND)
        add_test(NAME ResearchPortal.Dispatch
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/dispatch_integration.py"
                    ${_dispatch_args})
        set_tests_properties(ResearchPortal.Dispatch PROPERTIES TIMEOUT 150)
        add_test(NAME ResearchPortal.Iris2022.Protocol
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/iris_protocol.py")
        add_test(NAME ResearchPortal.Iris2022.Http
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/iris_http.py"
                    ${_dispatch_args})
        add_test(NAME ResearchPortal.Iris2022.Readback
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/iris_readback.py"
                    ${_dispatch_args})
        add_test(NAME ResearchPortal.Iris2022.Recovery
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/iris_recovery.py"
                    ${_dispatch_args})
        set_tests_properties(ResearchPortal.Iris2022.Http ResearchPortal.Iris2022.Readback
            ResearchPortal.Iris2022.Recovery PROPERTIES TIMEOUT 120)
        add_test(NAME ResearchPortal.Schedule.Delivery
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/schedule_delivery.py"
                    ${_dispatch_args})
        set_tests_properties(ResearchPortal.Schedule.Delivery PROPERTIES TIMEOUT 180)
        set(_replay_args ${_dispatch_args})
        if(TARGET NeuroModeler)
            list(APPEND _replay_args --gui "$<TARGET_FILE:NeuroModeler>")
        endif()
        add_test(NAME ResearchPortal.Queue.Replay.Http
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/queue_replay.py"
                    ${_replay_args})
        set_tests_properties(ResearchPortal.Queue.Replay.Http PROPERTIES TIMEOUT 360)
        if(WIN32)
            add_test(NAME ResearchPortal.Schedule.WindowsLock
                COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/windows_control.py"
                        ${_dispatch_args})
            set_tests_properties(ResearchPortal.Schedule.WindowsLock PROPERTIES TIMEOUT 90)
        endif()
    endif()
    if(NMSDK_PORTAL_BROWSER_PYTHON)
        foreach(browser IN ITEMS chromium firefox)
            add_test(NAME ResearchPortal.Schedule.Delay.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                        "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/schedule_delay.py"
                        ${_dispatch_args} --browser "${browser}")
            set_tests_properties(ResearchPortal.Schedule.Delay.${browser} PROPERTIES TIMEOUT 150)
            add_test(NAME ResearchPortal.DispatchBrowser.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                        "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_dispatch.py"
                        ${_dispatch_args} --browser "${browser}")
            set_tests_properties(ResearchPortal.DispatchBrowser.${browser} PROPERTIES TIMEOUT 150)
            add_test(NAME ResearchPortal.Fig5.Practice.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                        "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_fig5_practice.py"
                        ${_dispatch_args} --browser "${browser}")
            set_tests_properties(ResearchPortal.Fig5.Practice.${browser} PROPERTIES TIMEOUT 210)
            add_test(NAME ResearchPortal.Iris2022.Run.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                        "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_iris_run.py"
                        ${_dispatch_args} --browser "${browser}")
            set_tests_properties(ResearchPortal.Iris2022.Run.${browser} PROPERTIES TIMEOUT 180)
            add_test(NAME ResearchPortal.Queue.Replay.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                        "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/queue_replay_browser.py"
                        ${_dispatch_args} --browser "${browser}")
            set_tests_properties(ResearchPortal.Queue.Replay.${browser} PROPERTIES TIMEOUT 240)
        endforeach()
    endif()
endif()

add_executable(NativeQueueTest NativeQueueTest.cpp
    "${CMAKE_SOURCE_DIR}/App/ResearchPortal/RunQueue.cpp"
    "${CMAKE_SOURCE_DIR}/App/ResearchPortal/DesktopDirectory.cpp")
target_link_libraries(NativeQueueTest PRIVATE NeuroModelerDesktop NeuroModelerPortalCore)
set_target_properties(NativeQueueTest PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
add_test(NAME ResearchPortal.Native.Protocol COMMAND NativeQueueTest "${_portal_fig5}")
set_tests_properties(ResearchPortal.Native.Protocol PROPERTIES TIMEOUT 60)
if(WIN32)
    set_tests_properties(ResearchPortal.Native.Protocol PROPERTIES
        ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerPortal>")
endif()

add_executable(DesktopDirectoryTest DesktopDirectoryTest.cpp
    "${CMAKE_SOURCE_DIR}/App/ResearchPortal/DesktopDirectory.cpp")
target_link_libraries(DesktopDirectoryTest PRIVATE NeuroModelerDesktop NeuroModelerPortalCore)
set_target_properties(DesktopDirectoryTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
foreach(group IN ITEMS Schema Lifecycle Opening Lab LabControl)
    add_test(NAME ResearchPortal.Desktop.${group} COMMAND DesktopDirectoryTest "${group}")
    set_tests_properties(ResearchPortal.Desktop.${group} PROPERTIES TIMEOUT 45)
    if(WIN32)
        set_tests_properties(ResearchPortal.Desktop.${group} PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>")
    endif()
endforeach()

if(TARGET NeuroModeler AND TEST ResearchPortal.Dispatch)
    add_test(NAME ResearchPortal.Desktop.Instances
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/desktop_integration.py"
                ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>")
    add_test(NAME ResearchPortal.Designer.Instances
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/designer_integration.py"
                ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>")
    add_test(NAME ResearchPortal.Save.Http
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/save_designer.py"
                ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>")
    add_test(NAME ResearchPortal.Background.Http
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/background_designer.py"
                ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>")
    set(_opening_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/open_designer.py" ${_dispatch_args}
        --gui "$<TARGET_FILE:NeuroModeler>")
    add_test(NAME ResearchPortal.Open.Http COMMAND "${Python3_EXECUTABLE}" ${_opening_args})
    set(_desktop_tests ResearchPortal.Open.Http ResearchPortal.Desktop.Instances ResearchPortal.Designer.Instances
                       ResearchPortal.Save.Http ResearchPortal.Background.Http)
    if(NMSDK_PORTAL_BROWSER_PYTHON)
        foreach(browser IN ITEMS chromium firefox)
            add_test(NAME ResearchPortal.Desktop.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/desktop_integration.py"
                        ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}")
            add_test(NAME ResearchPortal.Designer.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/designer_integration.py"
                        ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}")
            add_test(NAME ResearchPortal.Save.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/save_designer.py"
                        ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}")
            add_test(NAME ResearchPortal.Background.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/background_designer.py"
                        ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}")
            add_test(NAME ResearchPortal.Open.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_opening_args} --browser "${browser}")
            list(APPEND _desktop_tests ResearchPortal.Open.${browser} ResearchPortal.Desktop.${browser} ResearchPortal.Designer.${browser}
                 ResearchPortal.Save.${browser} ResearchPortal.Background.${browser})
        endforeach()
    endif()
    set_tests_properties(${_desktop_tests} PROPERTIES TIMEOUT 210)
    if(WIN32)
        set_tests_properties(${_desktop_tests} PROPERTIES ENVIRONMENT
            "QT_QPA_PLATFORM_PLUGIN_PATH=$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms")
    endif()
endif()

# This fixture relinks only the test entry point, using the configured
# compiler and the already built Designer objects. It is never installed.
option(NMSDK_PORTAL_LIVE_QT_TESTS "Run the native Qt editor and the portal client in one session" OFF)
option(NMSDK_PORTAL_IRIS_FULL_TESTS "Run and retain complete GUI and browser Iris2022 calculations" OFF)
if(NMSDK_PORTAL_IRIS_FULL_TESTS AND (NOT NMSDK_PORTAL_LIVE_QT_TESTS OR NOT NMSDK_PORTAL_BROWSER_PYTHON))
    message(FATAL_ERROR "Full Iris2022 tests need NMSDK_PORTAL_LIVE_QT_TESTS and NMSDK_PORTAL_BROWSER_PYTHON")
endif()
if(NMSDK_PORTAL_LIVE_QT_TESTS)
    if(NOT TARGET NeuroModeler OR NOT TEST ResearchPortal.Dispatch)
        message(FATAL_ERROR "Live Qt tests need the Designer, console and Python 3.10+")
    endif()
    if(NOT ((WIN32 AND MSVC AND CMAKE_GENERATOR STREQUAL "Ninja") OR
            (CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_GENERATOR STREQUAL "Unix Makefiles")))
        message(FATAL_ERROR "The Qt test driver uses MSVC Ninja on Windows or Unix Makefiles on Linux")
    endif()
    include("${CMAKE_CURRENT_LIST_DIR}/DesignerPractice.cmake")
    include("${CMAKE_CURRENT_LIST_DIR}/DiagramFit.cmake")
    add_executable(IrisPracticeTest IrisPracticeTest.cpp)
    target_compile_features(IrisPracticeTest PRIVATE cxx_std_17)
    target_link_libraries(IrisPracticeTest PRIVATE Nmsdk::Qt::Widgets Nmsdk::Qt::Test)
    set_target_properties(IrisPracticeTest PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.Course.IrisTable COMMAND IrisPracticeTest
        "${CMAKE_SOURCE_DIR}/Bin/Configs/StructuralTraining/Catalog/catalog.json")
    set_tests_properties(ResearchPortal.Course.IrisTable PROPERTIES TIMEOUT 60)
    if(WIN32)
        set_tests_properties(ResearchPortal.Course.IrisTable PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=set:$ENV{SystemRoot}/Fonts")
    endif()
    set(_guide_qt "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt")
    set(_guide_app "${CMAKE_SOURCE_DIR}/App/NeuroModeler")
    add_executable(SharedHelpTest SharedHelpTest.cpp
        "${_guide_app}/ScenarioLauncher.cpp" "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
        "${_guide_qt}/UiDensity.cpp" "${_guide_qt}/UStyleManager.cpp" "${_guide_qt}/UStyleManager.h"
        "${_guide_qt}/UHelpWindow.cpp" "${_guide_qt}/UHelpWindow.h"
        "${_guide_qt}/ExperimentCatalog/ExperimentCatalog.cpp" "${_guide_qt}/ExperimentCatalog/ExperimentComparison.cpp")
    target_include_directories(SharedHelpTest PRIVATE "${_guide_app}" "$<TARGET_PROPERTY:NeuroModeler,INCLUDE_DIRECTORIES>")
    target_compile_definitions(SharedHelpTest PRIVATE "$<TARGET_PROPERTY:NeuroModeler,COMPILE_DEFINITIONS>")
    if(NMSDK_DEVELOPER_EXAMPLE)
        nmsdk_enable_course_source(SharedHelpTest)
    endif()
    target_compile_options(SharedHelpTest PRIVATE "$<TARGET_PROPERTY:NeuroModeler,COMPILE_OPTIONS>")
    target_link_libraries(SharedHelpTest PRIVATE "$<TARGET_PROPERTY:NeuroModeler,LINK_LIBRARIES>")
    set_target_properties(SharedHelpTest PROPERTIES AUTOMOC ON
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.Guide.Shared COMMAND SharedHelpTest "${CMAKE_SOURCE_DIR}/Bin/Help")
    set_tests_properties(ResearchPortal.Guide.Shared PROPERTIES TIMEOUT 120)
    if(WIN32)
        set_tests_properties(ResearchPortal.Guide.Shared PROPERTIES ENVIRONMENT
            "QT_QPA_PLATFORM_PLUGIN_PATH=$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=$ENV{SystemRoot}/Fonts")
    endif()

    add_test(NAME ResearchPortal.Diagram.Build
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
            "${CMAKE_BINARY_DIR}" --diagram --tag Live01)
    set_tests_properties(ResearchPortal.Diagram.Build PROPERTIES
        FIXTURES_SETUP DiagramHelp RUN_SERIAL TRUE TIMEOUT 300)
    add_test(NAME ResearchPortal.Guide.Diagram
        COMMAND "${CMAKE_BINARY_DIR}/runtime/Release/ProxyHelpTestLive01${CMAKE_EXECUTABLE_SUFFIX}" "${CMAKE_SOURCE_DIR}/Bin/Help")
    set_tests_properties(ResearchPortal.Guide.Diagram PROPERTIES FIXTURES_REQUIRED DiagramHelp TIMEOUT 120)
    if(WIN32)
        set_tests_properties(ResearchPortal.Guide.Diagram PROPERTIES ENVIRONMENT
            "QT_QPA_PLATFORM_PLUGIN_PATH=$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=$ENV{SystemRoot}/Fonts")
    endif()

    add_test(NAME ResearchPortal.Tools.Build
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
            "${CMAKE_BINARY_DIR}" --tools-help --tag Live01)
    set_tests_properties(ResearchPortal.Tools.Build PROPERTIES
        FIXTURES_SETUP ToolsHelp RUN_SERIAL TRUE TIMEOUT 300)
    add_test(NAME ResearchPortal.Guide.Tools
        COMMAND "${CMAKE_BINARY_DIR}/runtime/Release/ToolsHelpTestLive01${CMAKE_EXECUTABLE_SUFFIX}" "${CMAKE_SOURCE_DIR}/Bin/Help")
    set_tests_properties(ResearchPortal.Guide.Tools PROPERTIES FIXTURES_REQUIRED ToolsHelp TIMEOUT 120)
    if(WIN32)
        set_tests_properties(ResearchPortal.Guide.Tools PROPERTIES ENVIRONMENT
            "QT_QPA_PLATFORM_PLUGIN_PATH=$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=$ENV{SystemRoot}/Fonts")
    endif()

    # Relink the production Qt objects with a single test entry point, as in ToolsHelpTest.
    set(_other_tools_probe -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
        "${CMAKE_BINARY_DIR}" --other-tools-help --tag Live01)
    add_custom_target(OtherToolsHelpTest
        COMMAND "${Python3_EXECUTABLE}" ${_other_tools_probe}
        DEPENDS NeuroModeler VERBATIM)
    add_test(NAME ResearchPortal.OtherTools.Build
        COMMAND "${Python3_EXECUTABLE}" ${_other_tools_probe})
    set_tests_properties(ResearchPortal.OtherTools.Build PROPERTIES
        FIXTURES_SETUP OtherToolsHelp RUN_SERIAL TRUE TIMEOUT 300)
    add_test(NAME ResearchPortal.Guide.OtherTools
        COMMAND "${CMAKE_BINARY_DIR}/runtime/Release/OtherToolsHelpTestLive01${CMAKE_EXECUTABLE_SUFFIX}" "${CMAKE_SOURCE_DIR}/Bin/Help")
    set_tests_properties(ResearchPortal.Guide.OtherTools PROPERTIES FIXTURES_REQUIRED OtherToolsHelp TIMEOUT 120)
    if(WIN32)
        set_tests_properties(ResearchPortal.Guide.OtherTools PROPERTIES ENVIRONMENT
            "QT_QPA_PLATFORM_PLUGIN_PATH=$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms;QT_QPA_FONTDIR=$ENV{SystemRoot}/Fonts")
    endif()

    set(_live_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/live_designer.py" ${_dispatch_args}
        --gui "$<TARGET_FILE:NeuroModeler>"
        --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
    add_test(NAME ResearchPortal.Live.Build
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
            "${CMAKE_BINARY_DIR}" --layout --tag Live01)
    set_tests_properties(ResearchPortal.Live.Build PROPERTIES
        FIXTURES_SETUP LiveDesigner RUN_SERIAL TRUE TIMEOUT 300)
    # Exercise the Qt text reader used when WebEngine is absent. No project gets opened.
    add_executable(ProjectTextsTest ProjectTextsTest.cpp
        "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMarkdownViewerWidget.cpp"
        "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UMarkdownViewerWidget.h")
    target_include_directories(ProjectTextsTest PRIVATE "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt")
    target_link_libraries(ProjectTextsTest PRIVATE Nmsdk::Qt::Widgets)
    set_target_properties(ProjectTextsTest PROPERTIES AUTOMOC ON
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.Guide.ProjectTexts
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/test_inventory_reach.py"
            --viewer "$<TARGET_FILE:ProjectTextsTest>")
    set_tests_properties(ResearchPortal.Guide.ProjectTexts PROPERTIES TIMEOUT 150)
    if(WIN32)
        set_tests_properties(ResearchPortal.Guide.ProjectTexts PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms")
    endif()

    set(_startup_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/startup_help.py"
        --gui "$<TARGET_FILE:NeuroModeler>" --portal "$<TARGET_FILE:NeuroModelerPortal>"
        --dispatcher "$<TARGET_FILE:NeuroModelerDispatcher>")
    if(TARGET NeuroModelerCompute)
        list(APPEND _startup_args --compute "$<TARGET_FILE:NeuroModelerCompute>")
    endif()
    add_test(NAME ResearchPortal.Guide.Startup COMMAND "${Python3_EXECUTABLE}" ${_startup_args})
    set_tests_properties(ResearchPortal.Guide.Startup PROPERTIES TIMEOUT 300)
    if(WIN32)
        set_tests_properties(ResearchPortal.Guide.Startup PROPERTIES ENVIRONMENT_MODIFICATION
            "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms")
    endif()
    add_test(NAME ResearchPortal.Guide.Designer
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/run_help.py"
                --gui "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
                --project "${_portal_fig5}" --manual "${CMAKE_SOURCE_DIR}/Bin/Help"
                --topics "${CMAKE_SOURCE_DIR}/Tests/Integration/GUI/RunHelpTopics.json")
    add_test(NAME ResearchPortal.Guide.DesignActions
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/run_help.py"
                --gui "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
                --project "${_portal_fig5}" --manual "${CMAKE_SOURCE_DIR}/Bin/Help" --design-actions
                --topics "${CMAKE_SOURCE_DIR}/Tests/Integration/GUI/DesignHelpTopics.json")
    add_test(NAME ResearchPortal.Guide.ComponentActions
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/run_help.py"
                --gui "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
                --project "${_portal_fig5}" --manual "${CMAKE_SOURCE_DIR}/Bin/Help" --component-actions
                --topics "${CMAKE_SOURCE_DIR}/Tests/Integration/GUI/ComponentHelpTopics.json")
    add_test(NAME ResearchPortal.Guide.WindowActions
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/run_help.py"
                --gui "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
                --project "${_portal_fig5}" --manual "${CMAKE_SOURCE_DIR}/Bin/Help" --window-actions
                --topics "${CMAKE_SOURCE_DIR}/Tests/Integration/GUI/WindowHelpTopics.json")
    set_tests_properties(ResearchPortal.Guide.Designer ResearchPortal.Guide.DesignActions ResearchPortal.Guide.WindowActions
                         ResearchPortal.Guide.ComponentActions
                         PROPERTIES FIXTURES_REQUIRED LiveDesigner TIMEOUT 150)
    add_test(NAME ResearchPortal.Live.Http COMMAND "${Python3_EXECUTABLE}" ${_live_args})
    set(_native_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/native_queue.py" ${_dispatch_args}
        --gui "$<TARGET_FILE:NeuroModeler>"
        --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
    add_test(NAME ResearchPortal.Native.Http COMMAND "${Python3_EXECUTABLE}" ${_native_args})
    add_test(NAME ResearchPortal.Native.Replay.Http
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/native_replay.py"
            ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
    set_tests_properties(ResearchPortal.Native.Replay.Http PROPERTIES FIXTURES_REQUIRED LiveDesigner TIMEOUT 300)
    if(NMSDK_PORTAL_BROWSER_PYTHON)
        foreach(_sheet IN ITEMS F G)
            if(_sheet STREQUAL "F")
                set(_transfer_browser chromium)
            else()
                set(_transfer_browser firefox)
            endif()
            add_test(NAME ResearchPortal.Transfer.${_sheet}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/transfer_rehearsal.py" ${_dispatch_args}
                    --sheet "${_sheet}" --browser "${_transfer_browser}"
                    --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
            set_tests_properties(ResearchPortal.Transfer.${_sheet} PROPERTIES
                FIXTURES_REQUIRED LiveDesigner TIMEOUT 240 RUN_SERIAL TRUE)
        endforeach()
    endif()
    set(_application_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/application_run.py" ${_dispatch_args}
        --gui "$<TARGET_FILE:NeuroModeler>"
        --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
    add_test(NAME ResearchPortal.Application.Http COMMAND "${Python3_EXECUTABLE}" ${_application_args})
    add_test(NAME ResearchPortal.Lab.Build
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
            "${CMAKE_BINARY_DIR}" --lab --tag Live01)
    set_tests_properties(ResearchPortal.Lab.Build PROPERTIES
        FIXTURES_SETUP LabSession RUN_SERIAL TRUE TIMEOUT 360)
    set(_lab_runtime ${_dispatch_args}
        --gui "$<TARGET_FILE:NeuroModeler>"
        --driver "${CMAKE_BINARY_DIR}/runtime/Release/NeuronLabProbeLive01${CMAKE_EXECUTABLE_SUFFIX}")
    set(_lab_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/lab_session.py" ${_lab_runtime})
    set(_lab_control_args -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/lab_control.py" ${_lab_runtime})
    add_test(NAME ResearchPortal.Lab.Http COMMAND "${Python3_EXECUTABLE}" ${_lab_args})
    add_test(NAME ResearchPortal.LabControl.Http COMMAND "${Python3_EXECUTABLE}" ${_lab_control_args})
    add_test(NAME ResearchPortal.LabExit.Http
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/lab_exit.py" ${_lab_runtime})
    add_test(NAME ResearchPortal.Guide.NeuronLab
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/lab_help.py"
                --gui "$<TARGET_FILE:NeuroModeler>" --console "$<TARGET_FILE:NeuroModelerConsole>"
                --driver "${CMAKE_BINARY_DIR}/runtime/Release/NeuronLabProbeLive01${CMAKE_EXECUTABLE_SUFFIX}"
                --project "${_portal_fig5}" --manual "${CMAKE_SOURCE_DIR}/Bin/Help")
    set(_lab_tests ResearchPortal.Lab.Http ResearchPortal.LabControl.Http ResearchPortal.LabExit.Http
        ResearchPortal.Guide.NeuronLab)
    set(_practice_lab --gui "$<TARGET_FILE:NeuroModeler>" --console "$<TARGET_FILE:NeuroModelerConsole>"
        --driver "${CMAKE_BINARY_DIR}/runtime/Release/NeuronLabProbeLive01${CMAKE_EXECUTABLE_SUFFIX}" --project "${_portal_fig5}")
    foreach(case IN ITEMS course series)
        add_test(NAME ResearchPortal.Course.Lab.${case} COMMAND "${Python3_EXECUTABLE}" -B
            "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/native_${case}.py" ${_practice_lab})
        list(APPEND _lab_tests ResearchPortal.Course.Lab.${case})
    endforeach()
    add_test(NAME ResearchPortal.Fig5.Pilot
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/fig5_pilot.py"
            ${_lab_runtime} --archive "$<TARGET_FILE_DIR:NeuroModelerPortal>/data/Fig5.dat")
    list(APPEND _lab_tests ResearchPortal.Fig5.Pilot)
    add_test(NAME ResearchPortal.Application.Interactive.Http
        COMMAND "${Python3_EXECUTABLE}" ${_application_args} --schedule)
    add_test(NAME ResearchPortal.Application.Replay.Http
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/application_replay.py"
            ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
    set(_application_tests ResearchPortal.Application.Http ResearchPortal.Application.Interactive.Http
        ResearchPortal.Application.Replay.Http)
    add_test(NAME ResearchPortal.Designer.Steps
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/designer_steps.py"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
            --project "${_portal_fig5}" --archive "$<TARGET_FILE_DIR:NeuroModelerPortal>/data/Fig5.dat")
    add_test(NAME ResearchPortal.Schedule.Http COMMAND "${Python3_EXECUTABLE}" ${_native_args} --schedule)
    set(_live_tests ResearchPortal.Live.Http ResearchPortal.Native.Http ResearchPortal.Designer.Steps
        ResearchPortal.Schedule.Http)
    add_test(NAME ResearchPortal.Designer.Reopen
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/reopen_designer.py"
            ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}")
    add_test(NAME ResearchPortal.Designer.Documents
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/project_documents.py"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
            --project "${_portal_fig5}")
    list(APPEND _live_tests ResearchPortal.Designer.Reopen ResearchPortal.Designer.Documents)
    add_test(NAME ResearchPortal.Training.Exit
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/training_exit.py"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
            --project "${_portal_fig5}" --iris "${CMAKE_SOURCE_DIR}/Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022")
    list(APPEND _live_tests ResearchPortal.Training.Exit)
    if(NMSDK_PORTAL_BROWSER_PYTHON)
        foreach(browser IN ITEMS chromium firefox)
            add_test(NAME ResearchPortal.Live.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_live_args} --browser "${browser}")
            foreach(practice IN ITEMS Lab Series)
                set(_series_flag)
                if(practice STREQUAL "Series")
                    set(_series_flag --series)
                endif()
                add_test(NAME ResearchPortal.Course.Import${practice}.${browser}
                    COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                        "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/native_import.py"
                        ${_lab_runtime} --browser "${browser}" ${_series_flag})
                list(APPEND _lab_tests ResearchPortal.Course.Import${practice}.${browser})
            endforeach()
            add_test(NAME ResearchPortal.Course.Actions.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/browser_course_actions.py"
                    ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>"
                    --driver "${CMAKE_BINARY_DIR}/runtime/Release/GuiLayoutAuditLive01${CMAKE_EXECUTABLE_SUFFIX}"
                    --browser "${browser}")
            list(APPEND _live_tests ResearchPortal.Course.Actions.${browser})
            add_test(NAME ResearchPortal.Native.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_native_args} --browser "${browser}")
            add_test(NAME ResearchPortal.Schedule.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_native_args} --schedule --browser "${browser}")
            list(APPEND _live_tests ResearchPortal.Schedule.${browser})
            add_test(NAME ResearchPortal.Application.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_application_args} --browser "${browser}")
            add_test(NAME ResearchPortal.Lab.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_lab_args} --browser "${browser}")
            add_test(NAME ResearchPortal.LabControl.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_lab_control_args} --browser ${browser})
            list(APPEND _lab_tests ResearchPortal.Lab.${browser} ResearchPortal.LabControl.${browser})
            add_test(NAME ResearchPortal.Application.Interactive.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" ${_application_args} --schedule --browser "${browser}")
            add_test(NAME ResearchPortal.Application.Replay.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/application_replay_browser.py"
                    ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}")
            add_test(NAME ResearchPortal.Application.Return.${browser}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B
                    "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/application_replay_browser.py"
                    ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}" --missed-final)
            list(APPEND _application_tests ResearchPortal.Application.${browser}
                 ResearchPortal.Application.Interactive.${browser} ResearchPortal.Application.Replay.${browser}
                 ResearchPortal.Application.Return.${browser})
            list(APPEND _live_tests ResearchPortal.Live.${browser} ResearchPortal.Native.${browser})
        endforeach()
    endif()
    set_tests_properties(${_live_tests} PROPERTIES FIXTURES_REQUIRED LiveDesigner TIMEOUT 210)
    set_tests_properties(${_application_tests} PROPERTIES FIXTURES_REQUIRED LiveDesigner TIMEOUT 360)
    # Eight complete experiments and a ninth cancelled during execution.
    set_tests_properties(ResearchPortal.Application.Replay.Http PROPERTIES TIMEOUT 600)
    set_tests_properties(${_lab_tests} PROPERTIES FIXTURES_REQUIRED LabSession TIMEOUT 360)
    set_tests_properties(ResearchPortal.Fig5.Pilot PROPERTIES TIMEOUT 630)
    add_test(NAME ResearchPortal.Training.Build
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/probe.py"
            "${CMAKE_BINARY_DIR}" --scenarios --tag Live01)
    set_tests_properties(ResearchPortal.Training.Build PROPERTIES
        FIXTURES_SETUP TrainingSession RUN_SERIAL TRUE TIMEOUT 360)
    add_test(NAME ResearchPortal.Training.Archive
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/training_archive.py"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/ScenarioProbeLive01${CMAKE_EXECUTABLE_SUFFIX}"
            --project "${CMAKE_SOURCE_DIR}/Bin/Configs/StructuralTraining/Learner")
    add_test(NAME ResearchPortal.Guide.Training
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/training_help.py"
            --driver "${CMAKE_BINARY_DIR}/runtime/Release/ScenarioProbeLive01${CMAKE_EXECUTABLE_SUFFIX}"
            --project "${CMAKE_SOURCE_DIR}/Bin/Configs/StructuralTraining/Learner"
            --manual "${CMAKE_SOURCE_DIR}/Bin/Help")
    set_tests_properties(ResearchPortal.Training.Archive ResearchPortal.Guide.Training
        PROPERTIES FIXTURES_REQUIRED TrainingSession TIMEOUT 210)
    if(NMSDK_PORTAL_IRIS_FULL_TESTS)
        foreach(browser IN ITEMS chromium firefox)
            set(_iris_practice ResearchPortal.Course.IrisStage.${browser})
            add_test(NAME ${_iris_practice}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/native_training_import.py"
                    ${_dispatch_args} --gui "$<TARGET_FILE:NeuroModeler>" --browser "${browser}"
                    --driver "${CMAKE_BINARY_DIR}/runtime/Release/ScenarioProbeLive01${CMAKE_EXECUTABLE_SUFFIX}"
                    --evidence-dir "${CMAKE_BINARY_DIR}/iris-evidence")
            set_tests_properties(${_iris_practice} PROPERTIES FIXTURES_REQUIRED TrainingSession
                TIMEOUT 23000 RUN_SERIAL TRUE LABELS "Iris2022;Long")
            list(APPEND _live_tests ${_iris_practice})
            set(_iris_test ResearchPortal.Iris2022.Full.${browser})
            add_test(NAME ${_iris_test}
                COMMAND "${NMSDK_PORTAL_BROWSER_PYTHON}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/iris_pilot.py"
                    run ${_dispatch_args} --browser "${browser}"
                    --driver "${CMAKE_BINARY_DIR}/runtime/Release/ScenarioProbeLive01${CMAKE_EXECUTABLE_SUFFIX}"
                    --out "${CMAKE_BINARY_DIR}/iris-evidence")
            set_tests_properties(${_iris_test} PROPERTIES FIXTURES_REQUIRED TrainingSession
                TIMEOUT 45000 RUN_SERIAL TRUE LABELS "Iris2022;Long")
            list(APPEND _live_tests ${_iris_test})
        endforeach()
    endif()
    list(APPEND _live_tests ${_application_tests} ${_lab_tests} ResearchPortal.Training.Archive ResearchPortal.Guide.Training)
    if(WIN32)
        set_tests_properties(${_live_tests} PROPERTIES ENVIRONMENT
            "QT_QPA_PLATFORM_PLUGIN_PATH=$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms")
    endif()
endif()

add_executable(ScenarioPresenceTest ScenarioPresenceTest.cpp
    "${CMAKE_SOURCE_DIR}/App/NeuroModeler/ScenarioLauncher.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UStyleManager.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt/UStyleManager.h")
target_include_directories(ScenarioPresenceTest PRIVATE
    "${CMAKE_SOURCE_DIR}/App/NeuroModeler" "${CMAKE_SOURCE_DIR}/Rdk/GUI/Qt")
target_compile_definitions(ScenarioPresenceTest PRIVATE NMSDK_GUI_PRESENCE)
target_compile_features(ScenarioPresenceTest PRIVATE cxx_std_17)
target_link_libraries(ScenarioPresenceTest PRIVATE Nmsdk::Qt::Widgets)
set_target_properties(ScenarioPresenceTest PROPERTIES AUTOMOC ON
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
add_test(NAME ResearchPortal.Desktop.Windows COMMAND ScenarioPresenceTest)
set_tests_properties(ResearchPortal.Desktop.Windows PROPERTIES TIMEOUT 30 ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
if(WIN32)
    set_tests_properties(ResearchPortal.Desktop.Windows PROPERTIES ENVIRONMENT_MODIFICATION
        "PATH=path_list_prepend:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>;QT_QPA_PLATFORM_PLUGIN_PATH=set:$<TARGET_FILE_DIR:Qt${QT_VERSION_MAJOR}::Core>/../plugins/platforms")
endif()

# Exercise the same RDK and component registrations as the installed console.
add_executable(ProjectCopyTest ProjectCopyTest.cpp
    "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UEngineControl.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UServerTransportTcp.cpp"
    "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UProjectDeployer.cpp")
target_include_directories(ProjectCopyTest PRIVATE
    "$<TARGET_PROPERTY:NeuroModelerConsole,INCLUDE_DIRECTORIES>")
target_link_libraries(ProjectCopyTest PRIVATE
    "$<TARGET_PROPERTY:NeuroModelerConsole,LINK_LIBRARIES>")
set_target_properties(ProjectCopyTest PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
foreach(group IN ITEMS Copy Refusals Reopen)
    add_test(NAME ResearchPortal.Project.${group} COMMAND ProjectCopyTest "${_portal_fig5}" "${group}")
    set_tests_properties(ResearchPortal.Project.${group} PROPERTIES TIMEOUT 90)
    if(WIN32)
        set_tests_properties(ResearchPortal.Project.${group} PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerConsole>")
    endif()
endforeach()

# Verify the in-process model against the RDK and component set of this build.
foreach(name IN ITEMS CanonicalFig5 Fig5NativePulse)
    add_executable(${name}Test ${name}Test.cpp
        "${CMAKE_SOURCE_DIR}/Libraries/Libraries.cpp"
        "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UEngineControl.cpp"
        "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UServerTransportTcp.cpp"
        "${CMAKE_SOURCE_DIR}/Rdk/Core/Application/UProjectDeployer.cpp")
    target_include_directories(${name}Test PRIVATE
        "$<TARGET_PROPERTY:NeuroModelerConsole,INCLUDE_DIRECTORIES>")
    target_link_libraries(${name}Test PRIVATE
        "$<TARGET_PROPERTY:NeuroModelerConsole,LINK_LIBRARIES>")
    set_target_properties(${name}Test PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/portal-tools/$<CONFIG>")
    add_test(NAME ResearchPortal.Project.${name} COMMAND ${name}Test "${_portal_fig5}")
    set_tests_properties(ResearchPortal.Project.${name} PROPERTIES TIMEOUT 90)
    if(WIN32)
        set_tests_properties(ResearchPortal.Project.${name} PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerConsole>")
    endif()
endforeach()

if(Python3_Interpreter_FOUND)
    add_test(NAME ResearchPortal.Worker.Interactive
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/worker_interactive.py"
        --worker "$<TARGET_FILE:NeuroModelerConsole>" --project "${_portal_fig5}")
    add_test(NAME ResearchPortal.Worker.Replay
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/worker_replay.py"
        --console "$<TARGET_FILE:NeuroModelerConsole>" --project "${_portal_fig5}")
    add_test(NAME ResearchPortal.Worker.ReplayControl
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/worker_replay_control.py"
        --console "$<TARGET_FILE:NeuroModelerConsole>" --project "${_portal_fig5}")
    set_tests_properties(ResearchPortal.Worker.Interactive ResearchPortal.Worker.Replay
        ResearchPortal.Worker.ReplayControl PROPERTIES TIMEOUT 180)
    add_test(NAME ResearchPortal.Project.Disk
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/disk_integration.py"
        --worker "$<TARGET_FILE:ProjectCopyTest>" --project "${_portal_fig5}")
    add_test(NAME ResearchPortal.Project.References
        COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/relative_project.py"
        --console "$<TARGET_FILE:NeuroModelerConsole>" --project "${_portal_fig5}")
    set_tests_properties(ResearchPortal.Project.Disk ResearchPortal.Project.References PROPERTIES TIMEOUT 240)
    if(WIN32)
        set_tests_properties(ResearchPortal.Project.Disk PROPERTIES
            ENVIRONMENT_MODIFICATION "PATH=path_list_prepend:$<TARGET_FILE_DIR:NeuroModelerConsole>")
    endif()
endif()
