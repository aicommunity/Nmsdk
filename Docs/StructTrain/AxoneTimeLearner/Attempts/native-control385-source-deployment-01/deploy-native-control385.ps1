$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$control='C:\Projects\nmsdk-axone-control'
$upload=Join-Path $control 'native-control385-upload-01'
$manifest=Join-Path $upload 'payload.json'
if((Get-Item -LiteralPath $manifest).Length -ne 6342 -or (Get-FileHash -LiteralPath $manifest).Hash.ToLowerInvariant() -ne '618bd588a3ee11c7aa7c11b42339b007fe1c85e61923537979daac24b045b214'){throw 'payload manifest transport'}
$v=[IO.File]::ReadAllText($manifest)|ConvertFrom-Json
if($v.root_commit -ne '1c567e6f5ca0e740cd3cc1dcb4f56a46e669dcee' -or $v.bin_commit -ne 'b69eae399e452fdff5b6491659d9e1bd11754526'){throw 'payload identity'}
$folders=@{artifact383='native-control385-artifact383-source-01';native384='native-control385-native384-source-01';qualification385='native-control385-source-01'}
foreach($row in $v.files){$path=[IO.Path]::GetFullPath((Join-Path $upload $row.name));if(!$path.StartsWith($upload+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'payload scope'};if((Get-Item -LiteralPath $path).Length -ne $row.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $row.sha256){throw 'payload bytes'}}
foreach($role in $v.roles){if($folders[$role.id] -ne $role.folder){throw 'role scope'};if(Test-Path -LiteralPath (Join-Path $control $role.folder)){throw 'fresh qualification source required'}}
$entry=Join-Path $control 'qualify-native-control385.py'
$task='AX385-Native-Control-Source-Qualification-n15-01'
foreach($name in @('arbor-artifacts383-source-01','arbor-native384-source-01','native-control385-owner-01','native-control385-output-01','native-control385-job-01')){if(Test-Path -LiteralPath (Join-Path $control $name)){throw 'actual or qualification attempt already exists'}}
if((Test-Path -LiteralPath $entry) -or (Test-Path -LiteralPath (Join-Path $control ($task+'.ps1'))) -or (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue)){throw 'fresh entry/task required'}
$deployed=@()
foreach($role in $v.roles){
 $src=Join-Path $upload $role.id;$dst=Join-Path $control $role.folder
 New-Item -ItemType Directory -Path $dst|Out-Null
 foreach($file in @(Get-ChildItem -LiteralPath $src -File)){[IO.File]::Copy($file.FullName,(Join-Path $dst $file.Name),$false)}
 $descriptor=Join-Path $dst 'source.json'
 if((Get-Item -LiteralPath $descriptor).Length -ne $role.descriptor.bytes -or (Get-FileHash -LiteralPath $descriptor).Hash.ToLowerInvariant() -ne $role.descriptor.sha256){throw 'descriptor changed'}
 $deployed+=[pscustomobject]@{role=$role.id;directory=$dst;descriptor=$role.descriptor;entry_record=$role.entry_record}
}
$own=Join-Path $control 'native-control385-source-01'
[IO.File]::Copy((Join-Path $own 'qualify-native-control385.py'),$entry,$false)
$validation=@(& (Join-Path $own 'Register-AxoneOwnedPipeline.ps1') -SourceDirectory $own -Entry 'qualify-native-control385.py' -TaskName $task -ValidateOnly)
if($LASTEXITCODE){throw 'wrapper validate failed'}
$validated=($validation -join [char]10)|ConvertFrom-Json
if(!$validated.complete -or $validated.formatted_wrapper_parser_errors -ne 0 -or $validated.task_registered){throw 'wrapper observation invalid'}
$nativePolicy=[IO.File]::ReadAllText((Join-Path $control 'native-control385-native384-source-01\protocol.json'))|ConvertFrom-Json
if(!$nativePolicy.source_only -or $nativePolicy.runtime_execution_allowed -or $null -ne $nativePolicy.runtime_manifest){throw 'disabled recipe changed'}
$receipt=[ordered]@{kind='axone_native_control385_source_deployment';schema_version=1;complete=$true;utc=[DateTime]::UtcNow.ToString('o');computer=$env:COMPUTERNAME;root_commit=$v.root_commit;bin_commit=$v.bin_commit;payload_record=@{bytes=6342;sha256='618bd588a3ee11c7aa7c11b42339b007fe1c85e61923537979daac24b045b214'};deployed=$deployed;formatted_wrapper_parser_errors=0;task_registered=$false;source_probes_executed=$false;models_executed=$false;compiler_executed=$false;native_executed=$false;actual_production_source_paths_created=$false;disabled_native_recipe_preserved=$true}
$dest=Join-Path $upload 'deployment-verification.json'
if(Test-Path -LiteralPath $dest){throw 'deployment receipt exists'}
[IO.File]::WriteAllText($dest,(($receipt|ConvertTo-Json -Depth 6)+[char]10),[Text.UTF8Encoding]::new($false))
[pscustomobject]@{complete=$true;root=$v.root_commit;wrapperParserErrors=0;taskRegistered=$false;proofBytes=(Get-Item -LiteralPath $dest).Length;proofSha=(Get-FileHash -LiteralPath $dest).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
