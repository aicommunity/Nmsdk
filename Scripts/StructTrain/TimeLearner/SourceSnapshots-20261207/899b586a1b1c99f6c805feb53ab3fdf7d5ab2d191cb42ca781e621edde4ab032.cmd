@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-measured-count-native-win-a3\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\validate-native.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-measured-count-native114-a3/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-measured-count-native114-a3/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-measured-count-native114-a3/stderr.log"
exit /b %errorlevel%
