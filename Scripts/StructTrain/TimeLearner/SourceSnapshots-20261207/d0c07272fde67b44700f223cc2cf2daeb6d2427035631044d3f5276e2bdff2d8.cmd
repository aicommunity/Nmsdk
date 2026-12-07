@echo off
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v1\supervisor.py C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v1 1>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v1\stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v1\stderr.log"
exit /b %errorlevel%
