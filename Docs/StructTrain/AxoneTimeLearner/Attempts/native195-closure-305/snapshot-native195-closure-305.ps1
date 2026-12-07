$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'native195-closure305-01'
if(Test-Path -LiteralPath $out){throw 'fresh_closure_receipt'}
$paths=[ordered]@{
 'native195-owner.json'=(Join-Path $ctl 'interleaved195270-native-owner-02\result.json')
 'native195-outer-job.json'=(Join-Path $data 'Reviews\interleaved-foundations195-732244a2-01\result.json')
 'native195-pointer.archive.json'=(Join-Path $data 'Seals\interleaved-foundations195-732244a2-01\pointer.archive.json')
 'native216-process.json'=(Join-Path $data 'NativeChecks\shared-training-foundations216-3fad7436-01\native-gate\process\owned-process.json')
 'snapshot-native195-closure-305.ps1'=$PSCommandPath
}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 65536){throw 'small_input_budget'}}
$owner=[IO.File]::ReadAllText($paths['native195-owner.json'])|ConvertFrom-Json
if(-not $owner.finished -or $owner.complete -or -not $owner.native_owned_job.all_processes_closed -or $owner.native_owned_job.returncode -ne 1 -or $owner.native_owned_job.descendants_terminated){throw 'original_closed_negative_owner_required'}
if($owner.quantity_settlement.reserved_bytes -ne 0 -or $owner.quantity_settlement.exceeded_reservation -or $owner.quantity_settlement.over_capacity){throw 'quantity_not_settled'}
$pointer=Get-Item -LiteralPath $paths['native195-pointer.archive.json']
if($pointer.Length -ne $owner.native_pointer.bytes -or (Get-FileHash -LiteralPath $pointer.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -ne $owner.native_pointer.sha256){throw 'owner_pointer_mismatch'}
$worker=[IO.File]::ReadAllText($paths['native216-process.json'])|ConvertFrom-Json
if($worker.pid -ne 15564 -or $worker.creation_filetime -ne '134410930956808055'){throw 'unexpected_first216_identity'}
$query=@'
import ctypes,json,sys
sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
opening=kernel.OpenProcess;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
handle=opening(0x101000,False,15564)
assert handle
try:
    assert api.running(handle)
    print(json.dumps(api.identity(handle)))
finally:
    api.close(handle)
'@
$queried=& 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -I -S -B -c $query
if($LASTEXITCODE -ne 0){throw 'kernel_liveness_query_failed'}
$live=$queried|ConvertFrom-Json
if($live.creation_filetime -ne $worker.creation_filetime -or $live.executable -ne $worker.executable){throw 'first216_kernel_identity_mismatch'}
New-Item -ItemType Directory -Path $out|Out-Null
$records=@();$total=0
foreach($name in $paths.Keys){
 $source=$paths[$name];$raw=[IO.File]::ReadAllBytes($source);$total+=$raw.Length;if($total -gt 65536){throw 'total_receipt_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $records += [ordered]@{name=$name;source=$source;bytes=$raw.Length;sha256=$sha}
}
$value=[ordered]@{kind='axone_native195_outer_closure_and_first216_live_receipt';observed_utc=[DateTime]::UtcNow.ToString('o');files=$records;total_bytes=$total;native195_owner_closed=$true;native195_passed=$false;native195_quantity_settled=$true;first_native216_live_pid=15564;first_native216_creation_filetime=$worker.creation_filetime;models_executed_by_receipt=$false;tests_repeated=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json';[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$records.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
