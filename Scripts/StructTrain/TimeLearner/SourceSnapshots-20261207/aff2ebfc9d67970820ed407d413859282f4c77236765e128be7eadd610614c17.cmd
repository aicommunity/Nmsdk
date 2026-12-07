@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-windows-healthy-build-audit-ff9\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\audit-closed-build.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-cyclic-sdk237-closed-build-audit-ff14/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-cyclic-sdk237-closed-build-audit-ff14/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-cyclic-sdk237-closed-build-audit-ff14/stderr.log"
exit /b %errorlevel%
