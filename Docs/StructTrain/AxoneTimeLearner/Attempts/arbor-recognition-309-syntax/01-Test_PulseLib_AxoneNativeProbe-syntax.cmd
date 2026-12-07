@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat" x64 -vcvars_ver=14.40.33807 >nul
if errorlevel 1 exit /b %errorlevel%
"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe" @"E:\Nmsdk-AxoneTimeLearner-Data\Reviews\arbor-recognition309-source-01\Test_PulseLib_AxoneNativeProbe\syntax.rsp"
exit /b %errorlevel%
