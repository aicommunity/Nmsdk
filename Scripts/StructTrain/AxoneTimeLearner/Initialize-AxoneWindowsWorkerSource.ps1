[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
 [Parameter(Mandatory=$true)][string]$SourceBranch,
 [ValidatePattern('^[0-9]{2}$')][string]$Attempt='01',
 [switch]$FrozenSdk
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -notin @('MINIPC','RYZEN7-5825U')){throw 'Declared additional AX worker required'}
$git='C:\Program Files\Git\cmd\git.exe'
$env:GIT_TERMINAL_PROMPT='0';$env:GCM_INTERACTIVE='Never'
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$out=Join-Path $env:LOCALAPPDATA ("Nmsdk-AxoneTimeLearner\Bootstrap\source-copy-$Attempt")
$destination='C:\Projects\nmsdk-axone-timelearner\184-root'
if($FrozenSdk){$destination=Join-Path 'C:\Projects\nmsdk-axone-sdks' $RootCommit.Substring(0,8)}
if((Test-Path -LiteralPath $out) -or (Test-Path -LiteralPath $destination)){throw 'Fresh AX worker source/output required'}
$null=New-Item -ItemType Directory -Path $out
$state=[ordered]@{kind='axone_windows_worker_source_copy';schema_version=1;computer=$env:COMPUTERNAME;
 root_commit=$RootCommit;source_branch=$SourceBranch;destination=$destination;
 started_utc=[DateTime]::UtcNow.ToString('o');user=[Security.Principal.WindowsIdentity]::GetCurrent().Name;
 process_id=$PID;source_complete=$false;finished=$false;models_executed=$false;
 compiler_executed=$false;scientific_execution_authorized=$false;frozen_sdk=[bool]$FrozenSdk;share_access=$null;steps=@();error=$null}
