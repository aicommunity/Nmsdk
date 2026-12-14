[CmdletBinding()]
param([ValidatePattern('^[0-9]{2}$')][string]$Attempt='01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared AX worker required'}
$out=Join-Path $env:LOCALAPPDATA ("Nmsdk-AxoneTimeLearner\PythonStage\31317-$Attempt")
$toolRoot='C:\Projects\nmsdk-axone-tools\python313-3.13.17'
$central='Y:\Nmsdk-AxoneTimeLearner-Exchange\Tools\python313-3.13.17-01'
$exchange="Y:\Nmsdk-AxoneTimeLearner-Exchange\Workers\$env:COMPUTERNAME\python-stage-$Attempt"
foreach($path in @($out,$toolRoot,$exchange)){if(Test-Path -LiteralPath $path){throw "Fresh AX Python stage required: $path"}}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_windows_worker_python_stage';schema_version=1;computer=$env:COMPUTERNAME;
 started_utc=[DateTime]::UtcNow.ToString('o');complete=$false;finished=$false;models_executed=$false;
 global_python_or_registry_changed=$false;scientific_execution_authorized=$false;error=$null}
function Save-State {[IO.File]::WriteAllText((Join-Path $out 'result.json'),($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
try {
 $marker=[IO.File]::ReadAllText('Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json')|ConvertFrom-Json
 if($marker.archive_id -ne '7d37d9df-beda-4bdd-9cc2-7068e364f154' -or $marker.volume_serial -ne 'CC129017'){throw 'Shared AX archive differs'}
 $transport=[IO.File]::ReadAllText((Join-Path $central 'transport.json'))|ConvertFrom-Json
 if($transport.kind -ne 'axone_private_python_transport' -or $transport.version -ne '3.13.17' -or
    $transport.architecture -ne 'x64' -or !$transport.preparation_complete -or $transport.site_packages_included -or
    $transport.package.name -ne 'python.zip'){throw 'Exact isolated Python transport required'}
 $zipPath=Join-Path $out 'python.zip';Copy-Item -LiteralPath (Join-Path $central 'python.zip') -Destination $zipPath
 if((Get-Item -LiteralPath $zipPath).Length -ne $transport.package.bytes -or
    (Get-FileHash -LiteralPath $zipPath).Hash.ToLowerInvariant() -ne $transport.package.sha256){throw 'Python package changed'}
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $archive=[IO.Compression.ZipFile]::OpenRead($zipPath)
 try {
  $members=@($archive.Entries|ForEach-Object {$_.FullName});$expected=@($transport.files.PSObject.Properties.Name)
  foreach($name in $members){
   if([IO.Path]::IsPathRooted($name) -or $name.Contains(':') -or $name.Contains('\') -or
      @($name.Split('/')|Where-Object {$_ -eq '..' -or $_ -eq '.' -or $_ -eq ''}).Count){throw 'Invalid Python package member'}
  }
  if($members.Count -ne $expected.Count -or @(Compare-Object $members $expected).Count){throw 'Python package inventory differs'}
 } finally {$archive.Dispose()}
 Expand-Archive -LiteralPath $zipPath -DestinationPath $toolRoot
 $actual=@(Get-ChildItem -LiteralPath $toolRoot -Recurse -File)
 if($actual.Count -ne $expected.Count){throw 'Private Python inventory differs'}
 foreach($property in $transport.files.PSObject.Properties){
  $path=Join-Path $toolRoot $property.Name;$record=$property.Value
  if((Get-Item -LiteralPath $path).Length -ne $record.bytes -or
     (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $record.sha256){throw 'Private Python bytes differ'}
 }
 $program=@'
import json,pathlib,sqlite3,struct,sys
out=pathlib.Path(__file__).parent
root=pathlib.Path(sys.executable).parent.resolve()
assert sys.version_info[:3]==(3,13,17) and struct.calcsize('P')==8
assert pathlib.Path(sys.prefix).resolve()==root==pathlib.Path(sys.base_prefix).resolve()
assert sys.flags.isolated==1 and sys.flags.no_site==1 and sys.flags.ignore_environment==1
workspace=pathlib.Path(r'C:\Projects\nmsdk-axone-timelearner\184-root');sys.path.insert(0,str(workspace))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
leaf=out/'job-leaf.py';leaf.write_text('import json\nprint(json.dumps(dict(kind="axone_job_leaf_probe",models_executed=False)))\n')
with OwnedWorker(python=sys.executable,entry=leaf,arguments=[],output=out/'owned-job-probe',memory_bytes=256*1024**2,maximum_processes=4,maximum_wall_seconds=60)as worker:
 job=worker.wait()
assert job['all_processes_closed'] and job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and not job['descendants_terminated']
result=dict(kind='axone_private_python_and_job_probe',complete=True,version=sys.version,executable=sys.executable,base_prefix=sys.base_prefix,isolated=True,no_site=True,owned_windows_job_complete=True,model_executed=False,loaded_neuron_runtime_captured=False,scientific_execution_authorized=False)
(out/'probe.json').write_text(json.dumps(result,indent=2)+'\n')
'@
 $probe=Join-Path $out 'probe.py';[IO.File]::WriteAllText($probe,$program,[Text.UTF8Encoding]::new($false))
 & (Join-Path $toolRoot 'python.exe') -I -S -B $probe 1> (Join-Path $out 'probe.stdout.log') 2> (Join-Path $out 'probe.stderr.log')
 if($LASTEXITCODE){throw 'Isolated Python/Windows Job probe failed'}
 $probeResult=[IO.File]::ReadAllText((Join-Path $out 'probe.json'))|ConvertFrom-Json
 if(!$probeResult.complete -or !$probeResult.owned_windows_job_complete){throw 'Incomplete isolated Python/Job probe'}
 $state.python_executable=Join-Path $toolRoot 'python.exe';$state.python_executable_sha256=$transport.python_executable_sha256
 $state.package=$transport.package;$state.verified_files=$expected.Count;$state.probe=$probeResult;$state.complete=$true
} catch {$state.error=$_.Exception.Message}
finally {
 $state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State
 try {
  $null=New-Item -ItemType Directory -Path $exchange
  foreach($name in @('result.json','probe.json','probe.stdout.log','probe.stderr.log','owned-job-probe')){
   $path=Join-Path $out $name;if(Test-Path -LiteralPath $path){Copy-Item -LiteralPath $path -Destination (Join-Path $exchange $name) -Recurse}
  }
 } catch {$state.consolidation_error=$_.Exception.Message;Save-State}
}
if(!$state.complete -or $state.consolidation_error){exit 1}
