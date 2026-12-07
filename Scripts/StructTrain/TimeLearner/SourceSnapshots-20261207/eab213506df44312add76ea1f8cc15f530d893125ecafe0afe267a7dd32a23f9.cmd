@echo off
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v2\supervisor.py C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v2 1>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v2\stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-measured-count-calibration-primary-collection-v2\stderr.log"
exit /b %errorlevel%
