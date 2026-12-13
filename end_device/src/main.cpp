// Gate 5 end device for the ECM50-A07 gateway bench test.
// ESP32 DevKit V1 (ESP32-WROOM-32), Arduino framework, PubSubClient 2.8.
//
// Talks to the gateway only through the public broker broker.hivemq.com:1883 (bench only: no TLS, no auth).
//   end device -> gateway : every CMD_PERIOD_MS publishes "ed <id> <seq>" to GW/led/set (the gateway's only
//                           allowed remote command: it blinks the WIFI LED and echoes the payload to GW/led/ack)
//   gateway -> end device : GW/io every 5 s, GW/led/ack, GW/status
// Results, published under ED = borgo/enddev/<id>:
//   ED/status  online / offline (retained, last will)
//   ED/rtt     "<seq> <ms>"  one line per acknowledged command (end device -> broker -> gateway -> broker -> end device)
//   ED/report  JSON every REPORT_PERIOD_MS: counters, RTT max, heap, Wi-Fi RSSI, reconnects
// Never prints the Wi-Fi name or password. Incoming payloads are length-checked before use.
#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#if __has_include("secrets.h")
#include "secrets.h"
#else
#warning "secrets.h missing: building with secrets.example.h placeholders (this image cannot join Wi-Fi)"
#include "secrets.example.h"
#endif

static const char *FW_NAME = "borgo-enddev-gate5";
static const char *FW_VERSION = "1.0.1";
static const char *MQTT_HOST = "broker.hivemq.com";
static const uint16_t MQTT_PORT = 1883;
static const char *GW = "borgo/ecm50/14c19fc14e50";
static const uint32_t CMD_PERIOD_MS = 10000;
static const uint32_t REPORT_PERIOD_MS = 60000;
static const uint32_t IO_GAP_MS = 7500;        // gateway io is every 5 s; a gap above 7.5 s counts as missed
static const uint32_t ACK_TIMEOUT_MS = 5000;
static const size_t SLOTS = 32;

WiFiClient net;
PubSubClient mqtt(net);
char devId[16], edRoot[40], clientId[40];
char tGwIo[64], tGwAck[64], tGwStatus[64], tGwSet[64], tEdStatus[64], tEdRtt[64], tEdReport[64];

struct Pending { uint32_t seq; uint32_t sentMs; bool open; };
Pending pend[SLOTS];
uint32_t seqNo = 0, sent = 0, acks = 0, lateOrLost = 0, rttMax = 0, rttSum = 0;
uint32_t ioRx = 0, ioGaps = 0, lastIoMs = 0, gwOffline = 0, mqttConnects = 0, wifiDrops = 0;
uint32_t lastCmdMs = 0, lastReportMs = 0, lastTryMs = 0;
volatile uint32_t wifiDropsIsr = 0;

static void onWifiEvent(WiFiEvent_t e) {
  if (e == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) wifiDropsIsr++;
}

static void onMessage(char *topic, byte *payload, unsigned int len) {
  char msg[256];
  if (len >= sizeof(msg)) return;                  // reject oversize payloads
  memcpy(msg, payload, len);
  msg[len] = 0;
  uint32_t now = millis();
  if (strcmp(topic, tGwIo) == 0) {
    if (lastIoMs && now - lastIoMs > IO_GAP_MS) ioGaps++;
    lastIoMs = now;
    ioRx++;
  } else if (strcmp(topic, tGwAck) == 0) {
    char id[16];
    unsigned long seq;
    if (sscanf(msg, "ed %15s %lu", id, &seq) != 2 || strcmp(id, devId) != 0) return;  // not ours
    Pending &p = pend[seq % SLOTS];
    if (!p.open || p.seq != seq) return;
    p.open = false;
    uint32_t rtt = now - p.sentMs;
    acks++; rttSum += rtt; if (rtt > rttMax) rttMax = rtt;
    char line[32];
    snprintf(line, sizeof(line), "%lu %lu", (unsigned long)seq, (unsigned long)rtt);
    mqtt.publish(tEdRtt, line);
    Serial.printf("ack seq %lu rtt %lu ms\n", (unsigned long)seq, (unsigned long)rtt);
  } else if (strcmp(topic, tGwStatus) == 0) {
    if (strcmp(msg, "offline") == 0) gwOffline++;
    Serial.printf("gateway status: %s\n", msg);
  }
}

