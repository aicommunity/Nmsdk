$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker'
$names=@('windows-frozen-physical-model-evaluation-sdk-build-a1','windows-frozen-physical-model-evaluation-closed-build-audit-a1','windows-frozen-physical-model-evaluation-native247-a1','windows-threshold-singleton-old-a1','windows-threshold-singleton-new-a1')
$r=@();foreach($n in $names){$files=@(Get-ChildItem -LiteralPath ($b+'/jobs/'+$n) -Recurse -File);$r+=@{name=$n;files=$files.Count;bytes=($files|Measure-Object -Property Length -Sum).Sum;largest=@($files|Sort-Object Length -Descending|Select-Object -First 4 FullName,Length)}}
$r|ConvertTo-Json -Depth 5 -Compress
