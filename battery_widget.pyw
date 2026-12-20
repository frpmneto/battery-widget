"""BatteryWidget: ícones na bandeja do Windows com a bateria do mouse e do fone.

- Um ícone por dispositivo, com a porcentagem desenhada e a cor conforme o nível.
- Passe o mouse em cima para ver os detalhes; clique para abrir o menu.
- Avisa (notificação do Windows) quando um dispositivo fica abaixo de LOW_PCT.
"""
from __future__ import annotations

import sys
import threading
import winreg
from pathlib import Path

import json

import pystray

import icons
from devices import DEVICES, Reading

POLL_SECONDS = 60
LOW_PCT = 15
APP_NAME = "BatteryWidget"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
SETTINGS = Path(__file__).with_name("settings.json")


# ----------------------------------------------------------- configurações
def load_settings() -> dict:
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(s: dict) -> None:
    SETTINGS.write_text(json.dumps(s, indent=2), encoding="utf-8")


def describe(name: str, r: Reading) -> str:
    if r.percent is None:
        return f"{name}: indisponível ({r.detail})" if r.detail else f"{name}: indisponível"
    s = f"{name}: {r.percent}%"
    if r.charging:
        s += " (carregando)"
    return s


# ---------------------------------------------------------- iniciar com o Windows
def _launch_command() -> str:
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw}" "{Path(__file__).resolve()}"'


def autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(enable: bool) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enable:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, _launch_command())
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except FileNotFoundError:
                pass


# ------------------------------------------------------------------- app
class App:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.style = self.settings.get("style", icons.DEFAULT_STYLE)
        self.readings: dict[str, Reading] = {k: Reading(None, detail="lendo...") for k in DEVICES}
        self.warned: set[str] = set()
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.icons: dict[str, pystray.Icon] = {}
        for key, (name, _) in DEVICES.items():
            self.icons[key] = pystray.Icon(
                f"{APP_NAME}-{key}",
                icons.render(self.style, key, self.readings[key]),
                name,
                menu=self._menu(),
            )

    def _menu(self) -> pystray.Menu:
        def status_item(key: str) -> pystray.MenuItem:
            name = DEVICES[key][0]
            return pystray.MenuItem(lambda _: describe(name, self.readings[key]), None, enabled=False)

        def style_item(code: str, label: str) -> pystray.MenuItem:
            return pystray.MenuItem(
                label,
                lambda item: self.set_style(code),
                checked=lambda item: self.style == code,
                radio=True,
            )

        return pystray.Menu(
            *[status_item(k) for k in DEVICES],
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Atualizar agora", lambda: self.wake.set(), default=True),
            pystray.MenuItem(
                "Estilo",
                pystray.Menu(*[style_item(code, label) for code, (label, _) in icons.STYLES.items()]),
            ),
            pystray.MenuItem(
                "Iniciar com o Windows",
                lambda item: set_autostart(not autostart_enabled()),
                checked=lambda item: autostart_enabled(),
            ),
            pystray.MenuItem("Sair", self.quit),
        )

    def set_style(self, code: str) -> None:
        self.style = code
        self.settings["style"] = code
        save_settings(self.settings)
        for key, icon in self.icons.items():
            icon.icon = icons.render(self.style, key, self.readings[key])
            icon.update_menu()

    def refresh(self) -> None:
        for key, (name, fn) in DEVICES.items():
            try:
                r = fn()
            except Exception as e:  # nunca derrubar o app por causa de uma leitura
                r = Reading(None, detail=f"erro: {e}")
            self.readings[key] = r
            icon = self.icons[key]
            icon.icon = icons.render(self.style, key, r)
            icon.title = describe(name, r)
            icon.update_menu()

            if r.percent is not None and r.percent < LOW_PCT and not r.charging:
                if key not in self.warned:
                    self.warned.add(key)
                    try:
                        icon.notify(f"{name} com {r.percent}% de bateria.", "Bateria fraca")
                    except Exception:
                        pass
            elif r.percent is not None and r.percent >= LOW_PCT + 5:
                self.warned.discard(key)

    def loop(self) -> None:
        while not self.stop.is_set():
            self.refresh()
            self.wake.wait(POLL_SECONDS)
            self.wake.clear()

    def quit(self) -> None:
        self.stop.set()
        self.wake.set()
        for icon in self.icons.values():
            icon.stop()

    def run(self) -> None:
        for icon in self.icons.values():
            icon.run_detached()
            icon.visible = True
        self.loop()


if __name__ == "__main__":
    App().run()
