[CmdletBinding()]
param([ValidatePattern('^native-readout-full-[0-9a-f]{8}-[0-9]+$')][string]$GateId='native-readout-full-099c8727-01')
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal="$control\Seal-Server15Attempt-readout-v19.py";$auditor="$control\native_evidence-axone-v8.py"
$readout="$control\Analyze-Server15NativeReadout-v1.py";$probe="$control\Analyze-Server15AxoneNativeProbe-v2.py"
foreach($entry in @(
    @{path=$seal;sha='23E549A216A8EB61279C8DAFC20D06830506E38B3A8E1A0B4818CB317E0B63FF'},
    @{path=$auditor;sha='6A14CB83DB36A11E14E96362F0756682495A5D343DA03B6B0B1FB4D30F0AE97C'},
    @{path=$readout;sha='C414523D420ACA8F1C20E4A65E5D6D972A44899913EA0CA3DB5FC38CF2FBB130'},
    @{path=$probe;sha='8228738108B866D32F784A50C0D3395255287F4E914CFDCC6FD1179EC5C22A15'})){
    if((Get-FileHash -LiteralPath $entry.path).Hash -ne $entry.sha){throw 'Readout analysis dependency changed'}
}
$pointer="$data\Seals\$GateId\pointer.archive.json";$short=($GateId -split '-')[-2]
$deadline=[DateTime]::UtcNow.AddHours(8)
while(!(Test-Path -LiteralPath $pointer)){
    foreach($id in @($GateId.Replace('-full-','-smoke-'),"build-$short-01","prepare-$short-01")){
        $closed="$data\Seals\$id\pointer.archive.json"
        if(Test-Path -LiteralPath $closed){
            $status=(Get-Content -LiteralPath $closed -Raw | ConvertFrom-Json).status
            if(($status.role -eq 'native' -and $status.native_checks_passed -ne $true) -or
               ($status.role -in @('build','setup') -and $status.entrypoint_completed -ne $true)){
                throw "Prior terminal attempt failed: $id. No readout analysis was started."
            }
        }
    }
    if([DateTime]::UtcNow -gt $deadline){throw 'Readout gate did not close; no analysis was started'}
    Start-Sleep -Seconds 5
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
$failed=@()
foreach($entry in @(@{producer=$readout;suffix='analysis-01'},@{producer=$probe;suffix='probe-regressions-01'})){
    $id="$GateId-$($entry.suffix)";$output="$data\Experiments\$id"
    $arguments=@('-I','-S','-B',$entry.producer,'--data-root',$data,'--archive-id',$archive,'--gate-pointer',$pointer,
        '--archive-adapter',$seal,'--archive-adapter-sha256','23e549a216a8eb61279c8dafc20d06830506e38b3a8e1a0b4818cb317e0b63ff','--output',$output)
    if($entry.producer -eq $probe){$arguments+=@('--auditor',$auditor,'--auditor-sha256','6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c')}
    & $python @arguments;$analysisExit=$LASTEXITCODE
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $id
    if($LASTEXITCODE){throw 'Readout/regression analysis sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Readout/regression analysis readback failed'}
    if($analysisExit){$failed+=$id}
}
if($failed.Count){throw ('Failed independent analyses preserved: '+($failed -join ', '))}
