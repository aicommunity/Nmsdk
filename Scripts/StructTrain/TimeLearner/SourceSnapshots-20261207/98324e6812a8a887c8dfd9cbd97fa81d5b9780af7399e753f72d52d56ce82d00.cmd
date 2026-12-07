@echo off
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 C:\Projects\TimeLearnerWorker\controls\windows-measured-count-sdk-build-queue-a3\supervisor.py C:\Projects\TimeLearnerWorker\controls\windows-measured-count-sdk-build-queue-a3 1>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-sdk-build-queue-a3\stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-sdk-build-queue-a3\stderr.log"
exit /b %errorlevel%
