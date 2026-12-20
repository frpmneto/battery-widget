# BatteryWidget

Mostra na bandeja do Windows a bateria do mouse e do fone sem fio, sem precisar abrir o Razer Synapse nem o HyperX NGENUITY.

- Um ícone por dispositivo, com a porcentagem desenhada e a cor conforme o nível.
- Passando o mouse em cima aparecem os detalhes, e o clique abre o menu.
- Notificação do Windows quando a bateria fica abaixo de 15%.
- Opção de iniciar junto com o Windows.

## Dispositivos

| Dispositivo | Receptor (VID:PID) | Como a bateria é lida |
|---|---|---|
| Razer Viper Ultimate | `1532:007B`, interface 0 | Relatório de feature de 90 bytes no formato do openrazer: classe `0x07`, comando `0x80` (nível 0–255) e `0x84` (carregando) |
| HyperX Cloud III Wireless | `03F0:05B7`, usage page `0xFF13` | Escreve `66 89` e recebe `66 89 <mV hi> <mV lo> <%>`. `66 8A` informa se está carregando |

Os fabricantes não documentam esses protocolos. Eles foram descobertos sondando os receptores com os scripts `probe*.py`.

O Razer Synapse manda comandos de RGB pelo mesmo canal, então o leitor do Razer repete o pedido até receber a resposta com a classe e o comando certos.

## Rodar

Requer Windows e Python 3.11 ou mais novo.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw battery_widget.pyw
```

## Arquivos

- `battery_widget.pyw`: o app da bandeja (pystray).
- `devices.py`: leitura de cada dispositivo via HID (hidapi).
- `icons.py`: desenha os ícones com Pillow, em alta resolução e depois reduzidos com antialiasing.
- `probe*.py`: scripts usados para descobrir os protocolos.
