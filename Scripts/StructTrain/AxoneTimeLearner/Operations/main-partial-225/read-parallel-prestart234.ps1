$ErrorActionPreference='Stop';$ctl='C:\Projects\nmsdk-axone-control';$node=$env:COMPUTERNAME.ToUpperInvariant()
$tag=if($node -eq 'AQUA3060'){'n15'}elseif($node -eq 'MINIPC'){'n08'}elseif($node -eq 'RYZEN7-5825U'){'n14'}else{throw 'Wrong node'}
$roots=if($tag -eq 'n15'){@('b80d969b','63e99adf')}else{@('b80d969b')}
$out=Join-Path $ctl ('parallel-prestart234-'+$tag+'-01.json');if(Test-Path -LiteralPath $out){throw 'Evidence already exists'}
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$f=$s.GetFolder('\');$rows=@()
foreach($root in $roots){$name='AX233-First-Ten-Control-V2-'+$root+'-01';$t=$f.GetTask($name);$err=Join-Path $ctl ($name+'.stderr.log');$text=[IO.File]::ReadAllText($err)
 $stage=Join-Path 'C:\Projects\nmsdk-axone-staging' ('qc-'+$root+'-'+$tag+'-group-01-parallel-metadata-v2');$reg=Join-Path $ctl ('qc-'+$root+'-'+$tag+'-group-01-parallel-metadata-v2')
 if($t.State -ne 3 -or $t.LastTaskResult -ne 1 -or $text -notmatch 'qualified_axone_runtime_control_group_serial_all_samples' -or (Test-Path -LiteralPath $stage) -or (Test-Path -LiteralPath $reg)){throw 'Not a proven pre-group failure'}
 $rows+=@{task=$name;state=[int]$t.State;last_result=[int]$t.LastTaskResult;stderr_path=$err;stderr=$text;stderr_sha256=(Get-FileHash -LiteralPath $err -Algorithm SHA256).Hash.ToLowerInvariant();group_stage_absent=$true;group_registry_absent=$true;compiled_root_short=$root}
}
$v=@{kind='axone_actual_parallel_control_prestart_failures';execution_node=$node;complete=$true;models_executed=$false;tasks=$rows}
[IO.File]::WriteAllText($out,(($v|ConvertTo-Json -Depth 7)+[Environment]::NewLine),[Text.UTF8Encoding]::new($false));Write-Output $out
