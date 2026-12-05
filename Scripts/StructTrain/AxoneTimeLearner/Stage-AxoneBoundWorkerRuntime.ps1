[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
 [ValidatePattern('^[0-9]{2}$')][string]$SourceAttempt='02',
 [ValidatePattern('^[0-9]{2}$')][string]$Attempt='01'
)
$short=$RootCommit.Substring(0,8)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared AX worker required'}
$out=Join-Path $env:LOCALAPPDATA ("Nmsdk-AxoneTimeLearner\RuntimeStage\$short-$Attempt")
$runtime="C:\Projects\nmsdk-axone-runtimes\$short-01"
$central="Y:\Nmsdk-AxoneTimeLearner-Exchange\Runtime\$short-01"
$exchange="Y:\Nmsdk-AxoneTimeLearner-Exchange\Workers\$env:COMPUTERNAME\runtime-stage-$short-$Attempt"
foreach($path in @($out,$runtime,$exchange)){if(Test-Path -LiteralPath $path){throw "Fresh AX runtime stage required: $path"}}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_windows_worker_runtime_stage';schema_version=1;computer=$env:COMPUTERNAME;
 process_id=$PID;started_utc=[DateTime]::UtcNow.ToString('o');runtime=$runtime;complete=$false;finished=$false;
 model_executed=$false;compiler_executed=$false;scientific_execution_authorized=$false;error=$null}
function Save-State {[IO.File]::WriteAllText((Join-Path $out 'result.json'),($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
try {
 $marker=[IO.File]::ReadAllText('Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json')|ConvertFrom-Json
 if($marker.archive_id -ne '7d37d9df-beda-4bdd-9cc2-7068e364f154' -or $marker.volume_serial -ne 'CC129017' -or
    $marker.computer -ne 'AQUA3060'){throw 'Shared AX archive identity differs'}
 $sourcePath=Join-Path $env:LOCALAPPDATA ("Nmsdk-AxoneTimeLearner\Bootstrap\source-copy-"+$SourceAttempt+"\result.json")
 $source=[IO.File]::ReadAllText($sourcePath)|ConvertFrom-Json
 if(!$source.finished -or !$source.source_complete -or $source.error -or $source.root_commit -ne $RootCommit){throw 'Successful private AX source copy required'}
 $transportPath=Join-Path $central 'transport.json';$transport=[IO.File]::ReadAllText($transportPath)|ConvertFrom-Json
 if($transport.kind -ne 'axone_worker_runtime_transport' -or $transport.schema_version -ne 1 -or
    !$transport.preparation_complete -or $transport.compiled_root_commit -ne $RootCommit -or
    $transport.compiled_on -ne 'AQUA3060' -or $transport.package.name -ne 'runtime.zip'){throw 'Exact AX runtime transport required'}
 $zipPath=Join-Path $out 'runtime.zip';Copy-Item -LiteralPath (Join-Path $central 'runtime.zip') -Destination $zipPath
 if((Get-Item -LiteralPath $zipPath).Length -ne $transport.package.bytes -or
    (Get-FileHash -LiteralPath $zipPath).Hash.ToLowerInvariant() -ne $transport.package.sha256){throw 'AX runtime package changed'}
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $archive=[IO.Compression.ZipFile]::OpenRead($zipPath)
 try {
  $members=@($archive.Entries|ForEach-Object {$_.FullName})
  foreach($name in $members){
   if([IO.Path]::IsPathRooted($name) -or $name.Contains(':') -or $name.Contains('\') -or
      @($name.Split('/')|Where-Object {$_ -eq '..' -or $_ -eq '.' -or $_ -eq ''}).Count){throw 'Invalid AX runtime archive member'}
  }
  $expected=@($transport.files.PSObject.Properties.Name)
  if($members.Count -ne $expected.Count -or @(Compare-Object $members $expected).Count){throw 'AX runtime archive inventory differs'}
 } finally {$archive.Dispose()}
 Expand-Archive -LiteralPath $zipPath -DestinationPath $runtime
 $actual=@(Get-ChildItem -LiteralPath $runtime -Recurse -File)
 if($actual.Count -ne $expected.Count){throw 'AX runtime extracted inventory differs'}
 foreach($property in $transport.files.PSObject.Properties){
  $name=$property.Name;$record=$property.Value;$path=Join-Path $runtime $name
  if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or
     (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw "AX runtime file differs: $name"}
 }
 $state.source_workspace=$source.destination;$state.source_workspace_root_commit=$source.root_commit
 $state.compiled_root_commit=$transport.compiled_root_commit;$state.compiled_on=$transport.compiled_on
 $state.compiler_helper_forcibly_closed=$transport.compiler_helper_forcibly_closed
 $state.package=$transport.package;$state.verified_runtime_files=$expected.Count
 $state.verified_runtime_bytes=($actual|Measure-Object -Property Length -Sum).Sum
 $state.loaded_module_capture_and_numerical_admission_pending=$true
 $state.complete=$true
} catch {$state.error=$_.Exception.Message}
finally {
 $state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State
 try {
  $null=New-Item -ItemType Directory -Path $exchange
  Copy-Item -LiteralPath (Join-Path $out 'result.json') -Destination (Join-Path $exchange 'result.json')
  $bootstrap=Join-Path $env:LOCALAPPDATA ("Nmsdk-AxoneTimeLearner\Bootstrap\source-copy-"+$SourceAttempt)
  Copy-Item -LiteralPath $bootstrap -Destination (Join-Path $exchange 'source-preparation') -Recurse
 } catch {
  $state.consolidation_error=$_.Exception.Message;Save-State
 }
}
if(!$state.complete -or $state.consolidation_error){exit 1}
