$ErrorActionPreference = 'Stop'
$cleanupBase = [IO.Path]::GetFullPath('E:\Science-Repo')
$cleanupReport = Join-Path $env:TEMP 'nmsdk-directory-cleanup-20261105-superseded'
$cleanupPlan = Get-Content -LiteralPath (Join-Path $cleanupReport 'removal-plan.json') -Raw | ConvertFrom-Json
$cleanupResults = [System.Collections.Generic.List[object]]::new()
$cleanupFreeBefore = (Get-PSDrive E).Free
foreach ($entry in $cleanupPlan.candidates) {
    $cleanupResult = [ordered]@{path=$entry.path; head=$entry.head; removed=$false; reason=$null; logical_bytes=$entry.logical_bytes; backup_ref=$null}
    try {
        $cleanupTarget = (Resolve-Path -LiteralPath $entry.path).ProviderPath
        if (-not $cleanupTarget.StartsWith($cleanupBase + '\', [StringComparison]::OrdinalIgnoreCase) -or [IO.Directory]::GetParent($cleanupTarget).FullName -ne $cleanupBase) { throw 'target_outside_named_workspace' }
        if (Test-Path -LiteralPath (Join-Path $cleanupTarget '.git') -PathType Container) { throw 'main_repository_object_store' }
        if ($entry.reason -ne 'clean_leaf_worktree_merged_into_accepted_develop' -or $entry.error) { throw 'not_a_verified_leaf_candidate' }
        $cleanupGitDir = $entry.git_dir
        foreach ($marker in @('MERGE_HEAD','rebase-merge','rebase-apply','CHERRY_PICK_HEAD','BISECT_LOG','sequencer','locked')) { if (Test-Path -LiteralPath (Join-Path $cleanupGitDir $marker)) { throw "unfinished_or_locked_git_state:$marker" } }
        foreach ($metadataName in @('modules','refs')) { $metadataPath=Join-Path $cleanupGitDir $metadataName; if ((Test-Path -LiteralPath $metadataPath) -and (Get-ChildItem -LiteralPath $metadataPath -Recurse -Force -File | Select-Object -First 1)) { throw "nested_git_metadata_preserved:$metadataName" } }
        $cleanupLinks = @(Get-ChildItem -LiteralPath $cleanupTarget -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint } | Select-Object -First 1)
        if ($cleanupLinks.Count) { throw 'nested_reparse_point' }
        $cleanupHead = & git -C $cleanupTarget rev-parse HEAD
        if ($LASTEXITCODE -ne 0 -or $cleanupHead.Trim() -ne $entry.head) { throw 'HEAD_changed_since_inventory' }
        $cleanupStatus = & git -C $cleanupTarget status --porcelain --untracked-files=all --ignore-submodules=none
        if ($LASTEXITCODE -ne 0 -or $cleanupStatus) { throw 'working_tree_changed_since_inventory' }
        & git -C $entry.accepted_anchor merge-base --is-ancestor $entry.head $entry.accepted_develop
        if ($LASTEXITCODE -ne 0) { throw 'accepted_ancestry_not_verified' }
        $cleanupBackup = 'refs/archive/timelearner-cleanup-20261105-superseded/' + [IO.Path]::GetFileName($cleanupTarget)
        & git --git-dir $entry.common_git_dir update-ref $cleanupBackup $entry.head
        if ($LASTEXITCODE -ne 0) { throw 'backup_ref_failed' }
        $cleanupResult.backup_ref=$cleanupBackup
        $cleanupOutput = & git --git-dir $entry.common_git_dir worktree remove -- $cleanupTarget 2>&1
        if ($LASTEXITCODE -ne 0) { throw ('git_worktree_remove_refused: ' + ($cleanupOutput -join ' ')) }
        if (Test-Path -LiteralPath $cleanupTarget) { throw 'directory_still_exists' }
        $cleanupResult.removed=$true; $cleanupResult.reason='clean_superseded_leaf_removed_by_git_branches_and_archive_ref_retained'
        Write-Output ('REMOVED ' + $cleanupTarget)
    } catch { $cleanupResult.reason=$_.Exception.Message; Write-Output ('KEPT ' + $entry.path + ' ' + $cleanupResult.reason) }
    $cleanupResults.Add([pscustomobject]$cleanupResult)
    [pscustomobject]@{free_before=$cleanupFreeBefore; free_now=(Get-PSDrive E).Free; results=@($cleanupResults.ToArray()); branch_deletion=$false; force_used=$false} | ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 -LiteralPath (Join-Path $cleanupReport 'removal-results.json')
}
[pscustomobject]@{removed=@($cleanupResults | Where-Object removed).Count; kept=@($cleanupResults | Where-Object { -not $_.removed }).Count; logical_bytes_removed=($cleanupResults | Where-Object removed | Measure-Object -Property logical_bytes -Sum).Sum; free_before=$cleanupFreeBefore; free_after=(Get-PSDrive E).Free} | ConvertTo-Json

