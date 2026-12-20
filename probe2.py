"""Sondagem 2: status de carga do Razer e varredura de comandos 0x66 do HyperX."""
import time
import hid
from probe import razer_report


def razer(cmd):
    d = next(d for d in hid.enumerate(0x1532, 0x007B) if d["interface_number"] == 0)
    h = hid.device()
    h.open_path(d["path"])
    h.send_feature_report(b"\x00" + razer_report(0x1F, 0x07, cmd))
    time.sleep(0.08)
    resp = bytes(h.get_feature_report(0x00, 91))[1:]
    h.close()
    return resp[0], resp[8:12].hex()


print("Razer bateria (0x80):", razer(0x80))
print("Razer carregando (0x84):", razer(0x84))

d = next(d for d in hid.enumerate(0x03F0, 0x05B7) if d["usage_page"] == 0xFF13)
h = hid.device()
h.open_path(d["path"])
h.set_nonblocking(True)
for cmd in range(0x80, 0xA0):
    h.write(bytes([0x66, cmd]) + bytes(60))
    end = time.time() + 0.4
    while time.time() < end:
        data = h.read(64)
        if data:
            data = bytes(data)
            if data[:2] == bytes([0x66, cmd]):
                print(f"HyperX 66 {cmd:02x}: {data[:12].hex()}")
            break
        time.sleep(0.01)
h.close()
