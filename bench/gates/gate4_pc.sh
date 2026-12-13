#!/usr/bin/env bash
# Gate 4 PC side. Run from the repo root in Git Bash:  bash bench/gates/gate4_pc.sh [COMx] [logdir] [noreset]
# Records the gateway's serial log and all its MQTT topics while main.py starts, fetches the status page,
# checks that a relay command over MQTT is ignored and that led/set is acknowledged.
# With "noreset" it only listens: use that straight after a manual power cycle.
set -u
PORT=${1:-COM4}; LOG=${2:-.}; MODE=${3:-reset}
M="/c/Program Files/mosquitto"; T=borgo/ecm50/14c19fc14e50
SUBLOG="$LOG/g4_sub.log"; SERLOG="$LOG/g4_serial.log"
nap() { powershell.exe -NoProfile -Command "Start-Sleep -Milliseconds $1"; }
: > "$SUBLOG"

( "$M/mosquitto_sub.exe" -h broker.hivemq.com -t "$T/#" -R -v -W 150 \
    | while IFS= read -r l; do echo "$EPOCHREALTIME $l"; done >> "$SUBLOG" ) &
nap 3000
echo "pc_start $EPOCHREALTIME $(date '+%H:%M:%S')"
if [ "$MODE" = reset ]; then R=-Reset; else R=; fi
powershell.exe -NoProfile -ExecutionPolicy Bypass -File bench/tools/mplisten.ps1 -Port "$PORT" -Seconds 100 $R > "$SERLOG" 2>&1 &
LPID=$!

for i in $(seq 1 60); do grep -q "$T/status online" "$SUBLOG" && break; nap 1000; done
IP=$(grep -o 'open http://[0-9.]*' "$SERLOG" | head -1 | sed 's#open http://##')
echo "ip_from_serial: ${IP:-unknown}"
nap 3000
if [ -n "$IP" ]; then
  echo "===== GET / (first 200 chars)"; curl -s -m 5 -w '\nhttp_code=%{http_code} time_s=%{time_total}\n' "http://$IP/" | head -c 200; echo
  curl -s -m 5 -o /dev/null -w 'GET / http_code=%{http_code} bytes=%{size_download} time_s=%{time_total}\n' "http://$IP/"
  echo "===== GET /api"; curl -s -m 5 -w '\nhttp_code=%{http_code} time_s=%{time_total}\n' "http://$IP/api"
  echo "===== POST /do1/1 (must be refused)"; curl -s -m 5 -X POST -w '\nhttp_code=%{http_code}\n' "http://$IP/do1/1"
fi
echo "===== MQTT do1/set 1 (must be ignored)"
"$M/mosquitto_pub.exe" -h broker.hivemq.com -t "$T/do1/set" -m 1
nap 2000
echo "===== MQTT led/set (must blink and ack)"
SENT=$EPOCHREALTIME
"$M/mosquitto_pub.exe" -h broker.hivemq.com -t "$T/led/set" -m "blink $SENT"
wait $LPID
nap 2000
taskkill //F //IM mosquitto_sub.exe > /dev/null 2>&1
echo "===== serial log"; cat "$SERLOG"
echo "===== broker log"; cat "$SUBLOG"
echo "===== analysis"
awk -v T="$T" '
  $2==T"/io" { n++; t[n]=$1; last=$0 }
  $2==T"/status" { print "status:", $3, "at", $1 }
  $2==T"/led/ack" { printf "led_ack after %.2f s (includes mosquitto_pub connect)\n", $1-$4 }
  END {
    printf "io messages: %d\n", n
    for (i=2;i<=n;i++){ d=t[i]-t[i-1]; s=s sprintf("%.1f ",d); if(d>mx)mx=d; if(mn==""||d<mn)mn=d }
    print "io intervals_s:", s; printf "interval min %.2f max %.2f\n", mn, mx
    print "last io:", last
  }' "$SUBLOG"
