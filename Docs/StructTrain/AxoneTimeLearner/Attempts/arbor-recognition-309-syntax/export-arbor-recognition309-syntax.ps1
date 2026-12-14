$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'server15_only'}
$ctl='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$out=Join-Path $ctl 'arbor-recognition309-syntax-receipt-01'
if(Test-Path -LiteralPath $out){throw 'fresh_receipt_required'}
$paths=[ordered]@{'export-arbor-recognition309-syntax.ps1'=$PSCommandPath}
$snapshots=@{};$owners=@()
foreach($tag in @('01','02')){
 $folder=Join-Path $data ('Reviews\arbor-recognition309-source-'+$tag)
 $proof=Join-Path $folder 'verification.json';$loaded=$false
 for($retry=0;$retry -lt 50;$retry++){
  if((Get-Item -LiteralPath $proof).Length -gt 1MB){throw 'proof_size_budget'}
  try{$raw=[IO.File]::ReadAllBytes($proof);$value=[Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json;$loaded=$true;break}catch{Start-Sleep -Milliseconds 20}
 }
 if(-not $loaded -or $value.syntax.Count -ne 2 -or @($value.syntax|Where-Object {$_.returncode -ne 0}).Count -ne 0 -or $value.models_executed -or $value.native_tests_executed){throw 'two_compiler_outputs_required'}
 if(($tag -eq '01' -and $value.native_fixture_count -ne 33) -or ($tag -eq '02' -and $value.native_fixture_count -ne 34)){throw 'source_revision_scope'}
 $name=$tag+'-verification-snapshot.json';$snapshots[$name]=$raw;$paths[$name]=$proof
 $paths[$tag+'-source.json']=Join-Path $ctl ('arbor-recognition309-source-'+$tag+'\source.json')
 foreach($pair in @(@('request.json','request.json'),@('process.json','owned-process.json'),@('limits-before.json','limits-before-exec.json'))){
  $paths[$tag+'-'+$pair[0]]=Join-Path $data ('Reviews\arbor-recognition309-job-'+$tag+'\'+$pair[1])
 }
 foreach($unit in @('AxoneArborRecognitionCapture','Test_PulseLib_AxoneNativeProbe')){
  foreach($file in @('syntax.json','syntax.rsp','syntax.cmd','stdout.log','stderr.log')){
   $paths[$tag+'-'+$unit+'-'+$file]=Join-Path $folder ($unit+'\'+$file)
  }
 }
 $identity=[IO.File]::ReadAllText($paths[$tag+'-process.json'])|ConvertFrom-Json
 $process=Get-Process -Id $identity.pid -ErrorAction SilentlyContinue
 $same=$false;if($process){$same=([string]$process.StartTime.ToUniversalTime().ToFileTimeUtc() -eq [string]$identity.creation_filetime)}
 $owners += [ordered]@{attempt=$tag;pid=$identity.pid;creation_filetime=$identity.creation_filetime;same_kernel_process_live=$same;source_owner_accepted=$false}
}
foreach($path in $paths.Values){if((Get-Item -LiteralPath $path).Length -gt 1MB){throw 'per_file_budget'}}
New-Item -ItemType Directory -Path $out|Out-Null
$rows=@();$total=0
foreach($name in $paths.Keys){
 $path=$paths[$name];$snapshot=$snapshots.ContainsKey($name)
 if($snapshot){$raw=$snapshots[$name]}else{$raw=[IO.File]::ReadAllBytes($path)}
 $total+=$raw.Length;if($total -gt 4MB){throw 'total_budget'}
 $target=Join-Path $out $name;[IO.File]::WriteAllBytes($target,$raw)
 $sha=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
 if(-not $snapshot -and (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $sha){throw 'closed_file_changed'}
 $rows += [ordered]@{name=$name;source=$path;bytes=$raw.Length;sha256=$sha;live_document_snapshot=$snapshot}
}
$value=[ordered]@{kind='axone_arbor_recognition309_closed_compiler_output_snapshots';observed_utc=[DateTime]::UtcNow.ToString('o');files=$rows;total_bytes=$total;owners=$owners;Msvc_Zs_units_per_revision=2;latest_native_fixture_count=34;source_owner_closure_attested=$false;runtime_linked=$false;models_executed=$false;native_tests_executed=$false;full_P8_accepted=$false}
$manifest=Join-Path $out 'manifest.json'
[IO.File]::WriteAllText($manifest,(($value|ConvertTo-Json -Depth 5)+[char]10),[Text.UTF8Encoding]::new($false))
[ordered]@{files=$rows.Count;total_bytes=$total;manifest_bytes=(Get-Item -LiteralPath $manifest).Length;manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Compress
