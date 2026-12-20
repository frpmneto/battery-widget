"""Sondagem: descobre como ler a bateria do mouse Razer e do fone HyperX."""
import time
import hid


def razer_report(tid, cls, cid, size=0x02):
    r = bytearray(90)
    r[1] = tid
    r[5] = size
    r[6] = cls
    r[7] = cid
    crc = 0
    for b in r[2:88]:
        crc ^= b
    r[88] = crc
    return bytes(r)


def probe_razer():
    print("=== Razer ===")
    for pid in (0x007B, 0x007E):
        for d in hid.enumerate(0x1532, pid):
            if d["interface_number"] != 0:
                continue
            for tid in (0x1F, 0xFF, 0x3F):
                try:
                    h = hid.device()
                    h.open_path(d["path"])
                    h.send_feature_report(b"\x00" + razer_report(tid, 0x07, 0x80))
                    time.sleep(0.08)
                    resp = h.get_feature_report(0x00, 91)
                    h.close()
                    resp = bytes(resp)
                    if resp and resp[0] == 0:  # hidapi inclui o report id
                        resp = resp[1:]
                    print(f"pid={pid:#06x} up={d['usage_page']:#x}/{d['usage']:#x} tid={tid:#04x} "
                          f"status={resp[0]} cls={resp[6]:#x} id={resp[7]:#x} args={resp[8:12].hex()}")
                except Exception as e:
                    print(f"pid={pid:#06x} tid={tid:#04x} erro: {e}")


def probe_hyperx():
    print("=== HyperX ===")
    devs = [d for d in hid.enumerate(0x03F0, 0x05B7) if d["usage_page"] == 0xFF13]
    if not devs:
        print("interface 0xff13 nao encontrada")
        return
    h = hid.device()
    h.open_path(devs[0]["path"])
    h.set_nonblocking(True)
    print("Ouvindo relatorios espontaneos por 5s...")
    end = time.time() + 5
    while time.time() < end:
        data = h.read(64)
        if data:
            print("espontaneo:", bytes(data).hex())
        time.sleep(0.02)
    candidates = {
        "cloud3s 0c-bateria": bytes([0x0C, 0x02, 0x03, 0x01, 0x00, 0x06]),
        "alpha-wireless 21bb0b": bytes([0x21, 0xBB, 0x0B]),
        "cloud2-wireless 06ffbb02": bytes([0x06, 0xFF, 0xBB, 0x02]),
        "flight 21ff05": bytes([0x21, 0xFF, 0x05]),
        "alpha2 66 89": bytes([0x66, 0x89]),
    }
    for name, req in candidates.items():
        pkt = req + bytes(64 - len(req))
        try:
            n = h.write(pkt)
        except Exception as e:
            print(f"{name}: erro ao escrever: {e}")
            continue
        got = []
        end = time.time() + 1.0
        while time.time() < end:
            data = h.read(64)
            if data:
                got.append(bytes(data).hex())
            time.sleep(0.01)
        print(f"{name}: escreveu {n} bytes; respostas: {got if got else 'nenhuma'}")
    h.close()


if __name__ == "__main__":
    probe_razer()
    probe_hyperx()
