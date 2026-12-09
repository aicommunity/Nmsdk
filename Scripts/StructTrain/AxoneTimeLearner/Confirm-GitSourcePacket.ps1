# Isolated Git transport integrity only; no project code/tests are executed.
function Invoke-SourcePacketGit {
 param([string]$Directory,[string[]]$Arguments,[string]$InputFile='',[string]$InputText='')
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=(Get-Command git).Source
 $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true
 $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES')){$null=$info.Environment.Remove($key)}
 $info.Environment['GIT_CONFIG_NOSYSTEM']='1';$info.Environment['GIT_CONFIG_GLOBAL']='NUL'
 $info.Environment['GIT_NO_LAZY_FETCH']='1';$info.Environment['GIT_OPTIONAL_LOCKS']='0'
 foreach($arg in @('--no-replace-objects','-c','gc.auto=0','-c','maintenance.auto=false','-C',$Directory)+$Arguments){$info.ArgumentList.Add($arg)}
 $process=[Diagnostics.Process]::Start($info)
 $outTask=$process.StandardOutput.ReadToEndAsync();$errorTask=$process.StandardError.ReadToEndAsync()
 if($InputFile){$file=[IO.File]::OpenRead($InputFile);try{$file.CopyTo($process.StandardInput.BaseStream)}finally{$file.Dispose()}}
 elseif($InputText){$process.StandardInput.Write($InputText)}
 $process.StandardInput.Close();$process.WaitForExit()
 if($process.ExitCode){throw ('isolated Git packet command failed: '+$errorTask.Result)}
 return $outTask.Result
}

function Confirm-GitSourcePacket {
 param([string]$PacketDirectory,[object[]]$Packets,[object[]]$ValidationSets,[string]$ReceiverDirectory)
 $ErrorActionPreference='Stop'
 if(Test-Path -LiteralPath $ReceiverDirectory){throw 'fresh isolated receiver required'}
 $null=New-Item -ItemType Directory -Path $ReceiverDirectory
 $repositories=@{}
 foreach($packet in $Packets){
  $relative=$packet.repository_path
  if($relative -notmatch '^[A-Za-z0-9_/-]*$' -or ($relative.Split('/') -contains '..')){throw 'packet repository scope'}
  if(!$repositories.ContainsKey($relative)){
   $label=if($relative){$relative.Replace('/','_')}else{'root'}
   $directory=Join-Path $ReceiverDirectory $label;$null=New-Item -ItemType Directory -Path $directory
   $null=Invoke-SourcePacketGit $directory @('init','--bare','--quiet','--template=',$directory)
   $repositories[$relative]=$directory
  }
  $path=Join-Path $PacketDirectory $packet.name
  if((Get-Item -LiteralPath $path).Length -ne $packet.bytes -or (Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $packet.sha256){throw 'packet bytes'}
  $null=Invoke-SourcePacketGit $repositories[$relative] @('index-pack','--stdin') $path
 }
 $rows=@()
 foreach($set in $ValidationSets){
  $directory=$repositories[$set.repository_path]
  if(!$directory -or $set.commit -notmatch '^[0-9a-f]{40}$'){throw 'declared packet receiver'}
  if(Test-Path -LiteralPath (Join-Path $directory 'objects/info/alternates')){throw 'receiver alternates forbidden'}
  [string]$remotes=Invoke-SourcePacketGit $directory @('remote');if($remotes.Trim()){throw 'receiver remotes forbidden'}
  $rootTree=(Invoke-SourcePacketGit $directory @('rev-parse',($set.commit+'^{tree}'))).Trim()
  $listing=Invoke-SourcePacketGit $directory (@('ls-tree','-r','-t','--full-tree',$set.commit,'--')+@($set.scopes))
  $ids=@($set.commit,$rootTree);$objects=@{};$objects[$set.commit]='commit';$objects[$rootTree]='tree';$blobs=0;$trees=0
  foreach($line in $listing.Split([char]10)){
   if(!$line){continue}
   if($line -notmatch '^\d+ (blob|tree) ([0-9a-f]{40})\t'){throw 'receiver scope type'}
   $type=$matches[1];$id=$matches[2];$objects[$id]=$type;$ids+=$id
   if($type -eq 'blob'){$blobs++}else{$trees++}
  }
  if(!$blobs){throw 'nonempty received scope'}
  $gitlinks=@()
  foreach($linkPath in @($set.gitlink_paths)){
   if(!$linkPath){continue}
   if($linkPath.Contains('\') -or $linkPath.StartsWith('/') -or ($linkPath.Split('/') -contains '..')){throw 'receiver gitlink metadata path'}
   $row=(Invoke-SourcePacketGit $directory @('ls-tree','--full-tree',$set.commit,'--',$linkPath)).TrimEnd([char]10,[char]13)
   if($row -notmatch '^160000 commit ([0-9a-f]{40})\t(.+)$' -or $matches[2] -ne $linkPath -or $matches[1] -ne $set.expected_gitlinks[$linkPath]){throw 'received gitlink identity'}
   $gitlinks+=@{path=$linkPath;commit=$matches[1]}
   $resolved=(Invoke-SourcePacketGit $directory @('rev-parse',($set.commit+':'+$linkPath))).Trim()
   if($resolved -ne $set.expected_gitlinks[$linkPath]){throw 'receiver gitlink ancestor missing'}
   $parts=$linkPath.Split('/')
   for($i=1;$i -lt $parts.Length;$i++){
    $lead=$parts[0..($i-1)] -join '/'
    $id=(Invoke-SourcePacketGit $directory @('rev-parse',($set.commit+':'+$lead))).Trim()
    $ids+=$id;$objects[$id]='tree'
   }
  }
  $ids=@($ids|Sort-Object -Unique)
  $checked=Invoke-SourcePacketGit $directory @('cat-file','--batch-check=%(objectname) %(objecttype)') '' (($ids -join [char]10)+[char]10)
  $seen=0
  foreach($line in $checked.Split([char]10)){
   if(!$line){continue}
   if($line.TrimEnd([char]13) -notmatch '^([0-9a-f]{40}) (commit|tree|blob)$' -or $objects[$matches[1]] -ne $matches[2]){throw 'received object missing or wrong type'}
   $seen++
  }
  if($seen -ne $ids.Count){throw 'received object count'}
  $rows+=[ordered]@{repository_path=$set.repository_path;commit=$set.commit;scopes=@($set.scopes);verified_selected_objects=$seen;blobs=$blobs;trees=$trees;gitlink_records=$gitlinks;all_selected_objects_present=$true;alternates_or_remotes_used=$false}
 }
 return [ordered]@{kind='axone_isolated_git_source_packet_verification';schema_version=1;complete=$true;checks=$rows;project_code_or_tests_executed=$false;builds_or_models_executed=$false}
}
