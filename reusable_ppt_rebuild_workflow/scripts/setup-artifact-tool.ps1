param(
  [Parameter(Mandatory = $true)]
  [string]$Workspace,

  [string]$ArtifactToolSource = ""
)

$ErrorActionPreference = "Stop"

$candidateSources = @()
if ($ArtifactToolSource) {
  $candidateSources += $ArtifactToolSource
}
if ($env:PPT_WORKFLOW_ARTIFACT_TOOL_SOURCE) {
  $candidateSources += $env:PPT_WORKFLOW_ARTIFACT_TOOL_SOURCE
}
$candidateSources += @(
  (Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\@oai\artifact-tool"),
  (Join-Path $env:APPDATA "npm\node_modules\@oai\artifact-tool")
)

$resolvedArtifactTool = $candidateSources |
  Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Container) } |
  Select-Object -First 1

if (-not $resolvedArtifactTool) {
  throw "Cannot find @oai/artifact-tool. Pass -ArtifactToolSource or set PPT_WORKFLOW_ARTIFACT_TOOL_SOURCE."
}
$resolvedArtifactTool = (Resolve-Path -LiteralPath $resolvedArtifactTool).Path

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
New-Item -ItemType Directory -Force $workspacePath | Out-Null
New-Item -ItemType Directory -Force (Join-Path $workspacePath "assets"), (Join-Path $workspacePath "preview"), (Join-Path $workspacePath "qa") | Out-Null

$packageJson = Join-Path $workspacePath "package.json"
if (-not (Test-Path -LiteralPath $packageJson)) {
  Set-Content -LiteralPath $packageJson -Value '{ "private": true, "type": "module" }' -Encoding UTF8
}

$oaiDir = Join-Path $workspacePath "node_modules\@oai"
New-Item -ItemType Directory -Force $oaiDir | Out-Null

$link = Join-Path $oaiDir "artifact-tool"
if (-not (Test-Path -LiteralPath $link)) {
  New-Item -ItemType Junction -Path $link -Target $resolvedArtifactTool | Out-Null
}

[pscustomobject]@{
  Workspace = $workspacePath
  PackageJson = $packageJson
  ArtifactTool = $link
  ArtifactToolSource = $resolvedArtifactTool
  Ready = $true
} | ConvertTo-Json -Compress
