$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$output=Join-Path $ctl 'native-sequence302-receipt-01'
if(Test-Path -LiteralPath $output){throw 'fresh_receipt'}
New-Item -ItemType Directory -Path $output|Out-Null
function ReadSmall([string]$p){if((Get-Item -LiteralPath $p).Length -gt 1048576){throw 'oversize'};return ([IO.File]::ReadAllText($p)|ConvertFrom-Json)}
$state=ReadSmall (Join-Path $ctl 'native-sequence300-owner-02\result.json')
$handoff=ReadSmall (Join-Path $ctl 'native-sequence300-handoff-02\result.json')
if($state.finished -or $state.phase -ne 'waiting_for_original175_and195_closure' -or @($state.stages.PSObject.Properties).Count -ne 0){throw 'expected_live_waiter'}
if(-not $handoff.finished -or -not $handoff.complete -or -not $handoff.original195_kept_running -or -not $handoff.original_waiter_closed){throw 'closed_handoff_required'}
$code=@'
import ctypes,json,sys
from pathlib import Path
sys.path.insert(0,'C:/Projects/nmsdk-axone-sdks/2d04abb4')
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
c=Path('C:/Projects/nmsdk-axone-control');p=c/'native-sequence300-owner-02/ready.json';assert p.stat().st_size<65536
ready=json.loads(p.read_bytes());api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
opening=kernel.OpenProcess;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
rows=[]
for pid in (ready['pid'],10588):
 handle=opening(0x101000,False,pid);api.check(handle)
 try:
  actual=api.identity(handle);assert api.running(handle)
  if pid==ready['pid']:assert actual==ready['identity']
  else:
   assert int(actual['creation_filetime'])//10000-11644473600000==1796592816864
   assert Path(actual['executable'])==Path('E:/Nmsdk-AxoneTimeLearner-Data/Runtime/732244a2-interleaved-foundations-projection-01/Test_PulseLib_StorageComponents.exe')
  rows.append(dict(pid=pid,**actual))
 finally:api.close(handle)
