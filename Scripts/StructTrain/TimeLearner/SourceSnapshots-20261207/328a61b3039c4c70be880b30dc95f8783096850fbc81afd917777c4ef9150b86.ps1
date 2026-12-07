$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker/jobs/windows-frozen-physical-data-python8-a2'
$r=@{}
foreach($n in @('terminal.json','validation/result.json','process-result.json')){if(Test-Path -LiteralPath ($b+'/'+$n)){$r[$n]=Get-Content -LiteralPath ($b+'/'+$n) -Raw|ConvertFrom-Json}}
if(Test-Path -LiteralPath ($b+'/validation/unittest.log')){$r.log=Get-Content -LiteralPath ($b+'/validation/unittest.log') -Raw}
$r|ConvertTo-Json -Depth 20 -Compress
