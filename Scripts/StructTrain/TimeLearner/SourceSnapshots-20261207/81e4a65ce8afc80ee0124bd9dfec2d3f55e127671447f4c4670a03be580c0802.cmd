@echo off
cd /d "C:\Projects\TimeLearnerWorker\source-two-sweep-recognition-worker-win-aq6"
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-memory20-az4\supervisor.py C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-memory20-az4 1>"C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-memory20-az4\stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-memory20-az4\stderr.log"
exit /b %errorlevel%
