@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-terminal-physical-data8-win-a4\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\validate-native.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-terminal-physical-data8-native86-a4/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-terminal-physical-data8-native86-a4/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-terminal-physical-data8-native86-a4/stderr.log"
exit /b %errorlevel%
