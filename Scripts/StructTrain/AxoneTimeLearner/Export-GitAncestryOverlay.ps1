param(
 [Parameter(Mandatory=$true)][string]$RootRepository,
 [Parameter(Mandatory=$true)][string]$BinRepository,
 [Parameter(Mandatory=$true)][string]$OutputDirectory,
 [string]$RootHead='4683d09e347a2fcbfe3e8cdf60458204e24365ba',
 [string]$RootAncestor='746171d0de46eba27c8c367fe99273c4753fc139',
 [string]$BinHead='fade7f5a20c4a4639faeb7018530a42a3926343a',
 [string]$BinAncestor='0132b37421544ea1f650c7c05c2cb4e25d73e745'
)
$ErrorActionPreference='Stop'
$git=(Get-Command git).Source
if(Test-Path -LiteralPath $OutputDirectory){throw 'ancestry_overlay_fresh_output'}
[IO.Directory]::CreateDirectory($OutputDirectory)|Out-Null
$empty=Join-Path $OutputDirectory 'empty-shallow'
[IO.File]::WriteAllBytes($empty,[byte[]]@())
function New-GitProcess([string[]]$Arguments,[hashtable]$Environment=@{}){
 $si=[Diagnostics.ProcessStartInfo]::new();$si.FileName=$git;$si.UseShellExecute=$false;$si.CreateNoWindow=$true
 $si.RedirectStandardInput=$true;$si.RedirectStandardOutput=$true;$si.RedirectStandardError=$true
 foreach($arg in $Arguments){$si.ArgumentList.Add($arg)}
 foreach($key in @('GIT_DIR','GIT_COMMON_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_SHALLOW_FILE','GIT_GRAFT_FILE')){$null=$si.Environment.Remove($key)}
 $si.Environment['GIT_CONFIG_NOSYSTEM']='1';$si.Environment['GIT_CONFIG_GLOBAL']='NUL'
 $si.Environment['GIT_NO_LAZY_FETCH']='1';$si.Environment['GIT_NO_REPLACE_OBJECTS']='1';$si.Environment['GIT_OPTIONAL_LOCKS']='0'
 foreach($key in $Environment.Keys){$si.Environment[$key]=$Environment[$key]}
 return [Diagnostics.Process]::Start($si)
}
function Invoke-GitText([string[]]$Arguments,[hashtable]$Environment=@{},[int[]]$Allowed=@(0)){
 $process=New-GitProcess $Arguments $Environment;$process.StandardInput.Close()
 $stdout=$process.StandardOutput.ReadToEndAsync();$stderr=$process.StandardError.ReadToEndAsync()
 $process.WaitForExit();$value=$stdout.Result
 if($value.Length -gt 1MB -or $process.ExitCode -notin $Allowed){throw ('ancestry_git_failure '+$stderr.Result)}
 return @{text=$value.Trim();exit_code=$process.ExitCode}
}
function Get-Record([string]$Path){
 return @{name=[IO.Path]::GetFileName($Path);bytes=(Get-Item -LiteralPath $Path).Length;sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()}
}
$rows=@();$checks=@()
foreach($scope in @(@{name='root';repo=$RootRepository;head=$RootHead;ancestor=$RootAncestor},@{name='Bin';repo=$BinRepository;head=$BinHead;ancestor=$BinAncestor})){
 foreach($oid in @($scope.head,$scope.ancestor)){if($oid -notmatch '^[0-9a-f]{40}$'){throw 'ancestry_exact_OID'}}
 $prefix=@('-C',$scope.repo,('--work-tree='+$scope.repo))
 $null=Invoke-GitText ($prefix+@('merge-base','--is-ancestor',$scope.ancestor,$scope.head))
 $commits=@((Invoke-GitText ($prefix+@('rev-list',$scope.head))).text -split '\r?\n')
 if($commits.Count -lt 2 -or $commits.Count -gt 20000 -or $scope.ancestor -notin $commits){throw 'ancestry_commit_roster'}
 $trees=@((Invoke-GitText ($prefix+@('rev-parse',($scope.head+'^{tree}')))).text,(Invoke-GitText ($prefix+@('rev-parse',($scope.ancestor+'^{tree}')))).text)
 $objects=@(@($commits)+@($trees)|Sort-Object -Unique)
 if(@($objects|Where-Object{$_ -notmatch '^[0-9a-f]{40}$'}).Count){throw 'ancestry_object_OID'}
 $list=Join-Path $OutputDirectory ($scope.name+'-objects.oids')
 [IO.File]::WriteAllText($list,($objects -join [char]10)+[char]10,[Text.UTF8Encoding]::new($false))
 $pack=Join-Path $OutputDirectory ($scope.name+'-history.pack')
 $process=New-GitProcess ($prefix+@('pack-objects','--stdout','--no-reuse-delta','--no-reuse-object'))
 $stderr=$process.StandardError.ReadToEndAsync();$input=[IO.File]::ReadAllText($list)
 $stream=[IO.File]::Open($pack,'CreateNew','Write')
 try{
  $copy=$process.StandardOutput.BaseStream.CopyToAsync($stream)
  $process.StandardInput.Write($input);$process.StandardInput.Close()
  $null=$copy.GetAwaiter().GetResult();$process.WaitForExit()
  if($process.ExitCode){throw $stderr.Result}
 }finally{$stream.Dispose()}
 if((Get-Item -LiteralPath $pack).Length -gt 8MB){throw 'ancestry_metadata_packet_budget'}
 $receiver=Join-Path $OutputDirectory ($scope.name+'-isolated.git')
 $null=Invoke-GitText @('init','--bare','--template=',$receiver)
 $process=New-GitProcess @('--git-dir',$receiver,'index-pack','--stdin')
 $stdout=$process.StandardOutput.ReadToEndAsync();$stderr=$process.StandardError.ReadToEndAsync()
 $inputStream=[IO.File]::OpenRead($pack)
 try{$inputStream.CopyTo($process.StandardInput.BaseStream)}finally{$inputStream.Dispose();$process.StandardInput.Close()}
 $process.WaitForExit();if($process.ExitCode){throw $stderr.Result}
 $null=Invoke-GitText @('--git-dir',$receiver,'update-ref','HEAD',$scope.head)
 [IO.File]::WriteAllText((Join-Path $receiver 'shallow'),$scope.head+[char]10,[Text.UTF8Encoding]::new($false))
 $oldShallow=Get-Record (Join-Path $receiver 'shallow')
 $blocked=Invoke-GitText @('--git-dir',$receiver,'merge-base','--is-ancestor',$scope.ancestor,$scope.head) @{} @(1)
 $override=@{GIT_SHALLOW_FILE=$empty}
 $null=Invoke-GitText @('--git-dir',$receiver,'merge-base','--is-ancestor',$scope.ancestor,$scope.head) $override
 $depth=(Invoke-GitText @('--git-dir',$receiver,'rev-parse','--is-shallow-repository') $override).text
 # Git can report "true" for an existing empty shallow file even though it
 # contains no graft boundary. The actual ancestry command above is decisive.
 if($depth -notin @('true','false')){throw 'ancestry_shallow_report'}
 $actualTree=(Invoke-GitText @('--git-dir',$receiver,'rev-parse',($scope.ancestor+'^{tree}')) $override).text
 if($actualTree -ne $trees[1]){throw 'ancestry_root_tree_changed'}
 if($scope.name -eq 'root'){
  $link=(Invoke-GitText @('--git-dir',$receiver,'ls-tree',$scope.ancestor,'Bin') $override).text -split '\s+'
  if($link.Count -ne 4 -or $link[0] -ne '160000' -or $link[2] -ne $BinAncestor){throw 'ancestry_original_Bin_link'}
 }
 $after=Get-Record (Join-Path $receiver 'shallow')
 if($after.sha256 -ne $oldShallow.sha256){throw 'ancestry_receiver_shallow_mutated'}
 $row=@{scope=$scope.name;head=$scope.head;ancestor=$scope.ancestor;commits=$commits.Count;objects=$objects.Count;root_trees=$trees;pack=(Get-Record $pack);object_list=(Get-Record $list)}
 $rows+=$row;$checks+=@{scope=$scope.name;baseline_shallow_ancestry_exit=$blocked.exit_code;overlay_ancestry_exit=0;overlay_is_shallow_report=$depth;receiver_no_remotes_or_alternates=$true;receiver_shallow_file_unchanged=$true;metadata_only=$true}
}
$value=@{kind='axone_P7_readonly_git_ancestry_overlay_packet';schema_version=1;repositories=$rows;isolated_transport_checks=$checks;empty_shallow=(Get-Record $empty);sdk_files_or_refs_modified=$false;models_executed=$false;compiler_executed=$false;runtime_execution_authorized=$false}
$manifest=Join-Path $OutputDirectory 'history-overlay.json'
[IO.File]::WriteAllText($manifest,($value|ConvertTo-Json -Depth 10)+[char]10,[Text.UTF8Encoding]::new($false))
@{directory=$OutputDirectory;manifest=(Get-Record $manifest);repositories=$rows|ForEach-Object{@{scope=$_.scope;commits=$_.commits;objects=$_.objects;pack_bytes=$_.pack.bytes;pack_sha256=$_.pack.sha256}};isolated_transport_checks=$checks}|ConvertTo-Json -Depth 6 -Compress
