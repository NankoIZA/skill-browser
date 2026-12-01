# Render sample clips for HyperFrames "block" skills into .\samples (960px wide, no audio, small files).
# Needs: Node.js, ffmpeg + ffprobe on PATH, and the HyperFrames CLI (npx hyperframes, or pass -Cli path\to\hyperframes.mjs).
# Usage:
#   powershell -ExecutionPolicy Bypass -File make-samples.ps1 -SkillsDir C:\path\to\skills code-slice-hero orbit-card
# Then click Refresh in the window. Keep this file ASCII-only (Windows PowerShell 5.1).
param(
  [Parameter(Mandatory = $true)][string]$SkillsDir,
  [string]$Cli = '',
  [Parameter(ValueFromRemainingArguments = $true)][string[]]$Names
)
$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$work = Join-Path $env:TEMP 'skill-browser-samples'
$dest = Join-Path $here 'samples'
New-Item -ItemType Directory -Force $work, $dest | Out-Null
foreach ($n in $Names) {
  $src = Join-Path $SkillsDir $n
  if (-not (Test-Path (Join-Path $src "$n.html"))) { "${n}: not a HyperFrames block (no $n.html), skipped"; continue }
  $d = Join-Path $work $n
  if (-not (Test-Path $d)) { Copy-Item -Recurse $src $d }
  $raw = Join-Path $work "$n.mp4"
  if ($Cli) { & node $Cli render $d -c "$n.html" -o $raw -q draft 2>&1 | Select-Object -Last 3 }
  else { & npx --yes hyperframes render $d -c "$n.html" -o $raw -q draft 2>&1 | Select-Object -Last 3 }
  if (Test-Path $raw) {
    & ffmpeg -y -loglevel error -i $raw -an -vf "scale=960:-2" -c:v libx264 -crf 27 -preset slow -pix_fmt yuv420p -movflags +faststart (Join-Path $dest "$n.mp4")
    "${n}: OK"
  } else { "${n}: RENDER FAILED" }
}
"Done. Click Refresh in the window to pick up new samples."
