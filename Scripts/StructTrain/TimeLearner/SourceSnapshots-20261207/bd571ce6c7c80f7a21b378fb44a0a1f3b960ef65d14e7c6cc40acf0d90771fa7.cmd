@echo off
"C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\windows-composite-compile-a4-control.py" --execute-reviewed-compiler-ab 1>"C:\Projects\TimeLearnerWorker\windows-composite-compile-a4-control.stdout.log" 2>"C:\Projects\TimeLearnerWorker\windows-composite-compile-a4-control.stderr.log"
exit /b %errorlevel%
