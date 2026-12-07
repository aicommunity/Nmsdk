$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker'
$s=$b+'/source-frozen-physical-model-evaluation-win-a2'
$p=Get-Content -LiteralPath ($b+'/git-transfers/frozen-physical-model-evaluation-win-a2/preparation.json') -Raw | ConvertFrom-Json
if(-not $p.prepared -or $p.started -or $p.root -ne '28f748a17c9ff870790c263d563ad268c77219f1' -or $p.expected_cpp_tests -ne 247){throw 'prepared SDK identity differs'}
$free=[uint64](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024
if($free -lt (4GB+256MB)){throw 'insufficient physical memory for declared owned build'}
& $p.launch_script -ToolRoot $s -ToolCommit $p.root -SpecificationBlob $p.specification_blob -Attempt $p.attempt
