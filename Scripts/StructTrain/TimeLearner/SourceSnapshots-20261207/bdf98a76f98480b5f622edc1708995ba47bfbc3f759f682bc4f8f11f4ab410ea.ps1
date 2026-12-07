$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'
Set-Location -LiteralPath 'C:\Projects\TimeLearnerWorker\source-count-training-a2'
& 'C:\Projects\TimeLearnerWorker\downloads\tools\python\python-3.14.2-x64-1\python.exe' -B -m Scripts.StructTrain.TimeLearner.prepared_count_training --controls 'C:\Projects\TimeLearnerWorker\controls\windows-branch-count-m4-a3' 1> 'C:\Projects\TimeLearnerWorker\controls\windows-branch-count-m4-a3\controller.stdout.log' 2> 'C:\Projects\TimeLearnerWorker\controls\windows-branch-count-m4-a3\controller.stderr.log'
$result = $LASTEXITCODE
exit $result
