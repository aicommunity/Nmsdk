[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$producer="$control\Analyze-Server15NumericalRefinement-v1.py";$seal="$control\Seal-Server15Attempt-refinement-v17.py"
if((Get-FileHash -LiteralPath $producer).Hash -ne '633D3D18FA0626D9C6140BE9CFDE45B51ADF2D6BB85B7EE5EB190D147868F84B'){throw 'Comparison producer changed'}
if((Get-FileHash -LiteralPath $seal).Hash -ne '09A7A673088A6611A79540F2DF5D8DFD467B55832A577017FEB0B70A78EC9034'){throw 'Archive adapter changed'}
$gate='recovery-convergence-full-d0a0509a-01';$analysis="$gate-analysis-01";$pointer="$data\Seals\$analysis\pointer.archive.json"
$deadline=[DateTime]::UtcNow.AddHours(4)
while(!(Test-Path -LiteralPath $pointer)){
    if([DateTime]::UtcNow -gt $deadline){throw 'Native refinement analysis did not close; no comparison was started'}
    Start-Sleep -Seconds 5
}
$status=(Get-Content -LiteralPath $pointer -Raw | ConvertFrom-Json).status
if($status.analysis_complete -ne $true){throw 'The prerequisite analysis failed; no comparison was started'}
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$plotPython='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
& $plotPython -I -B -c 'import matplotlib,sys;matplotlib.use(sys.argv[1]);print(matplotlib.__version__,matplotlib.get_backend())' Agg
if($LASTEXITCODE){throw 'Renderer preflight failed'}
$id="$gate-comparison-01"
& $plotPython -I -B $producer --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 `
  --archive-adapter $seal --archive-adapter-sha256 09a7a673088a6611a79540f2df5d8dfd467b55832a577017feb0b70a78ec9034 `
  --analysis-pointer "$data\Seals\recovery-alternative-full-18c3e23b-01-analysis-01\pointer.archive.json" `
  --analysis-pointer "$data\Seals\recovery-confirmation-full-40f8a44b-01-analysis-01\pointer.archive.json" `
  --analysis-pointer $pointer --output "$data\Experiments\$id"
$analysisExit=$LASTEXITCODE
& $python -I -S -B $seal --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 --attempt "$data\Experiments\$id" --role analysis --seal-id $id
if($LASTEXITCODE){throw 'Comparison sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id 7d37d9df-beda-4bdd-9cc2-7068e364f154 --verify-pointer "$data\Seals\$id\pointer.archive.json"
if($LASTEXITCODE){throw 'Comparison readback failed'}
if($analysisExit){throw 'Failed numerical comparison preserved; no model rerun'}
