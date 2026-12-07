$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$native=$data+'\NativeChecks\bank-targeted13-4429c5d8-01'
$output=$data+'\Reviews\closed-native13-small-reading324-01'
if(Test-Path -LiteralPath $output){throw 'reading_not_fresh'}
function SmallJson([string]$path){
    $size=(Get-Item -LiteralPath $path).Length
    if($size -le 0 -or $size -gt 1048576){throw 'small_json_size'}
    return (([string](Get-Content -LiteralPath $path -Raw))|ConvertFrom-Json)
}
function FileRecord([string]$path){
    $size=(Get-Item -LiteralPath $path).Length
    if($size -gt 1048576){throw 'small_record_size'}
    return @{path=$path;bytes=$size;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$paths=@('result.json','gate-specification.json','source-protocol.json','native-gate\native.xml',
    'native-gate\process\result.json','native-gate\process\owned-process.json')
$before=@{}
foreach($name in $paths){$before[$name]=FileRecord ($native+'\'+$name)}
$result=SmallJson ($native+'\result.json')
$spec=SmallJson ($native+'\gate-specification.json')
$recipe=SmallJson ($native+'\source-protocol.json')
$process=SmallJson ($native+'\native-gate\process\result.json')
$identity=SmallJson ($native+'\native-gate\process\owned-process.json')
if(-not ($result.complete -and -not $result.native_checks_passed -and $result.expected_cases -eq 13 -and
    $result.source_commit -eq '4429c5d86a709e7a4d0b319f7756944dc9347958' -and $null -eq $result.selected_test_id)){throw 'terminal_native_shape'}
if(-not ($process.all_processes_closed -and -not $process.descendants_terminated -and
    $process.validity -eq 'valid' -and $process.returncode -eq 1 -and
    $process.runtime_provenance -eq 'loaded_files_captured' -and $process.cooperative_capture -eq 'completed')){throw 'native_not_closed'}
if($identity.pid -ne 704 -or $identity.creation_filetime -ne '134411209236500040' -or
    $process.process_times.creation_filetime -ne $identity.creation_filetime){throw 'native_identity'}
$expected=@($spec.expected_test_ids)
if($expected.Count -ne 13 -or @($expected|Select-Object -Unique).Count -ne 13 -or
    @((Compare-Object $expected @($recipe.expected_test_ids))).Count -ne 0){throw 'declared_inventory'}
$xmlPath=$native+'\native-gate\native.xml'
if($before['native-gate\native.xml'].sha256 -ne $result.gate.inventory.sha256){throw 'original_xml_hash'}
[xml]$xml=[string](Get-Content -LiteralPath $xmlPath -Raw)
$cases=@($xml.SelectNodes('//testcase'))
$ids=@();$failed=@()
foreach($case in $cases){
    if($case.status -ne 'run' -or $case.result -ne 'completed' -or $case.SelectSingleNode('skipped')){throw 'unfinished_case'}
    $id=([string]$case.classname)+'.'+([string]$case.name)
    $ids+=$id
    $errors=@($case.SelectNodes('failure|error'))
    if($errors.Count){$failed+=@{test_id=$id;assertion_count=$errors.Count;first_message=([string]$errors[0].message)}}
}
if($cases.Count -ne 13 -or @($ids|Select-Object -Unique).Count -ne 13 -or
    @((Compare-Object $expected $ids)).Count -ne 0 -or $failed.Count -ne 6 -or
    $xml.testsuites.tests -ne '13' -or $xml.testsuites.failures -ne '6' -or
    @((Compare-Object @($failed.test_id) @($result.gate.inventory.failed_test_ids))).Count -ne 0){throw 'independent_inventory_mismatch'}
foreach($name in $paths){$after=FileRecord ($native+'\'+$name);if($after.sha256 -ne $before[$name].sha256 -or $after.bytes -ne $before[$name].bytes){throw 'original_input_changed'}}
New-Item -ItemType Directory -Path $output|Out-Null
$proof=@{kind='axone_closed_native13_small_independent_reading';complete=$true;models_executed=$false;
    native_repeated=$false;tests=13;passed=7;failed=6;skipped=0;original_negative_outcome_preserved=$true;
    input_records=$before;failures=$failed;full_P8_accepted=$false}
$raw=($proof|ConvertTo-Json -Depth 6)+"`n"
if([Text.Encoding]::UTF8.GetByteCount($raw) -gt 1048576){throw 'small_output_size'}
[IO.File]::WriteAllText(($output+'\verification.json'),$raw,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{complete=$true;tests=13;passed=7;failed=6;models_executed=$false;verification=($output+'\verification.json')}|ConvertTo-Json -Compress
