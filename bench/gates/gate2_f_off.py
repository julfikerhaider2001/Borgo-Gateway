# Gate 2 step 7: Wi-Fi off, file listing (only /boot.py and /secrets.py expected).
import network, os
wlan = network.WLAN(network.STA_IF)
if wlan.active():
    wlan.disconnect()
wlan.active(False)
print('wlan_active:', wlan.active(), 'connected:', wlan.isconnected())
print('listing:', [(e[0], os.stat('/' + e[0])[6]) for e in os.ilistdir('/')])
