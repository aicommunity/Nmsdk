@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-timing-neighbourhood-win-a2\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\validate-native.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-timing-neighbourhood-native-burst8-a1/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-timing-neighbourhood-native-burst8-a1/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-timing-neighbourhood-native-burst8-a1/stderr.log"
exit /b %errorlevel%
