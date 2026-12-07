@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-rejected-search-admission-win-a1\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\audit-closed-build.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-rejected-search-closed-build-audit-a1/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-rejected-search-closed-build-audit-a1/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-rejected-search-closed-build-audit-a1/stderr.log"
exit /b %errorlevel%