function Save-State {[IO.File]::WriteAllText((Join-Path $out 'result.json'),($state|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))}
function Git-Step([string]$Name,[string[]]$Arguments){
 $log=('{0:d3}-{1}.log' -f $state.steps.Count,$Name)
 $previous=$ErrorActionPreference;$ErrorActionPreference='Continue'
 & $git @Arguments 2>&1 | ForEach-Object {$_.ToString()} | Out-File -LiteralPath (Join-Path $out $log) -Encoding utf8
 $code=$LASTEXITCODE;$ErrorActionPreference=$previous
 $state.steps+=@{name=$Name;exit_code=$code;log=$log};Save-State
 if($code){throw "AX source step failed: $Name ($code)"}
}
function Configure-PrivateRepo([string]$Path){
 foreach($pair in @(@('core.longpaths','true'),@('core.autocrlf','false'),@('submodule.recurse','false'),@('fetch.recurseSubmodules','false'))){
  Git-Step ('config-'+($pair[0]-replace '\.','-')) @('-C',$Path,'config','--local',$pair[0],$pair[1])
 }
}
Save-State
try {
 # Run with the interactive user's token so its existing Y: mapping is visible.
 $share=[ordered]@{drive='Y:';readable=$false;writable=$false;error=$null}
 try {
  $raw=[IO.File]::ReadAllText('Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json')
  $marker=$raw|ConvertFrom-Json
  if($marker.archive_id -ne '7d37d9df-beda-4bdd-9cc2-7068e364f154' -or $marker.volume_serial -ne 'CC129017' -or
     $marker.computer -ne 'AQUA3060'){throw 'Shared AX archive identity differs'}
  $share.readable=$true;$share.archive_id=$marker.archive_id;$share.volume_serial=$marker.volume_serial
  $drive=Get-PSDrive -Name Y -ErrorAction SilentlyContinue
  if($drive){$share.mapping=@{root=$drive.Root;display_root=$drive.DisplayRoot}}
  $exchange="Y:\Nmsdk-AxoneTimeLearner-Exchange\Workers\$env:COMPUTERNAME\source-copy-$Attempt"
  if(Test-Path -LiteralPath $exchange){throw 'Fresh AX exchange proof required'}
  $null=New-Item -ItemType Directory -Path $exchange
  $proof=($state.computer+' '+$RootCommit)
  [IO.File]::WriteAllText((Join-Path $exchange 'access.txt'),$proof,[Text.UTF8Encoding]::new($false))
  if([IO.File]::ReadAllText((Join-Path $exchange 'access.txt')) -ne $proof){throw 'AX exchange readback differs'}
  $share.writable=$true;$share.exchange=$exchange
 } catch {$share.error=$_.Exception.Message}
 $state.share_access=$share;Save-State
 Git-Step 'clone-root' @('-c','core.longpaths=true','clone','--filter=blob:none','--depth','1','--single-branch',
  '--branch',$SourceBranch,'--no-checkout','https://github.com/aicommunity/Nmsdk.git',$destination)
 Configure-PrivateRepo $destination
 Git-Step 'root-sparse-init' @('-C',$destination,'sparse-checkout','init','--cone')
 Git-Step 'root-source-scope' @('-C',$destination,'sparse-checkout','set','App','GUI','LLM','Deploy','Installers',
  'Samples','Scripts','Tests','cmake','vcpkg-overlay-ports','vcpkg-overlay-triplets',
  'Docs/StructTrain/AxoneTimeLearner','Libraries','Rdk','Bin')
 Git-Step 'fetch-exact-root' @('-C',$destination,'fetch','--no-recurse-submodules','--depth','1','origin',$RootCommit)
 Git-Step 'select-exact-root' @('-C',$destination,'checkout','--detach',$RootCommit)
 $actual=(& $git -C $destination rev-parse HEAD).Trim()
 if($LASTEXITCODE -or $actual -ne $RootCommit){throw 'AX worker source revision differs'}
 $rows=@(& $git -C $destination config -f .gitmodules --get-regexp '^submodule\..*\.path$')
 if($LASTEXITCODE -or $rows.Count -ne 7){throw 'Expected seven AX source modules'}
 foreach($row in $rows){
  if($row -notmatch '^submodule\.(.+)\.path\s+(.+)$'){throw 'Invalid module entry'}
  $name=$Matches[1];$relative=$Matches[2];$target=Join-Path $destination $relative
  if($relative -notin @('Rdk','Bin','Libraries/Nmsdk-PulseLib','Libraries/Nmsdk-MotionControlLib',
    'Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib')){throw 'Unexpected module path'}
  $url=(& $git -C $destination config -f .gitmodules --get ("submodule.$name.url")).Trim()
  if($LASTEXITCODE){throw 'Module URL unavailable'}
  $url=$url -replace '^git@github.com:','https://github.com/'
  $tree=(& $git -C $destination ls-tree HEAD -- $relative)
  if($LASTEXITCODE -or $tree -notmatch '^160000 commit ([0-9a-f]{40})\s'){throw 'Missing exact module gitlink'}
  $pinned=$Matches[1];$label=$relative-replace '[/\\]','-'
  Git-Step ('register-'+$label) @('-C',$destination,'config',"submodule.$name.url",$url)
  Git-Step ('clone-'+$label) @('-c','core.longpaths=true','clone','--filter=blob:none','--depth','1','--no-checkout',$url,$target)
  Configure-PrivateRepo $target
  Git-Step ('fetch-'+$label) @('-C',$target,'fetch','--no-recurse-submodules','--depth','1','origin',$pinned)
  if($relative -eq 'Bin'){
   Git-Step 'bin-sparse-init' @('-C',$target,'sparse-checkout','init','--cone')
   Git-Step 'bin-source-scope' @('-C',$target,'sparse-checkout','set','ClDesc','WatchPresets','WatchTemplates',
    'Styles','CodeTemplates','HardwareCatalog','Configs/SpikeSamples/StructTrain/AxoneTimeLearner')
  }
  Git-Step ('pin-'+$label) @('-C',$target,'checkout','--detach',$pinned)
 }
 Git-Step 'absorb-module-gitdirs' @('-C',$destination,'submodule','absorbgitdirs')
 $modules=@(& $git -C $destination submodule status --recursive)
 if($LASTEXITCODE -or $modules.Count -ne 7 -or @($modules|Where-Object {$_ -match '^[+-U]'}).Count){throw 'AX source module closure differs'}
 $dirty=@(& $git -C $destination status --porcelain --untracked-files=all)
 if($LASTEXITCODE -or $dirty.Count){throw 'AX source working tree is not clean'}
 $state.modules=$modules;$state.source_complete=$true
} catch {$state.error=$_.Exception.Message}
finally {$state.finished=$true;$state.finished_utc=[DateTime]::UtcNow.ToString('o');Save-State}
if(!$state.source_complete){exit 1}
