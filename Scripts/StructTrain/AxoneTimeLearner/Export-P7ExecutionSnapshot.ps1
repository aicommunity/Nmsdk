# Git transport only. Full tree metadata permits a real sparse checkout without
# reading excluded historical Docs blobs. Root files are part of cone checkout.
function Export-P7ExecutionMetadata {
 param([string]$Repository,[string]$Commit,[string]$OutputPack,[string]$RepositoryPath='',[string[]]$SparseScopes=@())
 $ErrorActionPreference='Stop'
 if($Commit -notmatch '^[0-9a-f]{40}$' -or (Test-Path -LiteralPath $OutputPack)){throw 'fresh SDK metadata packet'}
 $objects=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
 $null=$objects.Add($Commit)
 $tree=(& git -C $Repository --work-tree=$Repository rev-parse ($Commit+'^{tree}')).Trim()
 if($LASTEXITCODE){throw 'SDK root tree'}
 $null=$objects.Add($tree)
 $rows=@(& git -C $Repository --work-tree=$Repository ls-tree -r -t --full-tree $Commit)
 if($LASTEXITCODE){throw 'all SDK tree metadata'}
 $treeCount=1
 foreach($line in $rows){
  if($line -notmatch '^\d+ (tree|blob|commit) ([0-9a-f]{40})\t'){throw 'SDK metadata record'}
  if($Matches[1] -eq 'tree'){if($objects.Add($Matches[2])){$treeCount++}}
 }
 $parents=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
 $null=$parents.Add('')
 foreach($scope in $SparseScopes){
  if(!$scope -or $scope.Contains('\') -or $scope.StartsWith('/') -or ($scope.Split('/') -contains '..')){throw 'SDK sparse scope'}
  $parts=$scope.TrimEnd('/').Split('/')
  for($i=1;$i -lt $parts.Length;$i++){$null=$parents.Add(($parts[0..($i-1)] -join '/'))}
 }
 $rootFiles=0
 foreach($parent in $parents){
  $selector=if($parent){$Commit+':'+$parent}else{$Commit}
  $top=@(& git -C $Repository --work-tree=$Repository ls-tree $selector)
  if($LASTEXITCODE){throw 'SDK cone ancestor files'}
  foreach($line in $top){
   if($line -notmatch '^\d+ (tree|blob|commit) ([0-9a-f]{40})\t'){throw 'SDK ancestor record'}
   if($Matches[1] -eq 'blob'){$null=$objects.Add($Matches[2]);$rootFiles++}
  }
 }
 $ids=@($objects|Sort-Object)
 if($ids.Count -gt 500000){throw 'bounded SDK metadata'}
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=(Get-Command git).Source
 $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true
 $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($arg in @('-C',$Repository,('--work-tree='+$Repository),'pack-objects','--stdout')){$info.ArgumentList.Add($arg)}
 $process=[Diagnostics.Process]::Start($info);$errors=$process.StandardError.ReadToEndAsync()
 $process.StandardInput.Write(($ids -join [char]10)+[char]10);$process.StandardInput.Close()
 $file=[IO.File]::Open($OutputPack,'CreateNew','Write')
 try{$process.StandardOutput.BaseStream.CopyTo($file)}finally{$file.Dispose()}
 $process.WaitForExit();if($process.ExitCode){throw $errors.Result}
 if((Get-Item -LiteralPath $OutputPack).Length -gt 536870912){throw 'SDK metadata packet size'}
 $digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::ASCII.GetBytes(($ids -join [char]10)+[char]10))).ToLowerInvariant()
 return [ordered]@{name=[IO.Path]::GetFileName($OutputPack);repository_path=$RepositoryPath;
  bytes=(Get-Item -LiteralPath $OutputPack).Length;sha256=(Get-FileHash -LiteralPath $OutputPack).Hash.ToLowerInvariant();
  objects=$ids.Count;all_tree_objects_included=$true;tree_objects=$treeCount;root_files=$rootFiles;
  metadata_object_ids_sha256=$digest;sparse_scopes=@($SparseScopes);cone_ancestor_blob_directories=@($parents|Sort-Object);
  execution_snapshot_role=$(if($RepositoryPath){$RepositoryPath}else{'root'})}
}

function Confirm-P7ExecutionMetadata {
 param([string]$Receiver,[string]$Commit,[object]$Expected)
 $ErrorActionPreference='Stop'
 $tree=(Invoke-SourcePacketGit $Receiver @('rev-parse',($Commit+'^{tree}'))).Trim()
 $objects=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
 $null=$objects.Add($Commit);$null=$objects.Add($tree)
 $rows=Invoke-SourcePacketGit $Receiver @('ls-tree','-r','-t','--full-tree',$Commit)
 $types=@{};$types[$Commit]='commit';$types[$tree]='tree'
 foreach($line in $rows.Split([char]10)){
  if(!$line){continue}
  if($line -notmatch '^\d+ (tree|blob|commit) ([0-9a-f]{40})\t'){throw 'received SDK metadata record'}
  if($Matches[1] -eq 'tree'){$null=$objects.Add($Matches[2]);$types[$Matches[2]]='tree'}
 }
 foreach($parent in @($Expected.cone_ancestor_blob_directories)){
  $selector=if($parent){$Commit+':'+$parent}else{$Commit}
  $top=Invoke-SourcePacketGit $Receiver @('ls-tree',$selector)
  foreach($line in $top.Split([char]10)){
   if(!$line){continue}
   if($line -notmatch '^\d+ (tree|blob|commit) ([0-9a-f]{40})\t'){throw 'received SDK ancestor record'}
   if($Matches[1] -eq 'blob'){$null=$objects.Add($Matches[2]);$types[$Matches[2]]='blob'}
  }
 }
 $ids=@($objects|Sort-Object)
 $digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::ASCII.GetBytes(($ids -join [char]10)+[char]10))).ToLowerInvariant()
 if($ids.Count -ne $Expected.objects -or $digest -ne $Expected.metadata_object_ids_sha256){throw 'received complete SDK metadata set differs'}
 $checked=Invoke-SourcePacketGit $Receiver @('cat-file','--batch-check=%(objectname) %(objecttype)') '' (($ids -join [char]10)+[char]10)
 $count=0
 foreach($line in $checked.Split([char]10)){
  if(!$line){continue}
  if($line.TrimEnd([char]13) -notmatch '^([0-9a-f]{40}) (commit|tree|blob)$' -or $types[$Matches[1]] -ne $Matches[2]){throw 'SDK metadata object missing'}
  $count++
 }
 if($count -ne $ids.Count){throw 'SDK metadata verification count'}
 return [ordered]@{commit=$Commit;verified_objects=$count;metadata_object_ids_sha256=$digest;all_tree_metadata_and_root_files_present=$true}
}
