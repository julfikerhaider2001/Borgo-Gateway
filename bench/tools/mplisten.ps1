param([string]$Port = 'COM4', [int]$Seconds = 30, [switch]$Reset)
# Print everything the gateway writes on its USB serial for $Seconds, each line stamped with PC time.
# -Reset: first stop the running program (Ctrl-C), then machine.reset() from the raw REPL, so the whole boot log is captured.
# DTR/RTS stay low, so opening the port does not reset the board by itself.
# Usage (from Git Bash):
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mplisten.ps1 -Port COM4 -Seconds 60 [-Reset]
$p = New-Object System.IO.Ports.SerialPort $Port,115200,'None',8,'One'
$p.DtrEnable = $false; $p.RtsEnable = $false
$p.Encoding = [Text.Encoding]::GetEncoding(28591)
$p.Open()
if ($Reset) {
  $p.Write(("`r"+[char]3+[char]3)); Start-Sleep -Milliseconds 300; $null = $p.ReadExisting()
  $p.Write(("`r"+[char]1)); Start-Sleep -Milliseconds 300; $null = $p.ReadExisting()
  $p.Write("import machine`r`nmachine.reset()`r`n" + [char]4)
}
$sw = [Diagnostics.Stopwatch]::StartNew(); $buf = ''
while ($sw.ElapsedMilliseconds -lt ($Seconds * 1000)) {
  $buf += $p.ReadExisting()
  while (($i = $buf.IndexOf("`n")) -ge 0) {
    $line = $buf.Substring(0, $i).TrimEnd("`r"); $buf = $buf.Substring($i + 1)
    "{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $line
  }
  Start-Sleep -Milliseconds 50
}
if ($buf.Trim()) { "{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $buf.TrimEnd() }
$p.Close()
