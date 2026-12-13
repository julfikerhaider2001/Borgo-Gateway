#!/usr/bin/env bash
# Gate 3 PC side. Run from the repo root in Git Bash:  bash bench/gates/gate3_pc.sh [COMx] [logdir]
# Starts a timestamped subscriber, runs bench/gates/gate3_a_session.py on the gateway, sends 20 pings once the
# gateway is online, then reports round trips, last-will timing and reconnect timing.
# Timestamps: bash $EPOCHREALTIME when each line arrives (mosquitto_sub's %U is not supported on Windows).
set -u
PORT=${1:-COM4}
LOG=${2:-.}
M="/c/Program Files/mosquitto"
T=borgo/ecm50/14c19fc14e50
SUBLOG="$LOG/g3_sub.log"; DEVLOG="$LOG/g3_dev.log"
nap() { powershell.exe -NoProfile -Command "Start-Sleep -Milliseconds $1"; }
: > "$SUBLOG"

( "$M/mosquitto_sub.exe" -h broker.hivemq.com -t "$T/status" -t "$T/bench/#" -v -W 330 \
    | while IFS= read -r l; do echo "$EPOCHREALTIME $l"; done >> "$SUBLOG" ) &
SUBPID=$!
nap 3000
echo "pc_start $EPOCHREALTIME"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mpexec.ps1 -Port "$PORT" \
    -CodeFile bench/gates/gate3_a_session.py -TimeoutMs 300000 > "$DEVLOG" 2>&1 &
DEVPID=$!

for i in $(seq 1 60); do grep -q "$T/status online" "$SUBLOG" && break; nap 1000; done
grep -q "$T/status online" "$SUBLOG" || { echo "gateway never came online"; wait $DEVPID; cat "$DEVLOG"; exit 1; }
nap 2000
( for n in $(seq -w 1 20); do echo "ping$n $EPOCHREALTIME"; nap 700; done ) \
    | "$M/mosquitto_pub.exe" -h broker.hivemq.com -t "$T/bench/ping" -l
echo "pings_sent 20"

wait $DEVPID
nap 3000
taskkill //F //IM mosquitto_sub.exe > /dev/null 2>&1   # stop the listener now instead of waiting out -W
wait $SUBPID 2>/dev/null
echo "===== gateway output"; cat "$DEVLOG"
echo "===== broker log (pc time, topic, payload)"; cat "$SUBLOG"
echo "===== analysis"
awk -v T="$T" '
  $2==T"/bench/pong" { n++; r[n]=($1-$4)*1000; printf "%s rtt_ms=%.0f\n", $3, r[n] }
  $2==T"/bench/cut"  { cut=$1 }
  $2==T"/status" && $3=="online"  { on++; online[on]=$1 }
  $2==T"/status" && $3=="offline" { off=$1 }
  END {
    asort(r)
    printf "pongs: %d/20  median_ms: %.0f  min_ms: %.0f  max_ms: %.0f\n", n, r[int((n+1)/2)], r[1], r[n]
    if (cut && off) printf "last_will_after_cut_s: %.1f\n", off-cut; else print "last_will: NOT SEEN"
    if (on>=2) printf "second_online_after_cut_s: %.1f  (radio off for 120 s, so reconnect took %.1f s)\n", online[2]-cut, online[2]-cut-120
    if (off && on>=2) printf "offline_before_second_online_s: %.1f\n", online[2]-off
  }' "$SUBLOG"
