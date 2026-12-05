$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared private AX peer required'}
$ctl='C:\Projects\nmsdk-axone-control';$out=Join-Path $ctl 'host-peer-runtime-stage225-01'
if(Test-Path -LiteralPath $out){throw 'Fresh runtime stage waiter required'}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_new_host_peer_runtime_stage_waiter';finished=$false;complete=$false;models_executed=$false;phase='waiting_for_own_cpp33_runtime_package';error=$null}
function Save-State {[IO.File]::WriteAllText((Join-Path $out 'result.json'),($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
try {
 $source=Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'Nmsdk-AxoneTimeLearner\Bootstrap\source-copy-04\result.json') -Raw|ConvertFrom-Json
 if(!$source.finished -or !$source.source_complete -or $source.error -or $source.root_commit -ne 'b80d969ba8fdd93227673bb6a48047aa28b70c42' -or !$source.share_access.writable){throw 'Exact isolated peer source with actual shared access required'}
 $transport='Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\b80d969b-01\transport.json';$deadline=[DateTime]::UtcNow.AddHours(9)
 while($true){
  $v=$null;if(Test-Path -LiteralPath $transport){try{$v=Get-Content -LiteralPath $transport -Raw|ConvertFrom-Json}catch{}}
  if($v -and $v.preparation_complete){break}
  if([DateTime]::UtcNow -gt $deadline){throw 'Own CPP33 runtime package wait limit'};Start-Sleep -Seconds 5
 }
 if($v.compiled_root_commit -ne $source.root_commit -or !$v.independent_cpp33_admission -or $v.scientific_execution_authorized){throw 'New host runtime package scope'}
 $state.phase='first_private_runtime_stage';Save-State
 & (Join-Path $ctl 'Stage-AxoneBoundWorkerRuntime-225.ps1') -RootCommit $source.root_commit -SourceAttempt '04' -Attempt '01' *>&1 | Out-File -LiteralPath (Join-Path $out 'stage.log') -Encoding utf8
 $path=Join-Path $env:LOCALAPPDATA 'Nmsdk-AxoneTimeLearner\RuntimeStage\b80d969b-01\result.json';$actual=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
 if(!$actual.finished -or !$actual.complete -or $actual.error -or $actual.consolidation_error){throw 'First new runtime stage did not pass'}
 $state.complete=$true;$state.phase='peer_cpp33_and_new_physical_qualifications_required'
}catch{$state.error=$_.Exception.ToString()}
$state.finished=$true;Save-State;if(!$state.complete){exit 1}
