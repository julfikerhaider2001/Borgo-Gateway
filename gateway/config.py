# Non-secret settings for the bench test. Read before secrets.py, so values here win.
# Credentials (Wi-Fi password, MQTT user) stay in secrets.py, which is gitignored.
UPLINK = 'wifi'                 # 'wifi' or 'eth'
WIFI_TXPOWER = 8                # dBm. Bench rule: 13 or less
ALLOW_REMOTE_OUTPUTS = False    # False: relays, LoRa send and RS485 send can't be driven from MQTT or the web page
PERIOD_S = 5                    # seconds between io publishes
