@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-structured-types-fr139\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\audit-closed-build.py" --specification "C:/Projects/TimeLearnerWorker/requests/structured-types-closed-audit-fr182/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/structured-types-closed-audit-fr182/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/structured-types-closed-audit-fr182/stderr.log"
exit /b %errorlevel%
