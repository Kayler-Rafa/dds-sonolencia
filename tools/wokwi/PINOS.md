# DDS-01 — pinos do simulador (Wokwi, Raspberry Pi Pico) × Pi 3 real

O Wokwi não tem Raspberry Pi 3: o Pico é só um substituto. A protoboard e os jumpers são os mesmos.

| Função | Pi 3 — pino físico | Pi 3 — GPIO (BCM) | Wokwi — pino do Pico | Jumper | Na protoboard |
|---|---|---|---|---|---|
| 5 V da protoboard | 2 | — | VBUS | J2 | trilho + de cima |
| GND da protoboard | 34 | — | GND.4 | J1 | trilho − de cima |
| LED verde | 15 | GPIO22 | GP10 | J5 | e2 |
| LED amarelo | 16 | GPIO23 | GP11 | J7 | e10 |
| LED vermelho | 18 | GPIO24 | GP12 | J9 | e18 |
| Buzzer (via 1 kΩ + BC338) | 33 | GPIO13 (PWM) | GP13 | J13 | j20 |
| Botão | 13 | GPIO27 | GP16 | J11 | a28 |
| Ventoinha + | 4 | — | VSYS | — | fora da protoboard |
| Ventoinha − | 6 | — | GND.8 | — | fora da protoboard |
| Câmera NoIR | conector CSI (flat) | — | **não existe** | — | — |

Só no simulador (no lugar da câmera, para "fazer o olho"):

| Função | Wokwi — pino do Pico | Pi 3 |
|---|---|---|
| potenciômetro SIG (EAR) | GP28 (ADC) | nenhum: o EAR vem da câmera |
| potenciômetro VCC | 3V3 | nenhum |
| potenciômetro GND | GND.7 | nenhum |

Código: `src/ear_live.py` usa os GPIOs da coluna BCM; `tools/wokwi/main.py` usa os GP do Pico.
