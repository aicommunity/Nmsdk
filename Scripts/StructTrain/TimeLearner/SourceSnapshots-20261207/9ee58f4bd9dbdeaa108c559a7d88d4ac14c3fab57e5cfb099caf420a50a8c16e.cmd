@echo off
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File D:\Projects\TimeLearnerWorker\source-worker-workspace-fr826\Scripts\StructTrain\TimeLearner\workers\windows-vs2026\test-git-preparation.ps1 -OutputDirectory D:\Projects\TimeLearnerWorker\jobs\worker-workspace-metadata-fr826\git-preparation -SdkRoot D:\Projects\TimeLearnerWorker\source-structured-types-win8-fr581 -SdkCommit cde0b851a3c156b3c31e6dbadc27b320de9a3884 -SdkNamespaceBlob b67eb353251542c1c53afa018af5504366ff7534 -ExpectedSdkFiles 5224
exit /b %errorlevel%
