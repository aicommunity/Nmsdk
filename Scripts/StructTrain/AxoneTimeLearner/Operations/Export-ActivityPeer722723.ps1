param([Parameter(Mandatory=$true)][string]$RepositoryRoot,
 [Parameter(Mandatory=$true)][string]$TransportRoot)
$ErrorActionPreference='Stop'
$rootCommit=git -C $RepositoryRoot rev-parse HEAD
$binRepository=Join-Path $RepositoryRoot 'Bin'
$binCommit=git -C $binRepository --work-tree=$binRepository rev-parse HEAD
$qualified=Get-Content -Raw -LiteralPath (Join-Path $RepositoryRoot 'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-peer716-qualified/source/source.json')|ConvertFrom-Json
$baseFiles=@('Register-AxoneOwnedPipeline.ps1','qualify-peer-activity716.py','p8_peer_control_support.py','bounded_windows_job_membership.py')
$extras=@($qualified.files|Where-Object {$_.name -notin $baseFiles}|ForEach-Object {$_.workspace_path})
$extras+=@('p8_activity_peer_production.py','p8_activity_peer_archive.py','p8_activity_case_archive.py')|ForEach-Object {'Scripts/StructTrain/AxoneTimeLearner/'+$_}
if($extras.Count -ne 13){throw 'complete inherited716 helper closure plus producer/archive'}
$raw='Docs/StructTrain/AxoneTimeLearner/Attempts/'
$base='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
$common=@()
foreach($scope in @('p8-peer716-qualified','p8-peer717-qualified')){
 foreach($name in @('verification.json','owner.json')){$common+=($raw+$scope+'/'+$name)}
}
$common+=($base+'operations-v1/activity20-queue-v1.json')
foreach($item in @(@{stage=722;method='plastic'},@{stage=723;method='frozen'})){
 $stage=$item.stage;$method=$item.method
 $case='p8s_span50_r01_same_o7_uniform_activity_'+$method+'_seq'
 $dependencies=$common+@(
  ($raw+'p8-activity691/cases/'+$case+'/admission.json'),
  ($base+'private-scientific-source-v1/'+$case+'.json'),
  ($base+'actual-TrainCal-inputs-v1/'+$case+'-691.json'))
 & (Join-Path $TransportRoot 'Export-AxoneOwnedStage.ps1') -Stage $stage -RootCommit $rootCommit -BinCommit $binCommit `
  -EntryWorkspacePath ('Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer'+$stage+'/run-peer-activity-'+$method+$stage+'.py') `
  -PolicyWorkspacePath ($base+'operations-v1/run-peer-activity-'+$method+$stage+'.json') `
  -ExtraWorkspacePaths $extras -ExtraBinWorkspacePaths $dependencies
 if($LASTEXITCODE){throw 'finite activity packet export failed'}
}
