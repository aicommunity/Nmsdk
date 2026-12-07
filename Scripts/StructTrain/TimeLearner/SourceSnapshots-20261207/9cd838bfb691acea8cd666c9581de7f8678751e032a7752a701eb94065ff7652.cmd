@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-physical-threshold-DATA3-sdk43-win-dg21\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\audit-closed-build.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-DATA3-sdk43-closed-build-audit-dh11/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-DATA3-sdk43-closed-build-audit-dh11/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-DATA3-sdk43-closed-build-audit-dh11/stderr.log"
exit /b %errorlevel%
