$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker'
$s=$b+'/source-frozen-physical-model-evaluation-win-a1'
$p=Get-Content -LiteralPath ($b+'/git-transfers/frozen-physical-model-evaluation-win-a1/preparation.json') -Raw | ConvertFrom-Json
if(-not $p.prepared -or $p.started -or $p.root -ne 'c736f6bbbd18821279813e2d87a57f4310d396dd' -or $p.expected_cpp_tests -ne 247){throw 'prepared SDK identity differs'}
$free=[uint64](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024
if($free -lt (4GB+256MB)){throw 'insufficient physical memory for declared owned build'}
& $p.launch_script -ToolRoot $s -ToolCommit $p.root -SpecificationBlob $p.specification_blob -Attempt $p.attempt
