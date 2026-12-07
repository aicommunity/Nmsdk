@echo off
set PYTHONIOENCODING=utf-8
"C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe" -u "C:\Projects\TimeLearnerWorker\windows-execution-controls-a3.py" 1>"C:\Projects\TimeLearnerWorker\windows-execution-controls-a3.stdout.log" 2>"C:\Projects\TimeLearnerWorker\windows-execution-controls-a3.stderr.log"
exit /b %errorlevel%
