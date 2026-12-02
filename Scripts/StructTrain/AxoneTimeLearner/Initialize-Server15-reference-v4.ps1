[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [string]$RootBranch = 'work/axone_timelearner/02-server-validation',
    [ValidatePattern('^work/axone_timelearner/[a-z0-9-]+$')][string]$ModuleWorkBranch = 'work/axone_timelearner/01-axon-lifecycle',
    [string]$CloneRoot = 'C:\Projects\nmsdk-axone-timelearner',
    [string]$ReferenceRoot = '',
    [string]$SupplementalReferenceRoot = 'C:\Projects\nmsdk-axone-timelearner',
    [string]$VcpkgRoot = 'C:\Projects\vcpkg-5cad',
    [string]$DataRoot = 'E:\Nmsdk-AxoneTimeLearner-Data',
    [Parameter(Mandatory=$true)][string]$EvidenceRoot,
    [Parameter(Mandatory=$true)][string]$ExpectedVolumeSerial
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Text.UTF8Encoding]::new($false)
if($env:COMPUTERNAME -ne 'AQUA3060') { throw 'Expected server .15 (AQUA3060).' }
$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='E:'"
if($disk.FileSystem -ne 'NTFS' -or $disk.VolumeSerialNumber -ne $ExpectedVolumeSerial) {
    throw 'Data volume identity/filesystem differs; inspect it before writing.'
}
$dataAbsolute = [IO.Path]::GetFullPath($DataRoot)
$evidenceAbsolute = [IO.Path]::GetFullPath($EvidenceRoot)
if(!$dataAbsolute.StartsWith('E:\',[StringComparison]::OrdinalIgnoreCase) -or
   !$evidenceAbsolute.StartsWith($dataAbsolute+'\',[StringComparison]::OrdinalIgnoreCase)) {
    throw 'Evidence must stay inside the declared E: data root.'
}
$null = [IO.Directory]::CreateDirectory($DataRoot)
$null = [IO.Directory]::CreateDirectory($EvidenceRoot)
$markerPath = Join-Path $DataRoot 'archive.root.json'
if(Test-Path -LiteralPath $markerPath) {
    $marker = Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if($marker.kind -ne 'nmsdk_axone_timelearner_data_root' -or
       $marker.schema_version -ne 1 -or $marker.volume_serial -ne $ExpectedVolumeSerial -or
       $marker.computer -ne $env:COMPUTERNAME -or $marker.authoritative_root -ne $dataAbsolute) {
        throw 'Existing data-root marker differs.'
    }
} else {
    $marker = [ordered]@{kind='nmsdk_axone_timelearner_data_root';schema_version=1;
        archive_id=[Guid]::NewGuid().ToString();computer=$env:COMPUTERNAME;
        authoritative_root=$dataAbsolute;volume_serial=$ExpectedVolumeSerial;
        file_system=$disk.FileSystem;share='\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data';
        created_utc=[DateTime]::UtcNow.ToString('o')}
    [IO.File]::WriteAllText($markerPath,($marker | ConvertTo-Json -Depth 5),[Text.UTF8Encoding]::new($false))
}
$statePath = Join-Path $EvidenceRoot 'initialization.json'
if(Test-Path -LiteralPath $statePath) { throw 'Use a fresh initialization evidence directory.' }
$state = [ordered]@{kind='axone_server15_initialization';schema_version=1;
    created_utc=[DateTime]::UtcNow.ToString('o');pid=$PID;computer=$env:COMPUTERNAME;
    clone_root=$CloneRoot;git_object_reference_root=$ReferenceRoot;supplemental_git_object_reference_root=$SupplementalReferenceRoot;
    data_root=$dataAbsolute;volume_serial=$ExpectedVolumeSerial;
    root_commit=$RootCommit;root_branch=$RootBranch;module_work_branch=$ModuleWorkBranch;vcpkg_commit='5cad485d1ddb649c8fa1022bf0b3908555e6e6ba';
    current_step='preflight';steps=@();completed=$false;error=$null}
function Save-State {
    $temporary = Join-Path $EvidenceRoot 'initialization.json.tmp'
    [IO.File]::WriteAllText($temporary,($state | ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $temporary -Destination $statePath -Force
}
Save-State
$git = 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
if(!(Test-Path -LiteralPath $git)) { throw 'Validated Visual Studio Git is missing.' }
$env:PATH = "$(Split-Path $git);C:\Qt\Tools\CMake_64\bin;C:\Qt\Tools\Ninja;$env:PATH"
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'Never'
$env:VCPKG_DISABLE_METRICS = '1'
$env:VCPKG_DOWNLOADS = Join-Path $DataRoot 'VcpkgDownloads'
$env:VCPKG_DEFAULT_BINARY_CACHE = Join-Path $DataRoot 'VcpkgCache'
$null = [IO.Directory]::CreateDirectory($env:VCPKG_DOWNLOADS)
$null = [IO.Directory]::CreateDirectory($env:VCPKG_DEFAULT_BINARY_CACHE)
function Native-Step([string]$Name,[string]$Executable,[string[]]$Arguments) {
    $state.current_step = $Name
    Save-State
    Write-Output "START $Name"
    $previousError = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $Executable @Arguments 2>&1 | ForEach-Object { $_.ToString() }
    $code = $LASTEXITCODE
    $ErrorActionPreference = $previousError
    $state.steps += [ordered]@{name=$Name;exit_code=$code;finished_utc=[DateTime]::UtcNow.ToString('o')}
    Save-State
    if($code) { throw "$Name failed: $code" }
    Write-Output "DONE $Name"
}
function Configure-Clone([string]$Directory) {
    Native-Step 'clone-longpaths' $git @('-C',$Directory,'config','--local','core.longpaths','true')
    Native-Step 'clone-exact-eol' $git @('-C',$Directory,'config','--local','core.autocrlf','false')
    Native-Step 'clone-no-recurse' $git @('-C',$Directory,'config','--local','submodule.recurse','false')
    Native-Step 'clone-no-fetch-recurse' $git @('-C',$Directory,'config','--local','fetch.recurseSubmodules','false')
    Native-Step 'clone-no-auto-gc' $git @('-C',$Directory,'config','--local','gc.auto','0')
    Native-Step 'clone-no-auto-maintenance' $git @('-C',$Directory,'config','--local','maintenance.auto','false')
}
function Sync-CachedRemoteRefs([string]$Directory,[string]$CachedRepository) {
    $rows=@(& $git -C $CachedRepository for-each-ref '--format=%(objectname) %(refname)' refs/remotes/origin/)
    if($LASTEXITCODE){throw 'Cached remote refs are unavailable'}
    $count=0
    foreach($row in $rows){
        if($row -notmatch '^([0-9a-f]{40}) (refs/remotes/origin/\S+)$'){throw 'Invalid cached remote ref'}
        # A private stage SDK needs its declared branch and base, not every
        # historical research branch. All referenced objects remain available
        # through the unchanged local object references; no history is rewritten.
        $allowedRefs=@('refs/remotes/origin/axone_timelearner',
            ('refs/remotes/origin/'+$RootBranch),('refs/remotes/origin/'+$ModuleWorkBranch),
            'refs/remotes/origin/develop','refs/remotes/origin/main','refs/remotes/origin/master')
        if($Matches[2] -in $allowedRefs){
            $ref=$Matches[2];$object=$Matches[1]
            Native-Step 'synchronize-cached-remote-ref' $git @('-C',$Directory,'update-ref',$ref,$object)
            ++$count
        }
    }
    if(!$count){throw 'Cached remote refs must not be empty'}
}
try {
    $null = [IO.Directory]::CreateDirectory('C:\Projects')
    if(!(Test-Path -LiteralPath $VcpkgRoot)) {
        Native-Step 'initialize-vcpkg-registry' $git @('init',$VcpkgRoot)
        Native-Step 'set-vcpkg-origin' $git @('-C',$VcpkgRoot,'remote','add','origin','https://github.com/microsoft/vcpkg.git')
        # Fetch the complete baseline snapshot, not a promisor/partial tree.
        Native-Step 'fetch-vcpkg-baseline' $git @('-C',$VcpkgRoot,'fetch','--depth','1','origin',$state.vcpkg_commit)
    }
    if(!(Test-Path -LiteralPath (Join-Path $VcpkgRoot '.git'))) { throw 'Existing vcpkg path is not a Git clone.' }
    Configure-Clone $VcpkgRoot
    Native-Step 'select-vcpkg' $git @('-C',$VcpkgRoot,'checkout','--detach',$state.vcpkg_commit)
    $vcpkgExecutable=Join-Path $VcpkgRoot 'vcpkg.exe'
    if(!(Test-Path -LiteralPath $vcpkgExecutable)){
        Push-Location $VcpkgRoot
        try { Native-Step 'bootstrap-vcpkg' $env:ComSpec @('/d','/c','bootstrap-vcpkg.bat -disableMetrics') }
        finally { Pop-Location }
    }
    $toolHash=(Get-FileHash -LiteralPath $vcpkgExecutable).Hash.ToLowerInvariant()
    if($toolHash -ne '191ee64b0887af80aad3eff6c5e888ab733d3ef2182885ed4747b4574c201834'){
        throw 'Pinned reference vcpkg executable differs'
    }
    $toolSignature=Get-AuthenticodeSignature -LiteralPath $vcpkgExecutable
    if($toolSignature.Status -ne 'Valid' -or $toolSignature.SignerCertificate.Subject -notmatch 'Microsoft Corporation'){
        throw 'Pinned vcpkg executable signature is invalid'
    }
    $state.vcpkg_executable_sha256=$toolHash
    Native-Step 'verified-vcpkg-version' $vcpkgExecutable @('version','--disable-metrics')

    $pythonDirectory = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python313'
    $python = Join-Path $pythonDirectory 'python.exe'
    if(!(Test-Path -LiteralPath $python)) {
        $state.current_step = 'install-python31317'
        Save-State
        $installerDirectory = Join-Path $DataRoot 'Installers'
        $null = [IO.Directory]::CreateDirectory($installerDirectory)
        $installer = Join-Path $installerDirectory 'python-3.13.17-amd64.exe'
        $installerUrl = 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe'
        $expectedHash = '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190'
        if(!(Test-Path -LiteralPath $installer)) {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri $installerUrl -OutFile $installer
        }
        $actualHash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
        if($actualHash -ne $expectedHash) { throw 'Official Python installer SHA256 differs.' }
        $signature = Get-AuthenticodeSignature -LiteralPath $installer
        if($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
            throw 'Python installer publisher/signature is not valid.'
        }
        $state.python_installer = [ordered]@{url=$installerUrl;sha256=$actualHash;
            signer=$signature.SignerCertificate.Subject;version='3.13.17'}
        Save-State
        $installerArguments = @('/quiet','/norestart','InstallAllUsers=0','PrependPath=0',
            'Include_launcher=0','Include_test=0','Include_doc=0','Include_tcltk=0','Include_pip=1',
            ('TargetDir="'+$pythonDirectory+'"'),'/log',('"'+(Join-Path $EvidenceRoot 'python-installer.log')+'"'))
        $process = Start-Process -FilePath $installer -ArgumentList $installerArguments -WindowStyle Hidden -Wait -PassThru
        $state.steps += [ordered]@{name='install-python31317';exit_code=$process.ExitCode;
            finished_utc=[DateTime]::UtcNow.ToString('o');restart_requested=($process.ExitCode -eq 3010)}
        Save-State
        if($process.ExitCode -notin @(0,3010)) { throw "Python installer failed: $($process.ExitCode)" }
    }
    if(!(Test-Path -LiteralPath $python)) { throw 'Installed Python 3.13 executable is missing.' }
    Native-Step 'python-version' $python @('--version')
    $state.python = $python

    if(!(Test-Path -LiteralPath $CloneRoot)) {
        $reference=@()
        if($ReferenceRoot){
            if(!(Test-Path -LiteralPath (Join-Path $ReferenceRoot '.git'))){throw 'Git object reference must be an existing SDK'}
            $reference=@('--reference-if-able',$ReferenceRoot)
            if($SupplementalReferenceRoot){$reference+=@('--reference-if-able',$SupplementalReferenceRoot)}
        }
        if($ReferenceRoot -and $SupplementalReferenceRoot){
            Native-Step 'clone-nmsdk-from-synchronized-cache' $git (@('-c','core.longpaths=true','clone','--shared','--no-checkout')+
                $reference+@('--branch','axone_timelearner',$SupplementalReferenceRoot,$CloneRoot))
            Native-Step 'preserve-sdk-origin' $git @('-C',$CloneRoot,'remote','set-url','origin','https://github.com/aicommunity/Nmsdk.git')
        }else{
            Native-Step 'clone-nmsdk' $git (@('-c','core.longpaths=true','clone','--filter=blob:none','--no-checkout')+
                $reference+@('--branch','axone_timelearner','https://github.com/aicommunity/Nmsdk.git',$CloneRoot))
        }
    }
    if(!(Test-Path -LiteralPath (Join-Path $CloneRoot '.git'))) { throw 'Existing SDK path is not a Git clone.' }
    Configure-Clone $CloneRoot
    if($ReferenceRoot -and $SupplementalReferenceRoot){Sync-CachedRemoteRefs $CloneRoot $SupplementalReferenceRoot}
    else{Native-Step 'fetch-sdk-branches' $git @('-C',$CloneRoot,'fetch','--no-recurse-submodules','origin')}
    & $git -C $CloneRoot show-ref --verify --quiet ('refs/heads/'+$RootBranch)
    if($LASTEXITCODE) {
        Native-Step 'select-sdk-work' $git @('-C',$CloneRoot,'switch','--create',$RootBranch,$RootCommit)
    } else {
        $previous = (& $git -C $CloneRoot rev-parse $RootBranch).Trim()
        if($previous -ne $RootCommit) {
            $active = @(Get-CimInstance Win32_Process | Where-Object {
                $_.Name -in @('cmake.exe','ninja.exe','cl.exe','vcpkg.exe','NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe','python.exe','pythonw.exe') -and $_.CommandLine -like '*nmsdk-axone*'
            })
            if($active.Count) { throw 'An SDK operation is still active; do not update its sources.' }
            if(@(& $git -C $CloneRoot status --porcelain --untracked-files=all).Count) { throw 'Existing SDK has local changes.' }
            & $git -C $CloneRoot merge-base --is-ancestor $previous $RootCommit
            if($LASTEXITCODE) { throw 'Existing SDK work branch is not an ancestor of the published revision.' }
        }
        Native-Step 'select-existing-sdk-work' $git @('-C',$CloneRoot,'switch',$RootBranch)
        if($previous -ne $RootCommit) {
            Native-Step 'advance-owned-sdk-work' $git @('-C',$CloneRoot,'-c','submodule.recurse=false','merge','--ff-only',$RootCommit)
        }
    }
    Native-Step 'track-sdk-work' $git @('-C',$CloneRoot,'branch',('--set-upstream-to=origin/'+$RootBranch),$RootBranch)
    $actual = (& $git -C $CloneRoot rev-parse HEAD).Trim()
    if($LASTEXITCODE -or $actual -ne $RootCommit) { throw 'Published SDK work branch moved; use a newly declared attempt.' }
    $moduleRows = & $git -C $CloneRoot config -f .gitmodules --get-regexp '^submodule\..*\.path$'
    if($LASTEXITCODE) { throw 'Submodule inventory is missing.' }
    foreach($row in $moduleRows) {
        if($row -notmatch '^submodule\.(.+)\.path\s+(.+)$') { throw 'Unexpected submodule inventory row.' }
        $name = $Matches[1]
        $relative = $Matches[2]
        $url = (& $git -C $CloneRoot config -f .gitmodules --get ("submodule."+$name+".url")).Trim()
        if($LASTEXITCODE) { throw 'Missing submodule URL.' }
        $url = $url -replace '^git@github.com:','https://github.com/'
        $target = Join-Path $CloneRoot $relative
        $entry = (& $git -C $CloneRoot ls-tree HEAD -- $relative)
        if($entry -notmatch '^160000 commit ([0-9a-f]{40})\s') { throw 'Missing pinned submodule gitlink.' }
        $pinned = $Matches[1]
        Native-Step 'register-module-url' $git @('-C',$CloneRoot,'config',("submodule."+$name+".url"),$url)
        if(!(Test-Path -LiteralPath (Join-Path $target '.git'))) {
            $reference=@()
            if($ReferenceRoot){
                $moduleReference=Join-Path $ReferenceRoot $relative
                if(!(Test-Path -LiteralPath (Join-Path $moduleReference '.git'))){throw 'Git object reference module is missing'}
                $reference=@('--reference-if-able',$moduleReference)
                if($SupplementalReferenceRoot){$reference+=@('--reference-if-able',(Join-Path $SupplementalReferenceRoot $relative))}
            }
            if($ReferenceRoot -and $SupplementalReferenceRoot){
                $cached=Join-Path $SupplementalReferenceRoot $relative
                if(!(Test-Path -LiteralPath (Join-Path $cached '.git'))){throw 'Synchronized source cache module is missing'}
                Native-Step ("clone-from-cache-"+$name) $git (@('-c','core.longpaths=true','clone','--shared','--no-checkout')+$reference+@($cached,$target))
                Native-Step 'preserve-module-origin' $git @('-C',$target,'remote','set-url','origin',$url)
            }else{
                Native-Step ("clone-"+$name) $git (@('-c','core.longpaths=true','clone','--filter=blob:none','--no-checkout')+$reference+@($url,$target))
            }
        }
        Configure-Clone $target
        if($ReferenceRoot -and $SupplementalReferenceRoot){Sync-CachedRemoteRefs $target (Join-Path $SupplementalReferenceRoot $relative)}
        else{Native-Step ('fetch-'+$name) $git @('-C',$target,'fetch','--no-recurse-submodules','origin')}
        if($relative -eq 'Bin') {
            Native-Step 'bin-sparse-init' $git @('-C',$target,'sparse-checkout','init','--cone','--sparse-index')
            Native-Step 'bin-source-scope' $git @('-C',$target,'sparse-checkout','set','ClDesc','WatchPresets',
                'WatchTemplates','Styles','CodeTemplates','HardwareCatalog',
                'Configs/SpikeSamples/StructTrain/AxoneTimeLearner')
        }
        Native-Step ("pin-"+$name) $git @('-C',$target,'checkout','--detach',$pinned)
        if($relative -in @('Bin','Rdk','Libraries/Nmsdk-PulseLib')) {
            & $git -C $target show-ref --verify --quiet refs/heads/axone_timelearner
            if($LASTEXITCODE) {
                Native-Step 'create-module-base' $git @('-C',$target,'branch','axone_timelearner','origin/axone_timelearner')
            }
                $work = $ModuleWorkBranch
                & $git -C $target show-ref --verify --quiet ('refs/heads/'+$work)
                if($LASTEXITCODE) {
                    Native-Step 'select-prepared-module' $git @('-C',$target,'switch','--create',$work,$pinned)
                } else {
                    $previousModule = (& $git -C $target rev-parse $work).Trim()
                    & $git -C $target merge-base --is-ancestor $previousModule $pinned
                    if($LASTEXITCODE) { throw 'Existing module work branch is not an ancestor of the pinned source.' }
                    Native-Step 'select-existing-module-work' $git @('-C',$target,'switch',$work)
                    if($previousModule -ne $pinned) {
                        Native-Step 'advance-owned-module-work' $git @('-C',$target,'merge','--ff-only',$pinned)
                    }
                }
                Native-Step 'track-prepared-module' $git @('-C',$target,'branch',
                    ('--set-upstream-to=origin/'+$work),$work)
            if((& $git -C $target rev-parse HEAD).Trim() -ne $pinned) { throw 'Prepared module branch differs from root gitlink.' }
        }
    }
    Native-Step 'absorb-submodule-gitdirs' $git @('-C',$CloneRoot,'submodule','absorbgitdirs')
    Native-Step 'initialize-nested-links' $git @('-C',$CloneRoot,'-c','core.longpaths=true',
        '-c','url.https://github.com/.insteadOf=git@github.com:','submodule','update','--init','--recursive')
    $status = @(& $git -C $CloneRoot status --porcelain --untracked-files=all)
    if($LASTEXITCODE -or $status.Count) { throw 'Initialized SDK is not clean.' }
    $state.submodules = @(& $git -C $CloneRoot submodule status --recursive)
    if($LASTEXITCODE -or @($state.submodules | Where-Object {$_ -match '^[+-U]'}).Count) { throw 'Submodule closure is not exact.' }
    $state.current_step = 'complete'
    $state.completed = $true
    Save-State
} catch {
    $state.error = $_.ToString()
    $state.finished_utc = [DateTime]::UtcNow.ToString('o')
    Save-State
    throw
}
$state.finished_utc = [DateTime]::UtcNow.ToString('o')
Save-State
Write-Output ([ordered]@{completed=$state.completed;root_commit=$state.root_commit;step_count=@($state.steps).Count;data_root=$state.data_root;evidence=$statePath} | ConvertTo-Json -Compress)
