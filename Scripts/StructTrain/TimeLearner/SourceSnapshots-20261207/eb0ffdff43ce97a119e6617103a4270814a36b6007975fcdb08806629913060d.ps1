$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$p=Get-Content -LiteralPath 'C:/Projects/TimeLearnerWorker/git-transfers/timing-neighbourhood-win-a2/prepared-native.json' -Raw | ConvertFrom-Json
if(-not $p.prepared -or $p.started -or $p.action -ne 'native' -or $p.source_commit -ne '93894ddfac0b0cf25fb5e87c4e2de3813d17587a'){throw 'prepared stage differs'}
& $p.launch_script -ToolRoot $p.source -ToolCommit $p.source_commit -SpecificationBlob $p.specification_blob -Attempt $p.attempt -WorkerName $p.worker_name
