@echo off
"C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe" -B -X utf8 -m Scripts.StructTrain.TimeLearner.prepared_count_training --controls "C:\Projects\TimeLearnerWorker\controls\classic-fresh-selection-q3-win-fg16" 1>"C:\Projects\TimeLearnerWorker\requests\classic-fresh-selection-q3-win-fg16\stdout.log" 2>"C:\Projects\TimeLearnerWorker\requests\classic-fresh-selection-q3-win-fg16\stderr.log"
exit /b %errorlevel%
