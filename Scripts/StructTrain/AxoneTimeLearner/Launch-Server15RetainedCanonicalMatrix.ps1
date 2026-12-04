[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ProducerRootCommit
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$env:PATH=(Split-Path $git)+';'+$env:PATH
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$name='Scripts/StructTrain/AxoneTimeLearner/Launch-Server15RetainedCanonicalMatrix.ps1'
$expected=(& $git -C $sdk rev-parse ($ProducerRootCommit+':'+$name)).Trim()
if($LASTEXITCODE){throw 'Published launcher unavailable'}
$actual=(& $git -C $sdk hash-object --no-filters $PSCommandPath).Trim()
if($LASTEXITCODE -or $actual -ne $expected){throw 'Launcher bytes differ from published producer'}
$built=Get-Content -LiteralPath "$control\p4-retained-build-$short-01\state.json" -Raw|ConvertFrom-Json
$job=Get-Content -LiteralPath "$data\Reviews\build-$short-job-01\result.json" -Raw|ConvertFrom-Json
if(!$built.finished -or !$built.complete -or !$built.full_sdk_compiled -or $built.root_commit -ne $RootCommit -or
 $job.execution -ne 'completed' -or $job.validity -ne 'valid' -or $job.returncode -ne 0 -or
 !$job.all_processes_closed -or $job.descendants_terminated){throw 'Closed successful exact SDK build required'}
$phase="$data\Seals\main-canonical-phase-$short-01\pointer.archive.json"
$matrix="$data\Experiments\main-group-matrix-$short-01"
$runtime="$data\Runtime\$short-execution-01"
$capsule="$data\Experiments\runtime-capsule-$short-01\capsule.json"
$out="$control\p4-retained-matrix-$short-01"
foreach($path in @($matrix,$runtime,$capsule,$out)){if(Test-Path -LiteralPath $path){throw "Fresh continuation output required: $path"}}
if(Test-Path -LiteralPath "$data\Locks\native-worker.lock.group-active.json"){throw 'Unresolved native group'}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_retained_canonical_matrix_sequence';schema_version=1;root_commit=$RootCommit;
 producer_root_commit=$ProducerRootCommit;producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
 finished=$false;complete=$false;new_training_conditions=200;retained_canonical_conditions=60;
 canonical_training_repeated=$false;classification_evaluated=$false;primary_matrix_controller_started=$false;
 canonical_phase_pointer=$phase;phase='verifying_real_prerequisites';error=$null}
function Save-State {[IO.File]::WriteAllText("$out\state.json",($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
Save-State
try {
 $preflight=@'
import json,pathlib,sys
source=pathlib.Path(sys.argv[1]);root=sys.argv[2];data=pathlib.Path(sys.argv[3]);pointer=pathlib.Path(sys.argv[4])
sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
import main_canonical_phase as phase
import bind_main_axone_training as binder
from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as group
h=phase.h;seal=h.load('retained_launch_archive',source/h.SCRIPTS/'Seal-Server15Attempt.py');seal.root_identity(data,h.ARCHIVE)
admitted=phase.admit(source,root,data,pointer,seal)
binder.declaration_admission(source,source,root,data,data/'Seals/main-axone-admission-full-5c2f63ac-01/pointer.archive.json',seal)
control=group.verify_control(data,source,root,seal,data/'Seals/native-group-control-5c2f63ac-analysis-01/pointer.archive.json')
print(json.dumps(dict(canonical=admitted['summary'],workers=control['workers'],models_executed=False)))
'@
 & $python -I -S -B -c $preflight $sdk $RootCommit $data $phase
 if($LASTEXITCODE){throw 'Actual canonical/decoder/process admission failed before new claims'}
 & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\runtime_execution_capsule.py" create `
  --data-root $data --source-runtime "$data\Runtime\$short-release-01" --execution-runtime $runtime `
  --policy "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\execution\runtime-capsule-v1.json" --copies 10 --evidence $capsule
 if($LASTEXITCODE){throw 'Execution runtime creation failed'}
 & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\runtime_execution_capsule.py" verify --data-root $data --evidence $capsule
 if($LASTEXITCODE){throw 'Execution runtime verification failed'}
 $state.phase='running_two_hundred_heterogeneous_conditions';$state.primary_matrix_controller_started=$true;Save-State
 # Each group/reader owns its bounded Job. No whole-matrix timer interrupts Train.
 & $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\run_main_group_batch.py" `
  --source-root $sdk --runtime $runtime --cache "C:\Projects\nmsdk-axone-builds\$short-release-01\CMakeCache.txt" `
  --data-root $data --root-commit $RootCommit --output $matrix --canonical-phase-pointer $phase
 $state.matrix_controller_exit=$LASTEXITCODE
 if($LASTEXITCODE){throw 'Matrix stopped; inspect exact active/closed jobs without automatic Train retry'}
 $result=Get-Content -LiteralPath "$matrix\result.json" -Raw|ConvertFrom-Json
 if(!$result.finished -or !$result.analysis_complete -or !$result.training_matrix_complete -or @($result.cases).Count -ne 260){throw 'Full audited main Train matrix not established'}
 $state.complete=$true;$state.phase='main_training_matrix_complete_p6_pending'
} catch {$state.error=$_.Exception.Message;Save-State;throw}
finally {$state.finished=$true;Save-State}
