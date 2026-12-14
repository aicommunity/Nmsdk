$ErrorActionPreference='Stop'
$aliasPath='C:\Projects\nmsdk-axone-sdks\686dbaf1'
$targetPath='C:\Projects\nmsdk-axone-sdks\p8-longwall516-01'
if($env:COMPUTERNAME -ne 'MINIPC' -or $env:USERNAME -ine 'user'){throw 'declared actual User on MINIPC only'}
if([IO.Path]::GetFullPath($aliasPath) -ne $aliasPath -or [IO.Path]::GetFullPath($targetPath) -ne $targetPath -or
 (Split-Path $aliasPath) -ne 'C:\Projects\nmsdk-axone-sdks' -or (Test-Path -LiteralPath $aliasPath) -or
 !(Test-Path -LiteralPath (Join-Path $targetPath '.git'))){throw 'fresh exact own alias and existing private SDK'}
$item=New-Item -ItemType Junction -Path $aliasPath -Target $targetPath
if($item.LinkType -ne 'Junction'){throw 'actual junction required'}
@{complete=$true;path=$aliasPath;target=$targetPath;link_type=$item.LinkType;execution_SDK_unchanged=$true;
 compiled_fixture_path_only=$true;original_686_commit_attested=$false}|ConvertTo-Json -Compress
