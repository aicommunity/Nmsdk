$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker'
$s=$b+'/source-timing-neighbourhood-win-a2'
$p=Get-Content -LiteralPath ($b+'/git-transfers/timing-neighbourhood-win-a2/preparation.json') -Raw | ConvertFrom-Json
if(-not $p.prepared -or $p.started -or $p.root -ne '93894ddfac0b0cf25fb5e87c4e2de3813d17587a' -or $p.expected_cpp_tests -ne 218){throw 'prepared SDK identity differs'}
$free=[uint64](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024
if($free -lt (4GB+256MB)){throw 'insufficient physical memory for declared owned build'}
& $p.launch_script -ToolRoot $s -ToolCommit $p.root -SpecificationBlob $p.specification_blob -Attempt $p.attempt
