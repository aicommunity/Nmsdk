@echo off
setlocal DisableDelayedExpansion
set VSCMD_SKIP_SENDTELEMETRY=1
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
if not "%errorlevel%"=="0" exit /b 11
set VCPKG_ROOT=C:\vcpkg
set VCPKG_MAX_CONCURRENCY=2
set CMAKE_BUILD_PARALLEL_LEVEL=2
set VCPKG_DOWNLOADS=D:\Projects\TimeLearnerWorker\dependencies-msvc2022-fr823\downloads
set VCPKG_VISUAL_STUDIO_PATH=C:\Program Files\Microsoft Visual Studio\2022\Community
C:\vcpkg\vcpkg.exe install --triplet=x64-windows-tl --host-triplet=x64-windows-tl --overlay-triplets=D:\Projects\TimeLearnerWorker\controls\private-vcpkg-dependencies-fr823\profile\triplets --x-install-root=D:\Projects\TimeLearnerWorker\dependencies-msvc2022-fr823\installed --x-buildtrees-root=D:\Projects\TimeLearnerWorker\dependencies-msvc2022-fr823\buildtrees --x-packages-root=D:\Projects\TimeLearnerWorker\dependencies-msvc2022-fr823\packages --binarysource=clear;files,D:\Projects\TimeLearnerWorker\dependencies-msvc2022-fr823\binary-cache,readwrite --disable-metrics
exit /b %errorlevel%
