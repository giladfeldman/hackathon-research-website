# Pictures and a PDF of a deck, made by a hidden PowerPoint. Windows with PowerPoint only; elsewhere export the PDF by hand.
#   powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File render.ps1 -Deck deck.pptx -Out folder
param([Parameter(Mandatory)][string]$Deck, [Parameter(Mandatory)][string]$Out)
$ErrorActionPreference = 'Stop'
$Deck = (Resolve-Path -LiteralPath $Deck).Path
if (-not (Test-Path -LiteralPath $Out)) { New-Item -ItemType Directory -Path $Out | Out-Null }
$Out = (Resolve-Path -LiteralPath $Out).Path
$app = New-Object -ComObject PowerPoint.Application
$had = $app.Presentations.Count
$name = [IO.Path]::GetFileNameWithoutExtension($Deck)
$pres = $app.Presentations.Open($Deck, -1, 0, 0)
try {
  for ($i = 1; $i -le $pres.Slides.Count; $i++) { $pres.Slides.Item($i).Export("$Out\$name-$i.png", 'PNG', 1600, 900) }
  $pres.SaveAs("$Out\$name.pdf", 32)
} finally {
  $pres.Close()
  if ($had -eq 0 -and $app.Presentations.Count -eq 0) { $app.Quit() }
}
