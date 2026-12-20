# BatteryWidget

A Windows tray app that shows the battery level of a wireless mouse and headset, without having to open Razer Synapse or HyperX NGENUITY.

- One tray icon per device, showing the percentage and colored by charge level.
- Hover for details; click to open the menu.
- Windows notification when a battery drops below 15%.
- Optional start with Windows.

## Supported devices

| Device | Receiver (VID:PID) | How the battery is read |
|---|---|---|
| Razer Viper Ultimate | `1532:007B`, interface 0 | 90-byte feature report in the openrazer format: class `0x07`, command `0x80` (level 0–255) and `0x84` (charging) |
| HyperX Cloud III Wireless | `03F0:05B7`, usage page `0xFF13` | Write `66 89`, read back `66 89 <mV hi> <mV lo> <%>`. `66 8A` reports charging state |

Neither protocol is documented by the manufacturer. Both were reverse-engineered by probing the receivers with the `probe*.py` scripts.

Razer Synapse sends RGB commands over the same channel, so the Razer reader keeps retrying until it gets a response with the expected class and command.

## Running

Requires Windows and Python 3.11+.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw battery_widget.pyw
```

## Files

- `battery_widget.pyw`: the tray app (pystray).
- `devices.py`: reads each device over HID (hidapi).
- `icons.py`: draws the icons with Pillow, rendered at high resolution and downscaled with antialiasing.
- `probe*.py`: scripts used to reverse-engineer the protocols.
