param([string]$Port = 'COM3', [int]$WaitMs = 3000)
# Hard-reset the gateway with machine.reset() from the raw REPL, then confirm the friendly '>>>' prompt.
# machine.reset() never returns the raw-REPL end marker, so the script just waits $WaitMs and presses Enter.
# Usage (from Git Bash):
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mpreset.ps1 [-Port COM3]
# DTR/RTS stay low. Control characters: [char]1 raw REPL, [char]3 Ctrl-C, [char]4 execute.
$p = New-Object System.IO.Ports.SerialPort $Port,115200,'None',8,'One'
$p.DtrEnable = $false; $p.RtsEnable = $false
$p.Encoding = [Text.Encoding]::GetEncoding(28591)
$p.Open()
function Read-Until([string]$end, [int]$ms) {
  $sw = [Diagnostics.Stopwatch]::StartNew(); $b = ''
  while ($sw.ElapsedMilliseconds -lt $ms) {
    $b += $p.ReadExisting()
    if ($end -and $b.Contains($end)) { break }
    Start-Sleep -Milliseconds 30
  }
  return $b
}
$p.Write(("`r"+[char]3+[char]3))                          # stop anything running
Start-Sleep -Milliseconds 200; $null = $p.ReadExisting()
$p.Write(("`r"+[char]1))                                   # raw REPL
$null = Read-Until "raw REPL; CTRL-B to exit`r`n>" 3000
$p.Write("import machine`r`nmachine.reset()`r`n" + [char]4)
$boot = Read-Until '' $WaitMs                              # boot log arrives here
$p.Write("`r`n")
$prompt = Read-Until '>>>' 3000
$p.Close()
$banner = ($boot + $prompt) -split "`r?`n" | Where-Object { $_ -match 'MicroPython|rst:|>>>' }
"--- RESET ---"; $banner
if (($boot + $prompt).Contains('>>>')) { 'PROMPT_OK' } else { 'PROMPT_MISSING'; exit 1 }
