param([string]$CodeFile, [int]$TimeoutMs = 15000, [string]$Port = 'COM3')
# Run a MicroPython snippet on the gateway via raw REPL and print its stdout/stderr.
# Usage (from Git Bash):
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mpexec.ps1 -CodeFile <file.py> [-TimeoutMs 15000] [-Port COM3]
# DTR/RTS stay low so opening the port does not reset the ESP32-S3.
# Windows PowerShell 5.1 has no `x01 escape: control characters are written as [char]N.
#   [char]1 = Ctrl-A enter raw REPL, [char]4 = Ctrl-D execute, [char]2 = Ctrl-B back to friendly REPL.
$code = [IO.File]::ReadAllText($CodeFile)
$p = New-Object System.IO.Ports.SerialPort $Port,115200,'None',8,'One'
$p.DtrEnable = $false; $p.RtsEnable = $false
$p.Encoding = [Text.Encoding]::GetEncoding(28591)   # Latin-1: bytes pass through unchanged
$p.Open()
function Read-Until([string]$end, [int]$ms) {
  $sw = [Diagnostics.Stopwatch]::StartNew(); $b = ''
  while ($sw.ElapsedMilliseconds -lt $ms) {
    $b += $p.ReadExisting()
    if ($b.Contains($end)) { break }
    Start-Sleep -Milliseconds 30
  }
  return $b
}
$p.Write(("`r"+[char]3+[char]3))                           # Ctrl-C twice: stop main.py if it is running
Start-Sleep -Milliseconds 300; $null = $p.ReadExisting()
$p.Write(("`r"+[char]1))                                   # enter raw REPL
$null = Read-Until "raw REPL; CTRL-B to exit`r`n>" 3000
$bytes = [Text.Encoding]::UTF8.GetBytes($code)
for ($i = 0; $i -lt $bytes.Length; $i += 256) {           # 256-byte chunks, paced for the UART RX buffer
  $n = [Math]::Min(256, $bytes.Length - $i); $p.Write($bytes, $i, $n); Start-Sleep -Milliseconds 20
}
$p.Write(([string][char]4))                                # execute
$out = Read-Until ([string][char]4+">") $TimeoutMs         # reply: OK <stdout> ^D <stderr> ^D >
$p.Write(([string][char]2))                                # back to friendly REPL
Start-Sleep -Milliseconds 200; $null = $p.ReadExisting(); $p.Close()
$out = $out -replace '^OK', ''
$parts = $out -split ([string][char]4)
"--- STDOUT ---"; $parts[0]
if ($parts.Length -gt 1 -and $parts[1].Trim()) { "--- STDERR ---"; $parts[1] }
