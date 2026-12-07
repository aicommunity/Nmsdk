@echo off
"C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\windows-composite-service-diagnostic-a3.py" --execute-reviewed-compiler-diagnostic 1>"C:\Projects\TimeLearnerWorker\windows-composite-service-diagnostic-a3.stdout.log" 2>"C:\Projects\TimeLearnerWorker\windows-composite-service-diagnostic-a3.stderr.log"
exit /b %errorlevel%
