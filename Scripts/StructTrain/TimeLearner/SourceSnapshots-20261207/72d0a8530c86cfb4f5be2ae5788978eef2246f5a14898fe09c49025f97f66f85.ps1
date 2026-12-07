$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$root='C:/Projects/TimeLearnerWorker'
$result=@{prepared=$null;records=@{};owned_process_live=$null}
$prep="$root/git-transfers/frozen-physical-model-evaluation-win-a1/prepared-audit.json"
if(Test-Path -LiteralPath $prep){$result.prepared=Get-Content -LiteralPath $prep -Raw | ConvertFrom-Json}
$job="$root/jobs/windows-frozen-physical-model-evaluation-closed-build-audit-a1"
foreach($name in @('terminal.json','exception.json','audit.json','audit-process/owned-process.json','audit-result.json')){
 $path="$job/$name"
 if(Test-Path -LiteralPath $path){$result.records[$name]=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json}
}
$ownedPath="$job/audit-process/owned-process.json"
if(Test-Path -LiteralPath $ownedPath){
 $owned=Get-Content -LiteralPath $ownedPath -Raw | ConvertFrom-Json
 $ownedPid=[int]$owned.pid
 $process=Get-Process -Id $ownedPid -ErrorAction SilentlyContinue
 $result.owned_process_live=($null -ne $process -and $process.StartTime.ToFileTimeUtc().ToString() -eq [string]$owned.creation_filetime)
}
$result | ConvertTo-Json -Depth 20 -Compress
