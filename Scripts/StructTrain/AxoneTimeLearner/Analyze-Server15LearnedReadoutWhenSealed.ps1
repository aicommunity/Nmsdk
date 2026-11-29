[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^learned-readout-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Analyze-Server15LearnedReadout-v1.py";$seal="$control\Seal-Server15Attempt-learned-readout-v23.py"
$managed="$control\Analyze-Server15ManagedTraining-v3.py";$network="$control\Analyze-Server15NetworkArchive-v3.py"
$readout="$control\Analyze-Server15NativeReadout-v3.py";$probe="$control\Analyze-Server15AxoneNativeProbe-v4.py"
$auditor="$control\native_evidence-axone-v8.py"
foreach($entry in @(
    @{path=$producer;sha='0E77DF958FC554A2106F7004CB87B12829B65AD7BE2BE70F2F92B86E7D165D40'},
    @{path=$seal;sha='E2EDA426BFB85647DF73235F5127428C0F8AC52DAF6F4D31B1502C52B1A2FAE4'},
    @{path=$managed;sha='7E56A6587E31F8D3E49E89635C786E4EAF3393075C6858283F91E1F45C3FAE40'},
    @{path=$network;sha='FC6C64671C302E996F0E0B9822ADD84933F7A210A02AD8AE2DB4603A10E428FC'},
    @{path=$readout;sha='13BEE3A199043B122D247EF2B307E2F5F16558EC2C332521B59FF0573ADB166F'},
    @{path=$probe;sha='2DE8BC2F756F7566A5C012AEE75B479CBC795E4827C0FB3CDF07D3FE698234AB'},
    @{path=$auditor;sha='6A14CB83DB36A11E14E96362F0756682495A5D343DA03B6B0B1FB4D30F0AE97C'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Learned readout analysis dependency changed'}
}
$pointer="$data\Seals\$GateId\pointer.archive.json";$short=($GateId -split '-')[-2];$deadline=[DateTime]::UtcNow.AddHours(12)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @($GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01",'local-training-full-b63e4554-01',
        'network-archive-full-46061b52-01','uniform-node-profile-full-ec479435-01','managed-m4-pilot-full-ec479435-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior learned readout attempt failed: $id. No analysis was started."
            }
        }
    }
    $localAnalysis="$data\Seals\local-training-full-b63e4554-01-analysis-02\pointer.archive.json"
    if((Test-Path -LiteralPath $localAnalysis) -and (Get-Content -LiteralPath $localAnalysis -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){
        throw 'Prior local independent analysis failed; learned readout analysis was not started'
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Learned readout gate did not close; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$failed=@()
foreach($entry in @(@{producer=$producer;suffix='analysis-01'},@{producer=$network;suffix='archive-regressions-01'},
    @{producer=$readout;suffix='readout-regressions-01'},@{producer=$probe;suffix='probe-regressions-01'})){
    $id="$GateId-$($entry.suffix)";$output="$data\Experiments\$id"
    $arguments=@('-I','-S','-B',$entry.producer,'--data-root',$data,'--archive-id',$archive,'--gate-pointer',$pointer,
        '--archive-adapter',$seal,'--archive-adapter-sha256','e2eda426bfb85647df73235f5127428c0f8ac52daf6f4d31b1502c52b1a2fae4','--output',$output)
    if($entry.producer -in @($producer,$probe)){$arguments+=@('--auditor',$auditor,'--auditor-sha256','6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c')}
    if($entry.producer -eq $producer){$arguments+=@('--managed-helper',$managed,'--managed-helper-sha256','7e56a6587e31f8d3e49e89635c786e4eaf3393075c6858283f91e1f45c3fae40')}
    if($entry.producer -in @($producer,$network)){$arguments+=@('--readout-helper',$readout,'--readout-helper-sha256','13bee3a199043b122d247ef2b307e2f5f16558ec2c332521b59ff0573adb166f')}
    & $python @arguments;$analysisExit=$LASTEXITCODE
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
    if($LASTEXITCODE){throw 'Learned readout analysis sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Learned readout analysis readback failed'}
    if($analysisExit){$failed+=$id}
}
if($failed.Count){throw ('Failed learned readout analyses preserved: '+($failed -join ', '))}
