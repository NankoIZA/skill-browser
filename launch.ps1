# Skill Browser launcher.
# 1) finds (or starts) this folder's local helper on a free port, 2) opens the window (Edge / Chrome app window, else default browser).
# Skill folders are scanned only when you click Refresh in the window (and once on the very first start).
# Keep this file ASCII-only: Windows PowerShell 5.1 misreads UTF-8 files without a BOM.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Add-Type -AssemblyName System.Windows.Forms

function Say($en, $zhCodes) {
  $zh = -join ([char[]]$zhCodes)
  [System.Windows.Forms.MessageBox]::Show("$en`n`n$zh", 'Skill Browser') | Out-Null
}

# Same id as server.py: sha1 of this folder path (lower-case), first 12 hex chars
$sha = [System.Security.Cryptography.SHA1]::Create()
$bytes = [System.Text.Encoding]::UTF8.GetBytes($here.TrimEnd('\', '/').ToLowerInvariant())
$appId = (-join ($sha.ComputeHash($bytes) | ForEach-Object { $_.ToString('x2') })).Substring(0, 12)

# Same fingerprint as code_id() in server.py: tells whether a running helper still uses older code
$codeBytes = [byte[]]([System.IO.File]::ReadAllBytes((Join-Path $here 'server.py')) + [System.IO.File]::ReadAllBytes((Join-Path $here 'build.py')))
$codeId = (-join ($sha.ComputeHash($codeBytes) | ForEach-Object { $_.ToString('x2') })).Substring(0, 12)

# Never send local requests through a system proxy (Clash, v2ray, company proxies...)
[System.Net.WebRequest]::DefaultWebProxy = $null

function Probe($port) {
  # 'mine' = our helper for this folder, 'stale' = ours but started from older code, 'free' = nothing listening, 'busy' = something else
  $tcp = New-Object System.Net.Sockets.TcpClient
  try {
    $ar = $tcp.BeginConnect('127.0.0.1', $port, $null, $null)
    if (-not $ar.AsyncWaitHandle.WaitOne(800) -or -not $tcp.Connected) { return 'free' }
  } catch { return 'free' } finally { $tcp.Close() }
  try {
    $wc = New-Object System.Net.WebClient
    $wc.Proxy = $null
    $wc.Encoding = [System.Text.Encoding]::UTF8
    $j = $wc.DownloadString("http://127.0.0.1:$port/api/ping") | ConvertFrom-Json
    if ($j.app -eq 'skill-browser' -and $j.id -eq $appId) { if ($j.code -eq $codeId) { return 'mine' } else { return 'stale' } }
  } catch { }
  return 'busy'
}

function Stop-Stale($port) {
  # Stop the old helper only if the process on this port really is a Python running this folder's server.py
  try {
    $target = Join-Path $here 'server.py'
    foreach ($id in @(Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort $port -ErrorAction Stop | Select-Object -ExpandProperty OwningProcess -Unique)) {
      $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$id"
      if ($proc -and $proc.Name -match '^py' -and $proc.CommandLine -and $proc.CommandLine.ToLowerInvariant().Contains($target.ToLowerInvariant())) {
        Stop-Process -Id $id -Force -ErrorAction Stop
      }
    }
    for ($i = 0; $i -lt 25; $i++) { if ((Probe $port) -eq 'free') { return $true }; Start-Sleep -Milliseconds 200 }
  } catch { }
  return $false
}

function Find-Python {
  if ($env:SKILL_BROWSER_PYTHON -and (Test-Path $env:SKILL_BROWSER_PYTHON)) { return ,@($env:SKILL_BROWSER_PYTHON) }
  foreach ($n in @('pythonw', 'python')) {
    $c = Get-Command $n -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch 'WindowsApps' } | Select-Object -First 1
    if ($c) { return ,@($c.Source) }
  }
  $c = Get-Command 'pyw' -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($c) { return ,@($c.Source, '-3') }
  $c = Get-Command 'py' -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($c) { return ,@($c.Source, '-3') }
  foreach ($root in @("$env:LOCALAPPDATA\Programs\Python", "$env:ProgramFiles", "${env:ProgramFiles(x86)}")) {
    $p = Get-ChildItem $root -Filter 'pythonw.exe' -Recurse -Depth 2 -ErrorAction SilentlyContinue | Where-Object { $_.FullName -match 'Python3' } | Sort-Object FullName -Descending | Select-Object -First 1
    if ($p) { return ,@($p.FullName) }
  }
  return $null
}

# --- find our helper, or a free port for a new one ---
$port = $null
for ($p = 17654; $p -lt 17674; $p++) {
  $s = Probe $p
  if ($s -eq 'mine') { $port = $p; break }
  if ($s -eq 'stale' -and (Stop-Stale $p)) { $s = 'free' }  # if it cannot be stopped, move on to the next port
  if ($s -eq 'free') {
    $py = Find-Python
    if (-not $py) {
      Say "Python 3 is required. Install it from python.org (tick 'Add python.exe to PATH'), then open Skill Browser again." @(0x9700,0x8981,0x5148,0x5B89,0x88C5,0x20,0x50,0x79,0x74,0x68,0x6F,0x6E,0x20,0x33,0xFF08,0x5B89,0x88C5,0x65F6,0x52FE,0x9009,0x20,0x41,0x64,0x64,0x20,0x70,0x79,0x74,0x68,0x6F,0x6E,0x2E,0x65,0x78,0x65,0x20,0x74,0x6F,0x20,0x50,0x41,0x54,0x48,0xFF09,0xFF0C,0x88C5,0x597D,0x540E,0x518D,0x6253,0x5F00,0x3002)
      exit 1
    }
    $args2 = @()
    if ($py.Count -gt 1) { $args2 += $py[1..($py.Count - 1)] }
    $args2 += @('-I', "`"$(Join-Path $here 'server.py')`"", '--port', "$p")
    Start-Process $py[0] -ArgumentList $args2 -WindowStyle Hidden -WorkingDirectory $here
    for ($i = 0; $i -lt 100; $i++) { Start-Sleep -Milliseconds 200; if ((Probe $p) -eq 'mine') { $port = $p; break } }
    if (-not $port) {
      Say "The local helper did not start. Try running start.bat again; if it keeps failing, see README (Troubleshooting)." @(0x540E,0x53F0,0x670D,0x52A1,0x6CA1,0x6709,0x542F,0x52A8,0xFF0C,0x8BF7,0x518D,0x8BD5,0x4E00,0x6B21,0xFF1B,0x4ECD,0x4E0D,0x884C,0x8BF7,0x770B,0x20,0x52,0x45,0x41,0x44,0x4D,0x45,0x3002)
      exit 1
    }
    break
  }
}
if (-not $port) {
  Say "No free port between 17654 and 17673." @(0x7AEF,0x53E3,0x20,0x31,0x37,0x36,0x35,0x34,0x2D,0x31,0x37,0x36,0x37,0x33,0x20,0x90FD,0x88AB,0x5360,0x7528,0x4E86,0x3002)
  exit 1
}

# --- open the window: Edge or Chrome as an app window, else the default browser ---
$url = "http://127.0.0.1:$port/"
$wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$w = 620
$browsers = @(
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
  "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)
$b = $browsers | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if ($b) {
  Start-Process $b -ArgumentList @("--app=$url", "--window-size=$w,$($wa.Height)", "--window-position=$($wa.Right - $w),$($wa.Top)")
} else {
  Start-Process $url
}
