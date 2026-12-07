@echo off
setlocal
set "VSCMD_SKIP_SENDTELEMETRY=1"
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" > C:\Projects\TimeLearnerWorker\jobs\windows-composite-service-build-a2\vcvars.log 2>&1
if errorlevel 1 exit /b 11
set VCPKG_ROOT=C:\vcpkg
set VCPKG_MAX_CONCURRENCY=1
set CMAKE_BUILD_PARALLEL_LEVEL=1
set VCPKG_DOWNLOADS=C:\Projects\TimeLearnerWorker\downloads
"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" -S C:\Projects\TimeLearnerWorker\source-fixture-identity-windows-a2 -B C:\Projects\TimeLearnerWorker\build-fixture-identity-windows-a2 -DNMSDK_DEPLOY_ROOT=C:\Projects\TimeLearnerWorker\runtime-windows-composite-service-a2 -DNMSDK_RESOURCE_ROOT=C:\Projects\TimeLearnerWorker\source-fixture-identity-windows-a2\Bin -DNMSDK_BUILD_PARALLEL_JOBS=1
if errorlevel 1 exit /b 12
"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" --build C:\Projects\TimeLearnerWorker\build-fixture-identity-windows-a2 --target NeuroModelerConsole Test_PulseLib_StorageComponents --parallel 1
if errorlevel 1 exit /b 13
exit /b 0
