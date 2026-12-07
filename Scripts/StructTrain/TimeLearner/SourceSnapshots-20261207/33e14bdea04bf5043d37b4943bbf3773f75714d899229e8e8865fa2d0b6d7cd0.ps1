$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker'
$s=$b+'/source-physical-model-data-win-a1'
$p=Get-Content -LiteralPath ($b+'/git-transfers/physical-model-data-win-a1/preparation.json') -Raw | ConvertFrom-Json
if(-not $p.prepared -or $p.started -or $p.root -ne '03d05059f45bcc149c98aa51ec6937ace3b0ac73' -or $p.expected_cpp_tests -ne 227){throw 'prepared SDK identity differs'}
$free=[uint64](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024
if($free -lt (4GB+256MB)){throw 'insufficient physical memory for declared owned build'}
& $p.launch_script -ToolRoot $s -ToolCommit $p.root -SpecificationBlob $p.specification_blob -Attempt $p.attempt
