@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-cyclic-selection-sdk237-win-fc13\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\sdk-build.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-cyclic-selection-sdk237-build-fc13/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-cyclic-selection-sdk237-build-fc13/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-cyclic-selection-sdk237-build-fc13/stderr.log"
exit /b %errorlevel%
