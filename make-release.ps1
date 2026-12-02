# Copies only the files that belong in the public repository into .\release\skill-browser
# (local files such as settings.json / tools.json / data.json and shortcuts are left out).
# Keep this file ASCII-only.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $here 'release\skill-browser'
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force $out, "$out\samples", "$out\docs" | Out-Null
$files = @('index.html', 'server.py', 'build.py', 'catalog.json', 'tools.example.json', 'launch.ps1', 'start.bat',
           'create-shortcut.bat', 'make-samples.ps1', 'make-release.ps1', 'README.md', 'LICENSE', 'NOTICE.md', '.gitignore', 'AGENTS.md', 'CLAUDE.md', 'GEMINI.md')
foreach ($f in $files) { Copy-Item (Join-Path $here $f) (Join-Path $out $f) }
# Only a few showcase clips go into the public repo (the local samples folder can hold many more)
$showcase = @('code-slice-hero.mp4', 'canopy-part-title.mp4', 'wireframe-portal-title.mp4')
foreach ($s in $showcase) { Copy-Item (Join-Path $here "samples\$s") "$out\samples\$s" }
if (Test-Path (Join-Path $here 'docs')) { Copy-Item (Join-Path $here 'docs\*') "$out\docs" -Recurse }
"Release folder ready: $out"
Get-ChildItem $out -Recurse -File | ForEach-Object { "  {0,-40} {1,8:n0} KB" -f $_.FullName.Substring($out.Length + 1), ($_.Length / 1KB) }
