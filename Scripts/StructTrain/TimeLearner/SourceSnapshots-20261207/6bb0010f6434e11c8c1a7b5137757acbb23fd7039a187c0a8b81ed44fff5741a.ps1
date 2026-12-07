$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$root='C:/Projects/TimeLearnerWorker'
$result=@{prepared=$null;records=@{};owned_process_live=$null}
$prep="$root/git-transfers/frozen-physical-model-evaluation-win-a2/prepared-native.json"
if(Test-Path -LiteralPath $prep){$result.prepared=Get-Content -LiteralPath $prep -Raw | ConvertFrom-Json}
$job="$root/jobs/windows-frozen-physical-model-evaluation-data7-a2"
foreach($name in @('terminal.json','exception.json','gate-result.json','native-gate/process/result.json','native-gate/process/owned-process.json')){
 $path="$job/$name"
 if(Test-Path -LiteralPath $path){$result.records[$name]=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json}
}
$ownedPath="$job/native-gate/process/owned-process.json"
if(Test-Path -LiteralPath $ownedPath){
 $owned=Get-Content -LiteralPath $ownedPath -Raw | ConvertFrom-Json
 $ownedPid=[int]$owned.pid
 $process=Get-Process -Id $ownedPid -ErrorAction SilentlyContinue
 $result.owned_process_live=($null -ne $process -and $process.StartTime.ToFileTimeUtc().ToString() -eq [string]$owned.creation_filetime)
}
$xmlpath="$job/native-gate/native.xml"
if(Test-Path -LiteralPath $xmlpath){[xml]$junit=Get-Content -LiteralPath $xmlpath -Raw;$cases=@($junit.SelectNodes('//testcase'));$result.junit=@{cases=$cases.Count;failures=@($junit.SelectNodes('//testcase/failure')).Count;errors=@($junit.SelectNodes('//testcase/error')).Count;skips=@($junit.SelectNodes('//testcase/skipped')).Count;ids=@($cases | ForEach-Object {$_.classname+'/'+$_.name})}}
$result | ConvertTo-Json -Depth 20 -Compress
