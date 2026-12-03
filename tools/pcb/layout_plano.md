# DDS-01 — plano da PCB (HAT do Raspberry Pi 3)

Coordenadas em mm, origem no canto de cima à esquerda da placa, olhando de cima (lado dos componentes),
com o conector de 40 pinos na borda de cima e o pino 1 à esquerda (igual ao Pi com as USB à direita).

- Placa: 65 × 56,5 mm, cantos com raio 3 mm (formato HAT oficial).
- Furos de fixação M2.5 (furo 2,75 mm): (3,5; 3,5), (61,5; 3,5), (3,5; 52,5), (61,5; 52,5) — os mesmos do Pi 3.
- J1 (fêmea 2×20, soldada por baixo, encaixa no GPIO do Pi): pino 1 em (8,37; 4,77), pino 2 em (8,37; 2,23);
  ímpares na fileira y = 4,77, pares na y = 2,23, passo 2,54 para a direita.
- Rasgo para o flat da câmera (conector CSI do Pi 3 a 45 mm da esquerda, ~11,5 mm da borda de baixo):
  17 × 2 mm centrado em (45; 44,5). CONFERIR com o Pi antes de mandar fabricar (imprimir a 100%).

| Peça | Pegada (biblioteca KiCad) | Posição |
|---|---|---|
| J2 ventoinha | PinHeader_1x02 2,54 | pinos em (12,18; 9,5) + e (14,72; 9,5) − |
| R1/R2/R3 330 Ω | R_Axial_DIN0207 P7,62 (em pé na placa, deitado) | verticais em x = 11,54 / 19,54 / 29,96, y 30 → 37,62 |
| D1/D2/D3 LED 5 mm | LED_D5.0mm | catodo/anodo em y = 49: verde (9; 11,54), amarelo (17; 19,54), vermelho (25; 27,54) |
| R4 1 kΩ | R_Axial_DIN0207 P7,62 | vertical em x = 49,01, y 10 → 17,62 |
| Q1 BC338 | TO-92_Inline | C (47,74; 22), B (49,01; 22), E (50,28; 22) |
| BZ1 buzzer 12 mm | Buzzer_12x9.5RM7.6 | + (34,2; 24), − (41,8; 24) |
| D4 1N4148 | D_DO-35 P7,62 | catodo (34,2; 15), anodo (41,82; 15) |
| SW1 botão 6 mm | SW_PUSH_6mm | (52; 32), (58,5; 32), (52; 36,5), (58,5; 36,5) |
