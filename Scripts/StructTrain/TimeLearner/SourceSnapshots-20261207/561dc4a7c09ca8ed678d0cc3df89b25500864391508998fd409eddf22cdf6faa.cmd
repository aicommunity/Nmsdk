@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" > "C:\Projects\TimeLearnerWorker\jobs\windows-bootstrap-a3\vcvars.log" 2>&1
if errorlevel 1 exit /b 11
set VCPKG_ROOT=C:\vcpkg
set VCPKG_MAX_CONCURRENCY=1
set CMAKE_BUILD_PARALLEL_LEVEL=1
set VCPKG_DOWNLOADS=C:\Projects\TimeLearnerWorker\downloads
"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" "-S" "C:\Projects\TimeLearnerWorker\source-e7ee7d1ca-a1" "-B" "C:\Projects\TimeLearnerWorker\build-a3" "-G" "Ninja" "-DCMAKE_MAKE_PROGRAM=C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe" "-DCMAKE_BUILD_TYPE=Release" "-DCMAKE_TOOLCHAIN_FILE=C:/vcpkg/scripts/buildsystems/vcpkg.cmake" "-DVCPKG_MANIFEST_DIR=C:\Projects\TimeLearnerWorker\source-e7ee7d1ca-a1\Scripts\StructTrain\TimeLearner\workers\windows-vs2026" "-DVCPKG_OVERLAY_TRIPLETS=C:\Projects\TimeLearnerWorker\source-e7ee7d1ca-a1\Scripts\StructTrain\TimeLearner\workers\windows-vs2026/triplets" "-DVCPKG_TARGET_TRIPLET=x64-windows-tl" "-DVCPKG_INSTALLED_DIR=C:\Projects\TimeLearnerWorker\build-a3/vcpkg_installed" "-DVCPKG_INSTALL_OPTIONS=--x-buildtrees-root=C:\Projects\TimeLearnerWorker/bt-a3;--x-packages-root=C:\Projects\TimeLearnerWorker/pkg-a3" "-DQT_MAJOR=5" "-DRDK_USE_LLM=OFF" "-DRDK_USE_OPENCV=OFF" "-DRDK_USE_PYTHON=OFF" "-DRDK_USE_ODESOLVER=OFF" "-DBUILD_TESTING=ON" "-DRDK_BUILD_LEGACY_ENGINE_UNIT_TESTS=OFF" "-DNMSDK_BUILD_PARALLEL_JOBS=1" "-DNMSDK_DEPLOY_ROOT=C:\Projects\TimeLearnerWorker\runtime-a3" "-DNMSDK_RESOURCE_ROOT=C:\Projects\TimeLearnerWorker\source-e7ee7d1ca-a1/Bin"
if errorlevel 1 exit /b 12
echo configured>"C:\Projects\TimeLearnerWorker\jobs\windows-bootstrap-a3\configure-completed.txt"
"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" "--build" "C:\Projects\TimeLearnerWorker\build-a3" "--target" "NeuroModelerConsole" "Test_PulseLib_ProbeAlgorithms" "Test_PulseLib_StorageComponents" "--parallel" "1"
if errorlevel 1 exit /b 13
echo built>"C:\Projects\TimeLearnerWorker\jobs\windows-bootstrap-a3\build-completed.txt"
exit /b 0
