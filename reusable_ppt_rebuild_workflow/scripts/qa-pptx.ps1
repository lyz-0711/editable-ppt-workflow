param(
  [Parameter(Mandatory = $true)]
  [string]$Pptx
)

$ErrorActionPreference = "Stop"

$pptxPath = [System.IO.Path]::GetFullPath($Pptx)
if (-not (Test-Path -LiteralPath $pptxPath)) {
  throw "PPTX not found: $pptxPath"
}

$tmp = Join-Path $env:TEMP ("pptxcheck_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force $tmp | Out-Null

try {
  $zip = Join-Path $tmp "deck.zip"
  Copy-Item -LiteralPath $pptxPath -Destination $zip -Force
  Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force

  $presentationXml = Join-Path $tmp "ppt\presentation.xml"
  $slide1Xml = Join-Path $tmp "ppt\slides\slide1.xml"
  $mediaDir = Join-Path $tmp "ppt\media"
  $slidesDir = Join-Path $tmp "ppt\slides"

  $presentation = [xml](Get-Content -LiteralPath $presentationXml -Raw)
  $xml = Get-Content -LiteralPath $slide1Xml -Raw

  $result = [pscustomobject]@{
    Pptx = $pptxPath
    Exists = $true
    Bytes = (Get-Item -LiteralPath $pptxPath).Length
    SlideSizeCx = $presentation.presentation.sldSz.cx
    SlideSizeCy = $presentation.presentation.sldSz.cy
    Is16x9 = ($presentation.presentation.sldSz.cx -eq "15240000" -and $presentation.presentation.sldSz.cy -eq "8572500")
    Slides = (Get-ChildItem -LiteralPath $slidesDir -Filter "slide*.xml").Count
    Media = (Get-ChildItem -LiteralPath $mediaDir -ErrorAction SilentlyContinue | Measure-Object).Count
    Shapes = ([regex]::Matches($xml, "<p:sp[ >]")).Count
    Pictures = ([regex]::Matches($xml, "<p:pic[ >]")).Count
    TextRuns = ([regex]::Matches($xml, "<a:t>")).Count
  }

  $result | ConvertTo-Json -Compress
}
finally {
  if (Test-Path -LiteralPath $tmp) {
    Remove-Item -LiteralPath $tmp -Recurse -Force
  }
}
