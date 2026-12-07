@echo off
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 C:\Projects\TimeLearnerWorker\controls\windows-measured-count-stopped-threshold-k1\supervisor.py C:\Projects\TimeLearnerWorker\controls\windows-measured-count-stopped-threshold-k1 1>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-stopped-threshold-k1\stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-stopped-threshold-k1\stderr.log"
exit /b %errorlevel%
