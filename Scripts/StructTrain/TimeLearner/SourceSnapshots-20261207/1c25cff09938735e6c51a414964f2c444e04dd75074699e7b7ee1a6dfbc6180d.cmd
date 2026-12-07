@echo off
cd /d "C:\Projects\TimeLearnerWorker\source-two-sweep-recognition-worker-win-aq6"
C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe -B -X utf8 -m Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study supervise C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-at29\request.json 1>"C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-at29\stdout.log" 2>"C:\Projects\TimeLearnerWorker\controls\windows-two-sweep-recognition-at29\stderr.log"
exit /b %errorlevel%
