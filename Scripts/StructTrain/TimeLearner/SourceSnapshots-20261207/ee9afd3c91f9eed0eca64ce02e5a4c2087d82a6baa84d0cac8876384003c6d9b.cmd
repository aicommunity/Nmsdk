@echo off
"C:/Projects/TimeLearnerWorker/downloads/tools/python/python-3.14.2-x64-1/python.exe" -B -X utf8 "C:\Projects\TimeLearnerWorker\source-delay-connected-fixture-native-win-ax3\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\validate-native.py" --specification "C:/Projects/TimeLearnerWorker/requests/windows-delay-fixture-native18-ax40/specification.json" 1>"C:/Projects/TimeLearnerWorker/requests/windows-delay-fixture-native18-ax40/stdout.log" 2>"C:/Projects/TimeLearnerWorker/requests/windows-delay-fixture-native18-ax40/stderr.log"
exit /b %errorlevel%
