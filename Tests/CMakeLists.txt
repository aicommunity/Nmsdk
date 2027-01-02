cmake_minimum_required(VERSION 3.16)
project(NmsdkTests LANGUAGES CXX)

# C++ standard
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Find Google Test
find_package(GTest QUIET)
if(NOT GTest_FOUND)
    # If GTest is not found, use FetchContent to download it
    include(FetchContent)
    FetchContent_Declare(
        googletest
        GIT_REPOSITORY https://github.com/google/googletest.git
        GIT_TAG release-1.12.1
    )
    set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
    FetchContent_MakeAvailable(googletest)
endif()

# Enable testing
enable_testing()

# Subprojects
add_subdirectory(Unit)
add_subdirectory(Integration)

# Developer checks only. The applications do not depend on Python.
if(EXISTS "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal/progress.py")
    find_package(Python3 3.10 QUIET COMPONENTS Interpreter)
    if(Python3_Interpreter_FOUND)
        set(_portal_qa "${CMAKE_SOURCE_DIR}/Scripts/ResearchPortal")
        add_test(NAME ResearchPortal.Ledger
            COMMAND "${Python3_EXECUTABLE}" -B "${_portal_qa}/progress.py" --quiet)
        add_test(NAME ResearchPortal.Verifiers
            COMMAND "${Python3_EXECUTABLE}" -B -m unittest discover -s "${_portal_qa}")
        add_test(NAME ResearchPortal.Fig5Method
            COMMAND "${Python3_EXECUTABLE}" -B "${_portal_qa}/fig5_method.py" --root "${CMAKE_SOURCE_DIR}")
        add_test(NAME ResearchPortal.PilotData
            COMMAND "${Python3_EXECUTABLE}" -B "${_portal_qa}/pilot_data.py")
        add_test(NAME ResearchPortal.Manual
            COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_SOURCE_DIR}/Scripts/StructuralTraining/check_manual.py")
        if(EXISTS "${CMAKE_SOURCE_DIR}/.git" AND EXISTS "${CMAKE_SOURCE_DIR}/Bin/.git")
            add_test(NAME ResearchPortal.GuiCommands
                COMMAND "${Python3_EXECUTABLE}" -B "${_portal_qa}/gui_commands.py"
                        --root "${CMAKE_SOURCE_DIR}"
                        --check "${CMAKE_SOURCE_DIR}/Docs/ResearchPortal/GuiCommandChecks.json")
            add_test(NAME ResearchPortal.Studies
                COMMAND "${Python3_EXECUTABLE}" -B "${_portal_qa}/studies.py" --root "${CMAKE_SOURCE_DIR}")
            add_test(NAME ResearchPortal.Inventory
                COMMAND "${Python3_EXECUTABLE}" -B "${_portal_qa}/inventory.py" --current
                        --root "${CMAKE_SOURCE_DIR}")
        endif()
    endif()
endif()
