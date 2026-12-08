param(
    [Parameter(Mandatory=$true)][string]$RootRepository,
    [Parameter(Mandatory=$true)][string]$RootCommit,
    [Parameter(Mandatory=$true)][string]$BinRepository,
    [Parameter(Mandatory=$true)][string]$BinCommit,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [string[]]$RootPaths,
    [string[]]$BinPaths,
    [string]$PackageName='readiness21-node349-metadata.pack'
)
$ErrorActionPreference='Stop'
if($RootCommit -notmatch '^[0-9a-f]{40}$' -or $BinCommit -notmatch '^[0-9a-f]{40}$'){throw 'scope_commit'}
if($PackageName -notmatch '^[a-z0-9-]+\.pack$'){throw 'scope_package_name'}
if(Test-Path -LiteralPath $OutputDirectory){throw 'scope_fresh_output'}
$env:GIT_NO_LAZY_FETCH='1';$env:GIT_OPTIONAL_LOCKS='0'
$git=(Get-Command git).Source
$root=[IO.Path]::GetFullPath($RootRepository);$bin=[IO.Path]::GetFullPath($BinRepository)
$out=[IO.Path]::GetFullPath($OutputDirectory)
$null=New-Item -ItemType Directory -Path $out
$store=Join-Path $out 'objects.git'
function Invoke-AxScopeGit([string]$Repo,[string[]]$Arguments){
    $result=& $git --no-optional-locks -c gc.auto=0 -c maintenance.auto=false -C $Repo ('--work-tree='+$Repo) @Arguments
    if($LASTEXITCODE){throw ('scope_git_failed:'+($Arguments -join ' '))}
    return ($result -join [char]10).Trim()
}
function Get-AxScope([string]$Repo,[string]$Commit,[string[]]$Paths){
    $ids=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $null=$ids.Add($Commit);$null=$ids.Add((Invoke-AxScopeGit $Repo @('rev-parse',($Commit+'^{tree}'))))
    $rows=@()
    foreach($path in $Paths){
        if($path.StartsWith('/') -or $path.Contains('\') -or $path.Contains(':') -or @($path.Split('/')|Where-Object {$_ -in @('','..','.')}).Count){throw 'scope_path'}
        $parts=$path.Split('/');$parent=''
        for($i=0;$i -lt $parts.Length-1;$i++){
            $parent=if($parent){$parent+'/'+$parts[$i]}else{$parts[$i]}
            $null=$ids.Add((Invoke-AxScopeGit $Repo @('rev-parse',($Commit+':'+$parent))))
        }
        $oid=Invoke-AxScopeGit $Repo @('rev-parse',($Commit+':'+$path))
        if((Invoke-AxScopeGit $Repo @('cat-file','-t',$oid)) -ne 'blob'){throw 'scope_blob'}
        $null=$ids.Add($oid);$rows+=[pscustomobject]@{path=$path;blob=$oid;bytes=[long](Invoke-AxScopeGit $Repo @('cat-file','-s',$oid))}
    }
    return [pscustomobject]@{repo=$Repo;commit=$Commit;objects=@($ids|Sort-Object);files=$rows}
}
function Write-AxScopePack([string]$Repo,[string[]]$Ids,[string]$Destination){
    $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=$git;$info.WorkingDirectory=$Repo
    $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true
    $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
    foreach($arg in @('--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false','pack-objects','--stdout','--window=0','--compression=1')){$info.ArgumentList.Add($arg)}
    $process=[Diagnostics.Process]::Start($info);$errorTask=$process.StandardError.ReadToEndAsync()
    $process.StandardInput.Write(($Ids -join [char]10)+[char]10);$process.StandardInput.Close()
    $file=[IO.File]::Open($Destination,'CreateNew','Write')
    try{$process.StandardOutput.BaseStream.CopyTo($file)}finally{$file.Dispose()}
    $process.WaitForExit();if($process.ExitCode){throw $errorTask.Result}
}
function Import-AxScopePack([string]$Path){
    $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=$git;$info.WorkingDirectory=$store
    $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true
    $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
    foreach($arg in @('index-pack','--stdin')){$info.ArgumentList.Add($arg)}
    $process=[Diagnostics.Process]::Start($info);$outputTask=$process.StandardOutput.ReadToEndAsync();$errorTask=$process.StandardError.ReadToEndAsync()
    $file=[IO.File]::OpenRead($Path)
    try{$file.CopyTo($process.StandardInput.BaseStream)}finally{$file.Dispose();$process.StandardInput.Close()}
    $process.WaitForExit();if($process.ExitCode){throw $errorTask.Result}
}
$prefix='Scripts/StructTrain/AxoneTimeLearner/'
if(!$RootPaths){
    $RootPaths=@($prefix+'Operations/portable-readiness21-349/stage-node-readiness21-349.py')
    foreach($name in @('portable_readiness21.py','portable_parallel_inventory.py','portable_index_cache.py','Register-AxoneOwnedPipeline.ps1')){$RootPaths+=($prefix+$name)}
}
if(!$BinPaths){$BinPaths=@('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-readiness21-node-stage-v2.json')}
if((Invoke-AxScopeGit $root @('rev-parse',($RootCommit+':Bin'))) -ne $BinCommit){throw 'scope_gitlink'}
$rootScope=Get-AxScope $root $RootCommit $RootPaths;$binScope=Get-AxScope $bin $BinCommit $BinPaths
& $git init --bare --object-format=sha1 --initial-branch=axone_metadata $store|Out-Null
if($LASTEXITCODE){throw 'scope_store_init'}
Write-AxScopePack $root $rootScope.objects (Join-Path $out 'root-scope.pack')
Write-AxScopePack $bin $binScope.objects (Join-Path $out 'bin-scope.pack')
Import-AxScopePack (Join-Path $out 'root-scope.pack');Import-AxScopePack (Join-Path $out 'bin-scope.pack')
foreach($scope in @($rootScope,$binScope)){
    foreach($row in $scope.files){
        $actual=& $git -C $store rev-parse ($scope.commit+':'+$row.path)
        if($LASTEXITCODE -or $actual -ne $row.blob){throw 'scope_object_path'}
        & $git -C $store cat-file -e $row.blob
        if($LASTEXITCODE){throw 'scope_object_absent'}
    }
}
$all=@(@($rootScope.objects)+@($binScope.objects)|Sort-Object -Unique)
$package=Join-Path $out $PackageName
Write-AxScopePack $store $all $package
$value=[ordered]@{kind='axone_git_metadata_scope_transport';root_commit=$RootCommit;bin_commit=$BinCommit;
    object_count=$all.Count;root_files=$rootScope.files;bin_files=$binScope.files;
    pack=[ordered]@{name=[IO.Path]::GetFileName($package);bytes=(Get-Item -LiteralPath $package).Length;sha256=(Get-FileHash -LiteralPath $package).Hash.ToLowerInvariant()};
    complete_sdk_or_history_claimed=$false;models_executed=$false;published_history_rewritten=$false}
[IO.File]::WriteAllText((Join-Path $out 'scope.json'),($value|ConvertTo-Json -Depth 8)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
$value|ConvertTo-Json -Depth 8
