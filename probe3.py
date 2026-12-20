"""Sondagem 3: mouse Razer no dock (carregando). Testa todos os PIDs/interfaces/transaction ids."""
import time
import hid
from probe import razer_report

seen = sorted({(d["product_id"], d["interface_number"], d["usage_page"], d["usage"], d["path"])
               for d in hid.enumerate(0x1532)}, key=lambda x: (x[0], x[1]))
for pid, iface, page, usage, path in seen:
    print(f"pid={pid:#06x} iface={iface} up={page:#x}/{usage:#x}")
print()
for pid, iface, page, usage, path in seen:
    if iface not in (0,) and not (page == 0x1 and usage == 0x2):
        continue
    for tid in (0x1F, 0x3F, 0xFF, 0x08):
        for cmd in (0x80, 0x84):
            try:
                h = hid.device()
                h.open_path(path)
                h.send_feature_report(b"\x00" + razer_report(tid, 0x07, cmd))
                time.sleep(0.1)
                r = bytes(h.get_feature_report(0x00, 91))[1:]
                h.close()
                print(f"pid={pid:#06x} if={iface} tid={tid:#04x} cmd={cmd:#x} status={r[0]} args={r[8:11].hex()}")
            except Exception as e:
                print(f"pid={pid:#06x} if={iface} tid={tid:#04x} cmd={cmd:#x} erro {e}")
