# Gate 1 step 5: W5500 answers over SPI. No cable: link down expected. MAC left unchanged.
import network, time
from machine import SPI, Pin
try:
    lan = network.LAN(spi=SPI(1, sck=Pin(12), mosi=Pin(11), miso=Pin(13)),
                      phy_type=network.PHY_W5500, phy_addr=0,
                      cs=Pin(47), int=Pin(14), reset=Pin(48))
    print('constructor: OK')
except Exception as e:
    lan = None
    print('constructor: FAIL', repr(e))
if lan:
    try:
        lan.active(True)
        time.sleep(1)
        print('active:', lan.active())
        print('status:', lan.status())
        print('isconnected:', lan.isconnected())
        try:
            m = lan.config('mac')
            print('mac:', ':'.join('%02x' % x for x in m))
        except Exception as e:
            print('mac: ERROR', repr(e))
    except Exception as e:
        print('W5500 ERROR', repr(e))
    finally:
        lan.active(False)
        print('active_after:', lan.active())
