[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^network-archive-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Analyze-Server15NetworkArchive-v2.py";$seal="$control\Seal-Server15Attempt-network-archive-v21.py"
$helper="$control\Analyze-Server15NativeReadout-v2.py";$probe="$control\Analyze-Server15AxoneNativeProbe-v3.py"
$auditor="$control\native_evidence-axone-v8.py"
foreach($entry in @(
    @{path=$producer;sha='F136B18DFA2E0A6338BB695248AA7593D2BE5A3597A1A1C767DE6F82922ACFF1'},
    @{path=$seal;sha='EC7CBA6E99FC71AC70FCCA414B61C1E68F9663B03C5D019ADD1121EFA0FCE3B9'},
    @{path=$helper;sha='6497FDD3D9D4D31610F55E37159C8AC4A4BB564780F77A5A36B8BC28B9383BEA'},
    @{path=$probe;sha='A387CCA4844B8C5F0066C78C4ABDDA7834E79BB44A4C80CED243565F63889A65'},
    @{path=$auditor;sha='6A14CB83DB36A11E14E96362F0756682495A5D343DA03B6B0B1FB4D30F0AE97C'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Network archive analysis dependency changed'}
}
$pointer="$data\Seals\$GateId\pointer.archive.json";$short=($GateId -split '-')[-2];$deadline=[DateTime]::UtcNow.AddHours(8)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @($GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01")){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior archive attempt failed: $id. No independent analysis was started."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Network archive gate did not close; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$failed=@()
foreach($entry in @(@{producer=$producer;suffix='analysis-01'},@{producer=$helper;suffix='readout-analysis-01'},@{producer=$probe;suffix='probe-regressions-01'})){
    $id="$GateId-$($entry.suffix)";$output="$data\Experiments\$id"
    $arguments=@('-I','-S','-B',$entry.producer,'--data-root',$data,'--archive-id',$archive,'--gate-pointer',$pointer,
        '--archive-adapter',$seal,'--archive-adapter-sha256','ec7cba6e99fc71ac70fcca414b61c1e68f9663b03c5d019add1121efa0fce3b9','--output',$output)
    if($entry.producer -eq $producer){$arguments+=@('--readout-helper',$helper,'--readout-helper-sha256','6497fdd3d9d4d31610f55e37159c8ac4a4bb564780f77a5a36b8bc28b9383bea')}
    if($entry.producer -eq $probe){$arguments+=@('--auditor',$auditor,'--auditor-sha256','6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c')}
    & $python @arguments;$analysisExit=$LASTEXITCODE
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
    if($LASTEXITCODE){throw 'Combined acceptance analysis sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Combined acceptance analysis readback failed'}
    if($analysisExit){$failed+=$id}
}
if($failed.Count){throw ('Failed independent analyses preserved: '+($failed -join ', '))}
