$ErrorActionPreference = 'Stop'
$taskPlanPath = 'C:\Users\Bakhshiev\AppData\Local\Temp\tl-cleanup-retired-worktree-delete-plan-20261206.json'
$taskPlan = Get-Content -LiteralPath $taskPlanPath -Raw | ConvertFrom-Json
$taskWorkspace = [IO.Path]::GetFullPath('E:\Science-Repo')
$taskRows = @()
foreach ($taskItem in $taskPlan.targets) {
    $taskTarget = [IO.Path]::GetFullPath([string]$taskItem.path)
    if (-not $taskTarget.StartsWith($taskWorkspace + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Target outside explicit workspace' }
    if ($taskPlan.protected -contains [IO.Path]::GetFileName($taskTarget)) { throw 'Protected target' }
    $taskInfo = Get-Item -LiteralPath $taskTarget -Force
    if (($taskInfo.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Target alias' }
    $taskResolved = (Resolve-Path -LiteralPath $taskTarget).Path
    if (-not [string]::Equals($taskResolved,$taskTarget,[StringComparison]::OrdinalIgnoreCase)) { throw 'Resolved target mismatch' }
    $taskTop = (& git -C $taskTarget rev-parse --show-toplevel).Replace('/','\')
    if ($LASTEXITCODE -ne 0 -or -not [string]::Equals($taskTop,$taskTarget,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unexpected Git root' }
    $taskHead = & git -C $taskTarget rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $taskHead -ne $taskItem.HEAD) { throw 'Checkout changed since inventory' }
    $taskExtra = @(& git -C $taskTarget ls-files --others --exclude-standard)
    $taskIgnored = @(& git -C $taskTarget ls-files --others --ignored --exclude-standard)
    if ($taskExtra.Count -ne 0 -or $taskIgnored.Count -ne 0) { throw 'New non-Git data appeared' }
    $taskStatus = @(& git -C $taskTarget status --porcelain --untracked-files=no)
    $taskForce = $false
    if ($taskStatus.Count -gt 0) {
        if ($taskStatus.Count -ne 1 -or $taskStatus[0] -ne ' D Bin') { throw 'Unexpected tracked changes' }
        $taskMode = & git -C $taskTarget ls-tree HEAD Bin
        if (-not $taskMode.StartsWith('160000 ') -or (Test-Path -LiteralPath ($taskTarget+'\Bin'))) { throw 'Not an absent submodule marker' }
        $taskForce = $true
    }
    $taskCommon = & git -C $taskTarget rev-parse --git-common-dir
    if (-not [IO.Path]::IsPathRooted($taskCommon)) { $taskCommon = Join-Path $taskTarget $taskCommon }
    $taskCommon = [IO.Path]::GetFullPath($taskCommon)
    $taskCommonParent = Split-Path -Parent $taskCommon
    $taskBranchRef = 'refs/heads/'+[string]$taskItem.branch
    $taskBranchBefore = & git -C $taskTarget rev-parse $taskBranchRef
    if ($LASTEXITCODE -ne 0 -or $taskBranchBefore -ne $taskHead) { throw 'Source branch unavailable' }
    if ($taskForce) { $taskResult = & git -C $taskCommonParent worktree remove --force $taskTarget 2>&1 }
    else { $taskResult = & git -C $taskCommonParent worktree remove $taskTarget 2>&1 }
    if ($LASTEXITCODE -ne 0) { throw ('Git refused removal: '+($taskResult -join ' ')) }
    if (Test-Path -LiteralPath $taskTarget) { throw 'Worktree directory still exists' }
    $taskBranchAfter = & git -C $taskCommonParent rev-parse $taskBranchRef
    if ($LASTEXITCODE -ne 0 -or $taskBranchAfter -ne $taskBranchBefore) { throw 'Source branch changed' }
    $taskRows += [pscustomobject]@{path=$taskTarget;removed=$true;source_branch=$taskBranchRef;source_commit=$taskHead;source_retained=$true;missing_Bin_marker_recorded=$taskForce}
}
$taskProof = [pscustomobject]@{kind='removed_retired_TimeLearner_worktrees';targets=$taskRows;protected_Axone_untouched=$true;Git_common_databases_retained=$true}
$taskProof | ConvertTo-Json -Depth 15 | Set-Content -LiteralPath 'C:\Users\Bakhshiev\AppData\Local\Temp\tl-cleanup-worktrees-removed-20261206.json' -Encoding UTF8
Write-Output ('Removed '+$taskRows.Count+' retired worktrees; all source branch refs retained.')
