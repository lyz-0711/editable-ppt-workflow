param(
  [Parameter(Mandatory = $true)]
  [string]$AssetDir,

  [Parameter(Mandatory = $true)]
  [string[]]$Inputs,

  [Parameter(Mandatory = $true)]
  [string[]]$Names,

  [string]$Python = "python",

  [string]$RemoveChroma = ""
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"

if (-not $RemoveChroma) {
  $codexRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
  $RemoveChroma = Join-Path $codexRoot "skills\.system\imagegen\scripts\remove_chroma_key.py"
}
if (-not (Test-Path -LiteralPath $RemoveChroma -PathType Leaf)) {
  throw "Cannot find remove_chroma_key.py. Pass -RemoveChroma with an explicit script path."
}

if ($Inputs.Count -ne $Names.Count) {
  throw "Inputs and Names must have the same count."
}

$assetPath = [System.IO.Path]::GetFullPath($AssetDir)
New-Item -ItemType Directory -Force $assetPath | Out-Null

$results = @()

for ($i = 0; $i -lt $Inputs.Count; $i++) {
  $inputPath = [System.IO.Path]::GetFullPath($Inputs[$i])
  $name = $Names[$i]
  $chroma = Join-Path $assetPath ($name + "-chroma.png")
  $out = Join-Path $assetPath ($name + ".png")

  Copy-Item -LiteralPath $inputPath -Destination $chroma -Force

  & $Python $RemoveChroma `
    --input $chroma `
    --out $out `
    --auto-key border `
    --soft-matte `
    --transparent-threshold 12 `
    --opaque-threshold 220 `
    --despill `
    --force | Out-Null

  Add-Type -AssemblyName System.Drawing
  $img = [System.Drawing.Image]::FromFile($out)
  $bmp = New-Object System.Drawing.Bitmap $img
  $alpha = @(
    $bmp.GetPixel(0, 0).A,
    $bmp.GetPixel($bmp.Width - 1, 0).A,
    $bmp.GetPixel(0, $bmp.Height - 1).A,
    $bmp.GetPixel($bmp.Width - 1, $bmp.Height - 1).A
  ) -join ","

  $results += [pscustomobject]@{
    Name = $name
    Input = $inputPath
    Chroma = $chroma
    Output = $out
    Width = $bmp.Width
    Height = $bmp.Height
    PixelFormat = $img.PixelFormat.ToString()
    CornersAlpha = $alpha
  }

  $bmp.Dispose()
  $img.Dispose()
}

$results | ConvertTo-Json -Compress
