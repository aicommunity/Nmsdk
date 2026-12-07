@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-physical-threshold-DATA3-sdk43-win-dg21\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\validate-native.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-DATA3-sdk43-native-dh15/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-DATA3-sdk43-native-dh15/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-DATA3-sdk43-native-dh15/stderr.log"
exit /b %errorlevel%
