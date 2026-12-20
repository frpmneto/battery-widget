"""Sonda o MCHOSE GX87 (0C45:FEFE) nas interfaces vendor FF60 (somente leitura)."""
import hid, time, sys

VID, PID = 0x0C45, 0xFEFE

def hexs(b):
    return " ".join(f"{x:02X}" for x in b)

def open_if(iface):
    for d in hid.enumerate(VID, PID):
        if d["interface_number"] == iface and d["usage_page"] == 0xFF60:
            h = hid.device()
            h.open_path(d["path"])
            h.set_nonblocking(True)
            return h
    return None

def listen(h, secs=0.6):
    out = []
    end = time.time() + secs
    while time.time() < end:
        r = h.read(128)
        if r:
            out.append(r)
        else:
            time.sleep(0.01)
    return out

def send(h, size, payload, label):
    buf = [0x00] + payload + [0] * (size - len(payload))
    try:
        n = h.write(buf)
    except Exception as e:
        print(f"  {label}: write erro {e}")
        return
    resps = listen(h)
    print(f"  {label}: write={n} -> {len(resps)} resp")
    for r in resps:
        print("     ", hexs(r[:40]))

for iface, size in ((3, 32), (4, 64)):
    h = open_if(iface)
    print(f"== interface {iface} (report {size}) aberta={bool(h)}")
    if not h:
        continue
    print("  passivo:", [hexs(r[:20]) for r in listen(h, 1.0)])
    # VIA: 0x01 id_get_protocol_version ; 0x02 id_get_keyboard_value (0x01 uptime)
    send(h, size, [0x01], "VIA get_protocol_version")
    send(h, size, [0x02, 0x01], "VIA get_keyboard_value uptime")
    h.close()

print("== Sonix 20 01 / AA 10 na interface 3")
h = open_if(3)
req = [0x20, 0x01] + [0] * 29
req.append(sum(req) & 0xFF)
for i in range(2):
    send(h, 32, req, f"20 01 (#{i+1})")
for addr, last in ((0, 0), (24, 1)):
    send(h, 32, [0xAA, 0x10, 24, addr & 0xFF, addr >> 8, 0, last], f"AA 10 addr {addr}")
h.close()
