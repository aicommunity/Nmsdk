@echo off
setlocal DisableDelayedExpansion
set VSCMD_SKIP_SENDTELEMETRY=1
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" > C:\Projects\TimeLearnerWorker\jobs\windows-frozen-physical-model-evaluation-sdk-build-a2\vcvars.log 2>&1
if not "%errorlevel%"=="0" exit /b 11
set VCPKG_MAX_CONCURRENCY=1
set CMAKE_BUILD_PARALLEL_LEVEL=1
"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" -S C:\Projects\TimeLearnerWorker\source-frozen-physical-model-evaluation-win-a2 -B C:\Projects\TimeLearnerWorker\build-frozen-physical-model-evaluation-win-a2 -G Ninja "-DCMAKE_MAKE_PROGRAM=C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe" "-DCMAKE_CXX_COMPILER=C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.51.36231\bin\Hostx64\x64\cl.exe" -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE=C:/vcpkg/scripts/buildsystems/vcpkg.cmake -DVCPKG_MANIFEST_DIR=C:\Projects\TimeLearnerWorker\source-frozen-physical-model-evaluation-win-a2\Scripts\StructTrain\TimeLearner\workers\windows-vs2026 -DVCPKG_OVERLAY_TRIPLETS=C:\Projects\TimeLearnerWorker\source-frozen-physical-model-evaluation-win-a2\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\triplets -DVCPKG_TARGET_TRIPLET=x64-windows-tl -DVCPKG_INSTALLED_DIR=C:\Projects\TimeLearnerWorker\build-a4\vcpkg_installed -DVCPKG_MANIFEST_INSTALL=OFF -DQT_MAJOR=5 -DRDK_USE_LLM=OFF -DRDK_USE_OPENCV=OFF -DRDK_USE_PYTHON=OFF -DRDK_USE_ODESOLVER=OFF -DBUILD_TESTING=ON -DRDK_BUILD_LEGACY_ENGINE_UNIT_TESTS=OFF -DNMSDK_BUILD_PARALLEL_JOBS=1 -DNMSDK_DEPLOY_ROOT=C:\Projects\TimeLearnerWorker\runtime-frozen-physical-model-evaluation-win-a2 -DNMSDK_RESOURCE_ROOT=C:\Projects\TimeLearnerWorker\source-frozen-physical-model-evaluation-win-a2\Bin
if not "%errorlevel%"=="0" exit /b 12
"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe" --build C:\Projects\TimeLearnerWorker\build-frozen-physical-model-evaluation-win-a2 --target NeuroModelerConsole Test_PulseLib_StorageComponents --parallel 1
if not "%errorlevel%"=="0" exit /b 13
exit /b 0
