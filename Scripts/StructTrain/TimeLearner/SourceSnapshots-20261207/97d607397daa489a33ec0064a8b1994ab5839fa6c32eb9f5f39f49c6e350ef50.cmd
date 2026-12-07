@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-capacitance-publication-win-a1\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\sdk-build.py" --specification "C:/Projects/TimeLearnerWorker/requests/capacitance-publication-build-a1/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/capacitance-publication-build-a1/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/capacitance-publication-build-a1/stderr.log"
exit /b %errorlevel%
