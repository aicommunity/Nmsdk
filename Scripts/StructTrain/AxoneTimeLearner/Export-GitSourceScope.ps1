# Source transport only: include the commit, root tree, ancestors, and every
# descendant tree/blob in each declared scope. No checkout/build/model runs.
function Export-GitSourceScope {
 param([string]$Repository,[string]$Commit,[string[]]$Scopes,[string]$OutputPack,[string]$RepositoryPath='')
 $ErrorActionPreference='Stop'
 if($Commit -notmatch '^[0-9a-f]{40}$' -or !$Scopes.Count -or (Test-Path -LiteralPath $OutputPack)){throw 'fresh exact source packet'}
 $ids=@($Commit,(& git -C $Repository --work-tree=$Repository rev-parse ($Commit+'^{tree}')).Trim())
 if($LASTEXITCODE){throw 'source root tree'}
 $seen=@{}
 foreach($scope in $Scopes){
  if(!$scope -or $scope.Contains('\') -or $scope.StartsWith('/') -or ($scope.Split('/') -contains '..')){throw 'relative source scope'}
  $parts=$scope.TrimEnd('/').Split('/')
  for($i=1;$i -le $parts.Length;$i++){
   $lead=$parts[0..($i-1)] -join '/'
   if(!$seen.ContainsKey($lead)){$seen[$lead]=$true;$ids+=(& git -C $Repository --work-tree=$Repository rev-parse ($Commit+':'+$lead)).Trim();if($LASTEXITCODE){throw 'source ancestor'}}
  }
 }
 $listing=@(& git -C $Repository --work-tree=$Repository ls-tree -r -t --full-tree $Commit -- $Scopes)
 if($LASTEXITCODE -or !$listing.Count){throw 'complete source scope listing'}
 $blobs=0;$trees=0
 foreach($line in $listing){
  if($line -notmatch '^\d+ (blob|tree) ([0-9a-f]{40})\t'){throw 'source scope object type'}
  if($matches[1] -eq 'blob'){$blobs++}else{$trees++};$ids+=$matches[2]
 }
 $ids=@($ids|Sort-Object -Unique)
 foreach($id in $ids){if($id -notmatch '^[0-9a-f]{40}$'){throw 'source object id'}}
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=(Get-Command git).Source;$info.WorkingDirectory=$Repository
 $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($arg in @('-C',$Repository,('--work-tree='+$Repository),'pack-objects','--stdout')){$info.ArgumentList.Add($arg)}
 $process=[Diagnostics.Process]::Start($info);$errorTask=$process.StandardError.ReadToEndAsync()
 $process.StandardInput.Write(($ids -join [char]10)+[char]10);$process.StandardInput.Close()
 $file=[IO.File]::Open($OutputPack,'CreateNew','Write')
 try{$process.StandardOutput.BaseStream.CopyTo($file)}finally{$file.Dispose()}
 $process.WaitForExit();if($process.ExitCode){throw $errorTask.Result}
 return [ordered]@{name=[IO.Path]::GetFileName($OutputPack);repository_path=$RepositoryPath;bytes=(Get-Item -LiteralPath $OutputPack).Length;sha256=(Get-FileHash -LiteralPath $OutputPack).Hash.ToLowerInvariant();finite_named_files=$blobs;descendant_trees=$trees;objects=$ids.Count;all_scope_trees_included=$true}
}
