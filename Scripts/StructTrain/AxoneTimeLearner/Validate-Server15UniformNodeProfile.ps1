[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154';$short=$RootCommit.Substring(0,8)
$controller="$control\Run-Server15ExistingStudy-v1.ps1"
$producer="$control\Analyze-Server15UniformNodeProfile-v1.py"
$seal="$control\Seal-Server15Attempt-uniform-profile-v18.py"
foreach($entry in @(
    @{path=$controller;sha='B7171F897879F3EA4A45C3E4FD2D2B83979E7707AA9A908412E4DEA407BF194C'},
    @{path=$producer;sha='0F65C32F15AAE290E43A9F449FDE18BB13FBE486DD3A1BCCBB27134FC96E63C3'},
    @{path=$seal;sha='DF59C7CB5D7902D02EF6663E4DD12C2E32F19CA80F615EFE0219B3AB74E660C2'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Uniform-node execution dependency changed'}
}
$prerequisite="managed-m4-pilot-full-$short-01-analysis-01"
$pointer="$data\Seals\$prerequisite\pointer.archive.json";$deadline=[DateTime]::UtcNow.AddHours(8)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @("managed-m4-pilot-smoke-$short-01","managed-m4-pilot-full-$short-01","build-$short-01","prepare-$short-01")){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior terminal attempt failed: $id. Uniform-node checks were not started."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'M4 audit did not close; uniform-node checks were not started'}
    Start-Sleep -Seconds 5
}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $pointer
if($LASTEXITCODE){throw 'M4 prerequisite readback failed'}
if((Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'M4 audit was not complete'}
& $controller -RootCommit $RootCommit -StudyId 'uniform-node-profile' -ProtocolFile 'P2-uniform-node-profile-v1.json' `
    -SmokeCase 'AxoneNodeStorageProfileCheck.PreservesBaseImagesAndRejectsDifferentRecipeAtSameNames' -WallSeconds 3600
$id="uniform-node-profile-full-$short-01-analysis-01"
& $python -I -S -B $producer --data-root $data --archive-id $archive `
    --gate-pointer "$data\Seals\uniform-node-profile-full-$short-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 df59c7cb5d7902d02ef6663e4dd12c2e32f19ca80f615efe0219b3ab74e660c2 `
    --output "$data\Experiments\$id"
$analysisExit=$LASTEXITCODE
Copy-Item -LiteralPath $PSCommandPath -Destination "$data\Experiments\$id\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Uniform-node analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Uniform-node analysis readback failed'}
if($analysisExit){throw 'Failed independent uniform-node analysis preserved; no model rerun'}
