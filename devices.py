"""Leitura da bateria direto pela USB (HID).

Razer Viper Ultimate (receptor sem fio, VID 1532 PID 007B):
    relatório de feature de 90 bytes no estilo openrazer; classe 0x07,
    comando 0x80 = nível (0-255 em args[1]), 0x84 = carregando (0/1 em args[1]).

HyperX Cloud III Wireless (receptor, VID 03F0 PID 05B7, interface vendor 0xFF13):
    escrever relatório 0x66 0x89 -> resposta 66 89 <mV hi> <mV lo> <percent>;
    0x66 0x8A -> resposta 66 8A <carregando 0/1>.
    Descoberto por sondagem; não documentado oficialmente.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import hid


@dataclass
class Reading:
    percent: int | None          # None = indisponível (desligado/desconectado)
    charging: bool | None = None
    detail: str = ""


# ---------------------------------------------------------------- Razer
RAZER_VID, RAZER_PID = 0x1532, 0x007B


def _razer_packet(cmd_class: int, cmd_id: int, size: int = 0x02, tid: int = 0x1F) -> bytes:
    r = bytearray(90)
    r[1], r[5], r[6], r[7] = tid, size, cmd_class, cmd_id
    crc = 0
    for b in r[2:88]:
        crc ^= b
    r[88] = crc
    return bytes(r)


def _razer_query(h: "hid.device", cmd_id: int, attempts: int = 30) -> int | None:
    """Envia o comando e espera a resposta *dele*.

    O Razer Synapse usa o mesmo canal o tempo todo (ex.: RGB do dock, comando 0x0F/0x03),
    então respostas de outros comandos aparecem no meio: ignoramos e tentamos de novo.
    """
    for _ in range(attempts):
        h.send_feature_report(b"\x00" + _razer_packet(0x07, cmd_id))
        for _ in range(6):
            time.sleep(0.02)
            resp = bytes(h.get_feature_report(0x00, 91))
            if len(resp) == 91:
                resp = resp[1:]
            if resp[6] != 0x07 or resp[7] != cmd_id:
                continue                    # resposta de outro comando (Synapse)
            status = resp[0]
            if status == 0x02:
                return resp[9]
            if status in (0x04, 0x05):      # timeout / não suportado: mouse desligado
                return None
            break                           # ocupado/falhou: reenviar
    return None


def read_razer() -> Reading:
    paths = [d["path"] for d in hid.enumerate(RAZER_VID, RAZER_PID) if d["interface_number"] == 0]
    if not paths:
        return Reading(None, detail="receptor não encontrado")
    h = hid.device()
    try:
        h.open_path(paths[0])
        level = _razer_query(h, 0x80)
        if level is None:
            return Reading(None, detail="mouse desligado ou dormindo")
        charging = _razer_query(h, 0x84)
        return Reading(round(level * 100 / 255), bool(charging) if charging is not None else None)
    except OSError as e:
        return Reading(None, detail=f"erro: {e}")
    finally:
        h.close()


# --------------------------------------------------------------- HyperX
HYPERX_VID, HYPERX_PID, HYPERX_PAGE = 0x03F0, 0x05B7, 0xFF13


def _hyperx_cmd(h: "hid.device", cmd: int, timeout: float = 1.0) -> bytes | None:
    h.write(bytes([0x66, cmd]) + bytes(60))
    end = time.time() + timeout
    while time.time() < end:
        data = h.read(64)
        if data:
            data = bytes(data)
            if data[:2] == bytes([0x66, cmd]):
                return data
        else:
            time.sleep(0.01)
    return None


def read_hyperx() -> Reading:
    paths = [d["path"] for d in hid.enumerate(HYPERX_VID, HYPERX_PID) if d["usage_page"] == HYPERX_PAGE]
    if not paths:
        return Reading(None, detail="receptor não encontrado")
    h = hid.device()
    try:
        h.open_path(paths[0])
        h.set_nonblocking(True)
        resp = _hyperx_cmd(h, 0x89)
        if resp is None:
            return Reading(None, detail="sem resposta")
        mv = (resp[2] << 8) | resp[3]
        pct = resp[4]
        if mv == 0 and pct == 0:
            return Reading(None, detail="fone desligado")
        chg = _hyperx_cmd(h, 0x8A)
        charging = bool(chg[2]) if chg is not None else None
        return Reading(min(pct, 100), charging, detail=f"{mv} mV")
    except OSError as e:
        return Reading(None, detail=f"erro: {e}")
    finally:
        h.close()


DEVICES = {
    "mouse": ("Mouse · Razer Viper Ultimate", read_razer),
    "fone": ("Fone · HyperX Cloud III Wireless", read_hyperx),
}

if __name__ == "__main__":
    for key, (name, fn) in DEVICES.items():
        print(name, fn())
