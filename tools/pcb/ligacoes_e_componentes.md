# DDS-01 — PCB sobre o Raspberry Pi 3: ligações e componentes

Gerado por `tools/pcb/gerar_esquema.py` (esquema em `esquema_pcb.svg`).

## Ligações (redes)

| Rede | Pino físico do Pi 3 | GPIO (BCM) | Liga em |
|---|---|---|---|
| +5V | 2 | — | BZ1 (+), catodo de D4 |
| GND | 34 | — | catodos de D1, D2, D3; emissor de Q1; SW1 |
| LED_VERDE | 15 | GPIO22 | R1 → anodo de D1 |
| LED_AMARELO | 16 | GPIO23 | R2 → anodo de D2 |
| LED_VERMELHO | 18 | GPIO24 | R3 → anodo de D3 |
| BUZZER | 33 | GPIO13 (PWM) | R4 → base de Q1 |
| (coletor) | — | — | coletor de Q1, BZ1 (−), anodo de D4 |
| BOTAO | 13 | GPIO27 | SW1 (o outro lado no GND) |
| FAN+ | 4 | — | J2 pino 1 (fio vermelho da ventoinha) |
| FAN− | 6 | — | J2 pino 2 (fio preto da ventoinha) |

Câmera: flat no conector CSI do Pi, fora do J1. Pinos 27/28: não usar.

## Componentes

| Ref. | Componente | Valor / modelo | Qtd. |
|---|---|---|---|
| J1 | conector fêmea 2×20, passo 2,54 mm (encaixa no GPIO do Pi 3) | — | 1 |
| J2 | conector 2 pinos, passo 2,54 mm (ventoinha) | — | 1 |
| R1, R2, R3 | resistor 1/4 W | 330 Ω | 3 |
| R4 | resistor 1/4 W (base do transistor) | 1 kΩ | 1 |
| D1 / D2 / D3 | LED 5 mm | verde / amarelo / vermelho | 3 |
| Q1 | transistor NPN TO-92 | BC338 | 1 |
| BZ1 | buzzer passivo | 12 mm, 5 V | 1 |
| D4 | diodo de proteção (recomendado) | 1N4148 ou 1N4007 | 1 |
| SW1 | chave táctil | 6 × 6 mm | 1 |
