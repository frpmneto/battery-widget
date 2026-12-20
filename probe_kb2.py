from probe_kb import open_if, send
h = open_if(4)
req = [0x20, 0x01] + [0] * 29; req.append(sum(req) & 0xFF)
send(h, 64, req, "if4 20 01")
send(h, 64, [0xAA, 0x10, 24, 0, 0, 0, 0], "if4 AA 10 addr 0")
send(h, 64, [0xAA, 0x10, 24, 24, 0, 0, 1], "if4 AA 10 addr 24")
h.close()
