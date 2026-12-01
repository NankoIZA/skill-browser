# Copies only the files that belong in the public repository into .\release\skill-browser
# (local files such as settings.json / tools.json / data.json and shortcuts are left out).
# Keep this file ASCII-only.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $here 'release\skill-browser'
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force $out, "$out\samples", "$out\docs" | Out-Null
$files = @('index.html', 'server.py', 'build.py', 'catalog.json', 'tools.example.json', 'launch.ps1', 'start.bat',
           'create-shortcut.bat', 'make-samples.ps1', 'make-release.ps1', 'README.md', 'LICENSE', 'NOTICE.md', '.gitignore')
foreach ($f in $files) { Copy-Item (Join-Path $here $f) (Join-Path $out $f) }
Get-ChildItem (Join-Path $here 'samples') -File | Where-Object { $_.Extension -in '.mp4', '.webm', '.gif', '.png', '.jpg' } | Copy-Item -Destination "$out\samples"
if (Test-Path (Join-Path $here 'docs')) { Copy-Item (Join-Path $here 'docs\*') "$out\docs" -Recurse }
"Release folder ready: $out"
Get-ChildItem $out -Recurse -File | ForEach-Object { "  {0,-40} {1,8:n0} KB" -f $_.FullName.Substring($out.Length + 1), ($_.Length / 1KB) }
