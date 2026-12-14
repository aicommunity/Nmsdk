$Stage=616
$ErrorActionPreference='Stop'
$node=[Environment]::MachineName.ToUpperInvariant()
if(($Stage -eq 616 -and $node -ne 'AQUA3060') -or ($Stage -eq 619 -and $node -ne 'MINIPC')){throw 'Declared producer only'}
$control='C:\Projects\nmsdk-axone-control'
$own=Join-Path $control "p8-peer$Stage-source-01"
$aggregate=Join-Path $control ("p8-peer$Stage-"+$node.ToLowerInvariant()+'-01')
$primary=if($Stage -eq 616){'E:\Nmsdk-AxoneTimeLearner-Data\Cohorts\p8-frozen-evaluation613-aqua3060-01'}else{'D:\Nmsdk-AxoneTimeLearner-FrozenEvaluation613'}
$spans=@(200)
$dest=if($Stage -eq 616){'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-frozen-evaluation616-span200-startup-01'}else{Join-Path $control 'p8-frozen-evaluation619-startup-01'}
if(Test-Path -LiteralPath $dest){throw 'Fresh startup receipt required'}
$first=Join-Path $primary ("p8-evaluation613-n$(if($Stage -eq 616){15}else{8})-span$($spans[0])-r01-seq-01")
if(!(Test-Path -LiteralPath (Join-Path $first 'native-gate\process\owned-process.json'))){throw 'Actual Native identity required before capture'}
New-Item -ItemType Directory -Path $dest | Out-Null
$rows=@();$actors=@()
function CopyExact([string]$from,[string]$relative){
 if(!(Test-Path -LiteralPath $from -PathType Leaf)){if($relative.EndsWith('/capture-ready.json') -or $relative.EndsWith('/capture-ack.json')){return};throw 'Required immutable startup member missing'}
 $info=Get-Item -LiteralPath $from
 if($info.Length -gt 1MB -or ($info.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Only bounded ordinary metadata'}
 $target=Join-Path $dest $relative
 New-Item -ItemType Directory -Path (Split-Path $target) -Force | Out-Null
 $hash=(Get-FileHash -LiteralPath $from -Algorithm SHA256).Hash.ToLowerInvariant()
 Copy-Item -LiteralPath $from -Destination $target
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash){throw 'Concurrent or copied byte mismatch'}
 $script:rows+=@{name=$relative;source=$from;bytes=$info.Length;sha256=$hash}
}
function Actor([string]$dir){
 $file=Join-Path $dir 'owned-process.json'
 if((Get-Item -LiteralPath $file).Length -gt 64KB){throw 'Bounded identity'}
 $v=ConvertFrom-Json ([IO.File]::ReadAllText($file));$p=Get-Process -Id $v.pid -ErrorAction Stop
 $ft=$p.StartTime.ToFileTimeUtc().ToString()
 if($ft -ne $v.creation_filetime){throw 'Exact current process required'}
 $script:actors+=@{directory=$dir;pid=$v.pid;creation_filetime=$ft;cpu_seconds=$p.CPU;job_name=$v.job_name;executable=$v.executable;live_now=$true}
}
Actor (Join-Path $aggregate 'owned-job')
Actor (Join-Path $first 'owned-job')
Actor (Join-Path $first 'native-gate\process')
foreach($name in 'source.json','protocol.json','source-packet-verification.json'){CopyExact (Join-Path $own $name) "source/$name"}
CopyExact (Join-Path $aggregate 'aggregate-preflight.json') 'aggregate/aggregate-preflight.json'
foreach($name in 'owned-process.json','request.json','limits-before-exec.json'){CopyExact (Join-Path $aggregate "owned-job\$name") "aggregate/owned-job/$name"}
foreach($span in $spans){
 $attempt="p8-evaluation613-n$(if($Stage -eq 616){15}else{8})-span$span-r01-seq-01"
 $dir=Join-Path $primary $attempt
 foreach($name in 'case-launch.json','accepted-admission.json','first-native-claim.json','gate-specification.json','resource-preflight.json'){CopyExact (Join-Path $dir $name) "cases/$attempt/$name"}
 foreach($name in 'owned-process.json','request.json','limits-before-exec.json'){CopyExact (Join-Path $dir "owned-job\$name") "cases/$attempt/owned-job/$name"}
 foreach($name in 'owned-process.json','request.json','limits-before-exec.json','capture-ready.json','capture-ack.json'){CopyExact (Join-Path $dir "native-gate\process\$name") "cases/$attempt/native-gate/process/$name"}
 CopyExact (Join-Path $dir 'native-gate\data-inputs-before.json') "cases/$attempt/native-gate/data-inputs-before.json"
}
$observation=Join-Path $dest 'observed-running.json'
[IO.File]::WriteAllText($observation,(ConvertTo-Json -InputObject @{stage=$Stage;node=$node;utc=[DateTime]::UtcNow.ToString('o');actors=$actors;scientific_completion_attested=$false} -Depth 5),[Text.UTF8Encoding]::new($false))
$rows+=@{name='observed-running.json';source='specific live process handles and static owned identities';bytes=(Get-Item $observation).Length;sha256=(Get-FileHash $observation -Algorithm SHA256).Hash.ToLowerInvariant()}
[IO.File]::WriteAllText((Join-Path $dest 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 5),[Text.UTF8Encoding]::new($false))
'Captured bounded startup files: '+$rows.Count