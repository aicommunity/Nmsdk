[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^threshold-calibration-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$producer="$control\Analyze-Server15ThresholdCalibration-v2.py";$seal="$control\Seal-Server15Attempt-threshold-calibration-v25.py"
$learned="$control\Analyze-Server15LearnedReadout-calibration-v3.py";$managed="$control\Analyze-Server15ManagedTraining-v3.py"
$network="$control\Analyze-Server15NetworkArchive-calibration-v5.py";$readout="$control\Analyze-Server15NativeReadout-calibration-v5.py"
$probe="$control\Analyze-Server15AxoneNativeProbe-calibration-v5.py";$auditor="$control\native_evidence-axone-v8.py"
foreach($entry in @(
    @{path=$producer;sha='CB3ED1E6B252E72F27C3A775FF7713C21C1660E44F61A213BD7690203BDD949A'},
    @{path=$seal;sha='55269D60EF7C838D495009DD08BB0A71E9CEAF34B26F733C3C68FABC15561E33'},
    @{path=$learned;sha='1EB6EED8990E6D8183DA9D5A04FCA8B7BC526498E453D305581390C709A31D90'},
    @{path=$managed;sha='7E56A6587E31F8D3E49E89635C786E4EAF3393075C6858283F91E1F45C3FAE40'},
    @{path=$network;sha='2FFBBA2754B6B178F075AFD12B5282B364DF5693391C35DD6FEF8B24B9B0DE61'},
    @{path=$readout;sha='A82D54832DA74CC6EBA33D575683D9A1574011DAC07E75CFFBD9EF49B0464BEA'},
    @{path=$probe;sha='D80B0FE3BC950BC6D84767842893046082F8B5AC7D50489C294DF5701C131F5B'},
    @{path=$auditor;sha='6A14CB83DB36A11E14E96362F0756682495A5D343DA03B6B0B1FB4D30F0AE97C'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Threshold analysis dependency changed'}
}
$pointer="$data\Seals\$GateId\pointer.archive.json";$short=($GateId -split '-')[-2];$deadline=[DateTime]::UtcNow.AddHours(12)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @($GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01",'learned-readout-full-c0b02ce9-01',
        'local-training-full-b63e4554-01','network-archive-full-46061b52-01','uniform-node-profile-full-ec479435-01',
        'managed-m4-pilot-full-ec479435-01')){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior threshold attempt failed: $id. No analysis was started."
            }
        }
    }
    foreach($suffix in @('analysis-01','archive-regressions-01','readout-regressions-01','probe-regressions-01')){
        $closed="$data\Seals\learned-readout-full-c0b02ce9-01-$suffix\pointer.archive.json"
        if((Test-Path -LiteralPath $closed) -and (Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){
            throw 'Prior learned replay analysis failed; threshold analysis was not started'
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Threshold gate did not close; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$failed=@()
foreach($entry in @(@{producer=$producer;suffix='analysis-01'},@{producer=$learned;suffix='learned-regressions-01'},
    @{producer=$network;suffix='archive-regressions-01'},@{producer=$readout;suffix='readout-regressions-01'},@{producer=$probe;suffix='probe-regressions-01'})){
    $id="$GateId-$($entry.suffix)";$output="$data\Experiments\$id"
    $arguments=@('-I','-S','-B',$entry.producer,'--data-root',$data,'--archive-id',$archive,'--gate-pointer',$pointer,
        '--archive-adapter',$seal,'--archive-adapter-sha256','55269d60ef7c838d495009dd08bb0a71e9ceaf34b26f733c3c68fabc15561e33','--output',$output)
    if($entry.producer -in @($producer,$learned,$probe)){$arguments+=@('--auditor',$auditor,'--auditor-sha256','6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c')}
    if($entry.producer -in @($producer,$learned)){$arguments+=@('--managed-helper',$managed,'--managed-helper-sha256','7e56a6587e31f8d3e49e89635c786e4eaf3393075c6858283f91e1f45c3fae40')}
    if($entry.producer -in @($producer,$learned,$network)){$arguments+=@('--readout-helper',$readout,'--readout-helper-sha256','a82d54832da74cc6eba33d575683d9a1574011dac07e75cffbd9ef49b0464bea')}
    if($entry.producer -eq $producer){$arguments+=@('--learned-helper',$learned,'--learned-helper-sha256','1eb6eed8990e6d8183da9d5a04fca8b7bc526498e453d305581390c709a31d90')}
    & $python @arguments;$analysisExit=$LASTEXITCODE
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
    if($LASTEXITCODE){throw 'Threshold analysis sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Threshold analysis readback failed'}
    if($analysisExit){$failed+=$id}
}
if($failed.Count){throw ('Failed threshold analyses preserved: '+($failed -join ', '))}
