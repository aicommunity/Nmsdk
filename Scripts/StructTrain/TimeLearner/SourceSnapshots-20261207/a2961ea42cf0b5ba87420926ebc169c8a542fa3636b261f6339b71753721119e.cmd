@echo off
"C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe" -X utf8 "C:\Projects\TimeLearnerWorker\windows-module-diagnostics-a1.py" 1>"C:\Projects\TimeLearnerWorker\windows-module-diagnostics-a1.stdout.log" 2>"C:\Projects\TimeLearnerWorker\windows-module-diagnostics-a1.stderr.log"
exit /b %errorlevel%
