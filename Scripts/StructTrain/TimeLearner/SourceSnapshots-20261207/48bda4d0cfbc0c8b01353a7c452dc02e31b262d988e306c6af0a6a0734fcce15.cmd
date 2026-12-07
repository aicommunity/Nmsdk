@echo off
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 C:\Projects\TimeLearnerWorker\controls\windows-prepared-long-model-threshold-a1\prepare-supervisor.py C:\Projects\TimeLearnerWorker\controls\windows-prepared-long-model-threshold-a1 1>"C:\Projects\TimeLearnerWorker\controls\windows-prepared-long-model-threshold-a1\prepare-task.stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-prepared-long-model-threshold-a1\prepare-task.stderr.log"
exit /b %errorlevel%