print(json.dumps(rows))
'@
$text=& 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -B -c $code
if($LASTEXITCODE -ne 0){throw 'live_exact_processes'}
$snapshot=[ordered]@{kind='axone_native_sequence300_live_observation';utc=[DateTime]::UtcNow.ToString('o');phase=$state.phase;models_executed=$state.models_executed;live_query_handles=($text|ConvertFrom-Json);old_metadata_process_stopped=$true;Native195_stopped=$false;sequence_completed=$false;full_P8_accepted=$false}
[IO.File]::WriteAllText((Join-Path $output 'live-observation.json'),(($snapshot|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
$paths=[ordered]@{
 'qualification-owner.json'=(Join-Path $ctl 'native-sequence300-qualification-owner-02\result.json')
 'qualification.json'=(Join-Path $ctl 'native-sequence300-qualification-02\result.json')
 'source-tests.log'=(Join-Path $ctl 'native-sequence300-qualification-01\source-tests.log')
 'source.json'=(Join-Path $ctl 'native-sequence300-source-02\source.json')
 'launch.json'=(Join-Path $ctl 'native-sequence300-source-02\launch.json')
 'handoff-owner.json'=(Join-Path $ctl 'native-sequence300-handoff-owner-02\result.json')
 'handoff.json'=(Join-Path $ctl 'native-sequence300-handoff-02\result.json')
 'ready.json'=(Join-Path $ctl 'native-sequence300-owner-02\ready.json')
 'sequence.json'=(Join-Path $ctl 'native-sequence300-owner-02\result.json')
 'controller-owner.json'=(Join-Path $ctl 'native-sequence300-controller-owner-02\result.json')
 'controller-request.json'=(Join-Path $data 'Reviews\native-sequence300-controller-job-02\request.json')
 'controller-process.json'=(Join-Path $data 'Reviews\native-sequence300-controller-job-02\owned-process.json')
 'controller-limits-before.json'=(Join-Path $data 'Reviews\native-sequence300-controller-job-02\limits-before-exec.json')
 'original288-owner.json'=(Join-Path $ctl 'native-sequence288-owner-01\result.json')
 'original288-ready.json'=(Join-Path $ctl 'native-sequence288-owner-01\ready.json')
 'live-observation.json'=(Join-Path $output 'live-observation.json')
 'export-native-sequence-300.ps1'=$PSCommandPath
 'first-qualification-owner.json'=(Join-Path $ctl 'native-sequence300-qualification-owner-01\result.json')
 'first-qualification.json'=(Join-Path $ctl 'native-sequence300-qualification-01\result.json')
 'first-source.json'=(Join-Path $ctl 'native-sequence300-source-01\source.json')
 'first-launch.json'=(Join-Path $ctl 'native-sequence300-source-01\launch.json')
 'first-controller-owner.json'=(Join-Path $ctl 'native-sequence300-controller-owner-01\result.json')
 'first-controller-job.json'=(Join-Path $data 'Reviews\native-sequence300-controller-job-01\result.json')
 'first-controller-request.json'=(Join-Path $data 'Reviews\native-sequence300-controller-job-01\request.json')
 'first-controller-stderr.log'=(Join-Path $data 'Reviews\native-sequence300-controller-job-01\stderr.log')
 'pipeline301-source-owner.json'=(Join-Path $ctl 'frozen-control301-source-owner-01\result.json')
 'pipeline301-qualification.json'=(Join-Path $data 'Reviews\frozen-control301-source-01\verification.json')
 'pipeline301-source.json'=(Join-Path $ctl 'frozen-control301-source-01\source.json')
 'pipeline301-publication-owner.json'=(Join-Path $ctl 'frozen-control301-publication-owner-01\result.json')
 'pipeline301-publication-source.json'=(Join-Path $ctl 'frozen-control301-publication-source-01\source.json')
 'pipeline301-publication-candidate.json'=(Join-Path $ctl 'frozen-control301-publication-source-01\publication-candidate.json')
 'pipeline301-publication-verification.json'=(Join-Path $data 'Reviews\frozen-control301-publication-01\verification.json')
 'pipeline301-publication.json'=(Join-Path $ctl 'frozen-control301-source-01\publication.json')
 'pipeline301-launch.json'=(Join-Path $data 'Reviews\frozen-control301-source-01\launch.json')
 'pipeline301-actual-envelope-verification.json'=(Join-Path $data 'Reviews\frozen-control301-source-01\actual-envelope-job\verification.json')
}
foreach($group in @(
 @('qualification','Reviews\native-sequence300-qualification-02'),
 @('first-qualification','Reviews\native-sequence300-qualification-01'),
 @('handoff','Reviews\native-sequence300-handoff-02'),
 @('pipeline301-source','Reviews\frozen-control301-source-job-01'),
 @('pipeline301-publication','Reviews\frozen-control301-publication-job-01'),
 @('pipeline301-actual-envelope','Reviews\frozen-control301-source-01\actual-envelope-job')
)){
 foreach($pair in @(@('job.json','result.json'),@('request.json','request.json'),@('process.json','owned-process.json'),@('stdout.log','stdout.log'),@('stderr.log','stderr.log'))){
  $paths[$group[0]+'-'+$pair[0]]=Join-Path $data ($group[1]+'\'+$pair[1])
 }
}
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];if((Get-Item -LiteralPath $path).Length -gt 1048576){throw 'per_file_budget'}
 $raw=[IO.File]::ReadAllBytes($path);$total+=$raw.Length;if($total -gt 524288){throw 'total_budget'}
 $target=Join-Path $output $name;if($target -ne $path){[IO.File]::WriteAllBytes($target,$raw)}
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'source_changed'}
 $rows+=[pscustomobject]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha}
}
$v=[ordered]@{kind='axone_native_sequence300_technical_receipt';files=$rows;total_bytes=$total;Native_repeated=$false;Native_stopped=$false;source_tests_repeated=$false;sequence_completed=$false;full_P8_accepted=$false}
$path=Join-Path $output 'manifest.json'
[IO.File]::WriteAllText($path,(($v|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $path).Length;manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
