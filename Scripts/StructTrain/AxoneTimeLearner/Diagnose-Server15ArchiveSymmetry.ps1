[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$controller='C:\Projects\nmsdk-axone-control\Validate-Server15NativeStudy-v3.ps1'
if((Get-FileHash -LiteralPath $controller).Hash -ne 'BA011B2D79D7AC5100DA6C3AD6565D34C1E871AC2E70B63EA385F10242BCA477'){
    throw 'Native validation controller changed'
}
$env:TIMELEARNER_ARCHIVE_COMPARISON_TRACE='1'
& $controller -RootCommit $RootCommit -StudyId 'archive-symmetry-diagnostic' -ProtocolFile 'P6-network-archive-v3.json' `
    -SmokeCase 'NativeImageRestSnapshot.LegacyNeutralPrivateFeedbackCacheHasCanonicalDefinition' `
    -PreflightTargets @('Libraries/Nmsdk-PulseLib/CMakeFiles/Nmsdk-PulseLib.core.dir/Core/TimeLearner/ModelArchive.cpp.obj') `
    -WallSeconds 7200 -PrerequisiteAnalysisId 'uniform-node-profile-full-ec479435-01-analysis-01' `
    -PrerequisiteNativeGateId 'uniform-node-profile-full-ec479435-01' `
    -RootBranch 'work/axone_timelearner/09-archive-symmetry' -ModuleWorkBranch 'work/axone_timelearner/09-archive-symmetry' `
    -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
