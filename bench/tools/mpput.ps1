param([Parameter(Mandatory=$true)][string]$LocalPath,
      [Parameter(Mandatory=$true)][string]$RemotePath,
      [string]$Port = 'COM3',
      [int]$ChunkBytes = 512)
# Upload a local file to the gateway's filesystem via raw REPL, then verify it by SHA-256.
# File contents are never echoed: the script prints only the path, size and MATCH/MISMATCH.
# Usage (from Git Bash):
#   MSYS_NO_PATHCONV=1 powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mpput.ps1 -LocalPath <file> -RemotePath /main.py [-Port COM3]
# (MSYS_NO_PATHCONV=1 stops Git Bash rewriting /main.py into a Windows path.)
# Each chunk of $ChunkBytes raw bytes is sent as base64 and decoded on the device with binascii.a2b_base64.
# DTR/RTS stay low so opening the port does not reset the ESP32-S3.
# Control characters: [char]1 raw REPL, [char]4 execute, [char]2 friendly REPL (PS 5.1 has no `x01).
$ErrorActionPreference = 'Stop'
if ($RemotePath -notmatch '^/[A-Za-z0-9_./-]+$') { Write-Error "RemotePath must be absolute and use only [A-Za-z0-9_./-]"; exit 2 }
$full = (Resolve-Path -LiteralPath $LocalPath).Path
$data = [IO.File]::ReadAllBytes($full)
$localHash = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLower()

$p = New-Object System.IO.Ports.SerialPort $Port,115200,'None',8,'One'
$p.DtrEnable = $false; $p.RtsEnable = $false
$p.Encoding = [Text.Encoding]::GetEncoding(28591)
$p.Open()
function Read-Until([string]$end, [int]$ms) {
  $sw = [Diagnostics.Stopwatch]::StartNew(); $b = ''
  while ($sw.ElapsedMilliseconds -lt $ms) {
    $b += $p.ReadExisting()
    if ($b.Contains($end)) { break }
    Start-Sleep -Milliseconds 20
  }
  return $b
}
# Run one snippet in raw REPL; returns @(stdout, stderr). Throws on timeout.
function Invoke-Raw([string]$code, [int]$ms = 10000) {
  $bytes = [Text.Encoding]::ASCII.GetBytes($code)
  for ($i = 0; $i -lt $bytes.Length; $i += 256) {
    $n = [Math]::Min(256, $bytes.Length - $i); $p.Write($bytes, $i, $n); Start-Sleep -Milliseconds 25
  }
  $p.Write(([string][char]4))
  $r = Read-Until ([string][char]4+">") $ms
  if (-not $r.EndsWith([string][char]4+">")) { throw "device did not answer (timeout)" }
  $r = $r -replace '^OK', ''
  $parts = $r -split ([string][char]4)
  return @($parts[0], $parts[1])
}

$status = 'MISMATCH'; $remoteSize = -1
try {
  $p.Write(("`r"+[char]3+[char]3))                         # Ctrl-C twice: stop main.py if it is running
  Start-Sleep -Milliseconds 300; $null = $p.ReadExisting()
  $p.Write(("`r"+[char]1))
  $null = Read-Until "raw REPL; CTRL-B to exit`r`n>" 3000
  $r = Invoke-Raw "import binascii`r`n_f=open('$RemotePath','wb')`r`n"
  if ($r[1].Trim()) { throw "open failed: $($r[1].Trim())" }
  try {
    for ($i = 0; $i -lt $data.Length; $i += $ChunkBytes) {
      $n = [Math]::Min($ChunkBytes, $data.Length - $i)
      $b64 = [Convert]::ToBase64String($data, $i, $n)
      $r = Invoke-Raw "_f.write(binascii.a2b_base64('$b64'))`r`n"
      if ($r[1].Trim()) { throw "write failed at offset ${i}: $($r[1].Trim())" }
    }
  } finally {
    $null = Invoke-Raw "_f.close()`r`ndel _f`r`n"
  }
  $verify = @"
import hashlib,binascii,os
_h=hashlib.sha256()
with open('$RemotePath','rb') as _g:
    while True:
        _b=_g.read(512)
        if not _b: break
        _h.update(_b)
print(binascii.hexlify(_h.digest()).decode(),os.stat('$RemotePath')[6])
del _h,_g,_b
"@
  $r = Invoke-Raw ($verify -replace "`r?`n", "`r`n")
  if ($r[1].Trim()) { throw "verify failed: $($r[1].Trim())" }
  $f = $r[0].Trim() -split '\s+'
  $remoteHash = $f[0]; $remoteSize = [int64]$f[1]
  if ($remoteHash -eq $localHash -and $remoteSize -eq $data.Length) { $status = 'MATCH' }
} finally {
  $p.Write(([string][char]2))
  Start-Sleep -Milliseconds 200; $null = $p.ReadExisting(); $p.Close()
}
"$RemotePath size local=$($data.Length) device=$remoteSize $status"
if ($status -ne 'MATCH') { exit 1 }
