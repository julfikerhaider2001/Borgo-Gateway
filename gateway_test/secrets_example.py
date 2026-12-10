# Copy to secrets.py (gitignored), fill in, and upload next to main.py.
UPLINK = 'eth'                  # 'eth' (RJ45 cable to your router) or 'wifi'
WIFI_SSID = 'your-wifi'         # only used when UPLINK = 'wifi'
WIFI_PASS = 'your-password'
MQTT_HOST = 'broker.hivemq.com' # public test broker; use your PC's IP for a local Mosquitto
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASS = None
RS485_BAUD = 9600
PERIOD_S = 5