static bool mqttUp() {
  if (!mqtt.connect(clientId, tEdStatus, 1, true, "offline")) {
    Serial.printf("MQTT connect failed, state %d\n", mqtt.state());
    return false;
  }
  mqttConnects++;
  mqtt.publish(tEdStatus, "online", true);
  mqtt.subscribe(tGwIo);
  mqtt.subscribe(tGwAck);
  mqtt.subscribe(tGwStatus);
  Serial.printf("MQTT connected (connect #%lu)\n", (unsigned long)mqttConnects);
  return true;
}

static void sendCommand(uint32_t now) {
  seqNo++;
  Pending &p = pend[seqNo % SLOTS];
  if (p.open) lateOrLost++;                         // slot reused while still unanswered
  p = {seqNo, now, true};
  char msg[40];
  snprintf(msg, sizeof(msg), "ed %s %lu", devId, (unsigned long)seqNo);
  if (mqtt.publish(tGwSet, msg)) sent++;
}

static void report(uint32_t now) {
  uint32_t open = 0;
  for (auto &p : pend) if (p.open && now - p.sentMs > ACK_TIMEOUT_MS) open++;
  char js[300];
  snprintf(js, sizeof(js),
           "{\"up_s\":%lu,\"sent\":%lu,\"acks\":%lu,\"unanswered\":%lu,\"lost\":%lu,\"rtt_avg_ms\":%lu,"
           "\"rtt_max_ms\":%lu,\"io_rx\":%lu,\"io_gaps\":%lu,\"gw_offline\":%lu,\"mqtt_connects\":%lu,"
           "\"wifi_drops\":%lu,\"heap_free\":%lu,\"heap_min\":%lu,\"rssi\":%d}",
           (unsigned long)(now / 1000), (unsigned long)sent, (unsigned long)acks, (unsigned long)open,
           (unsigned long)lateOrLost, (unsigned long)(acks ? rttSum / acks : 0), (unsigned long)rttMax,
           (unsigned long)ioRx, (unsigned long)ioGaps, (unsigned long)gwOffline, (unsigned long)mqttConnects,
           (unsigned long)wifiDropsIsr, (unsigned long)ESP.getFreeHeap(), (unsigned long)ESP.getMinFreeHeap(),
           WiFi.RSSI());
  mqtt.publish(tEdReport, js);
  Serial.println(js);
}

void setup() {
  Serial.begin(115200);
  delay(200);
  uint64_t mac = ESP.getEfuseMac();
  snprintf(devId, sizeof(devId), "%06lx", (unsigned long)((mac >> 24) & 0xFFFFFF));
  snprintf(edRoot, sizeof(edRoot), "borgo/enddev/%s", devId);
  snprintf(clientId, sizeof(clientId), "borgo-enddev-%s", devId);
  snprintf(tGwIo, sizeof(tGwIo), "%s/io", GW);
  snprintf(tGwAck, sizeof(tGwAck), "%s/led/ack", GW);
  snprintf(tGwStatus, sizeof(tGwStatus), "%s/status", GW);
  snprintf(tGwSet, sizeof(tGwSet), "%s/led/set", GW);
  snprintf(tEdStatus, sizeof(tEdStatus), "%s/status", edRoot);
  snprintf(tEdRtt, sizeof(tEdRtt), "%s/rtt", edRoot);
  snprintf(tEdReport, sizeof(tEdReport), "%s/report", edRoot);
  Serial.printf("\n%s %s, built %s %s\n", FW_NAME, FW_VERSION, __DATE__, __TIME__);
  Serial.printf("device %s, topics under %s, gateway %s\n", devId, edRoot, GW);

  WiFi.onEvent(onWifiEvent);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setKeepAlive(60);
  mqtt.setBufferSize(512);
  mqtt.setCallback(onMessage);
}

void loop() {
  uint32_t now = millis();
  if (WiFi.status() != WL_CONNECTED) {
    yield();
    return;                                         // the Wi-Fi driver reconnects by itself
  }
  if (!mqtt.connected()) {
    if (now - lastTryMs > 5000 || lastTryMs == 0) {
      lastTryMs = now;
      Serial.printf("Wi-Fi up, IP %s, RSSI %d dBm\n", WiFi.localIP().toString().c_str(), WiFi.RSSI());
      mqttUp();
    }
    yield();
    return;
  }
  mqtt.loop();
  if (now - lastCmdMs >= CMD_PERIOD_MS) { lastCmdMs = now; sendCommand(now); }
  if (now - lastReportMs >= REPORT_PERIOD_MS) { lastReportMs = now; report(now); }
  yield();
}
