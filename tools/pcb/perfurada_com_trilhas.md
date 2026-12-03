# DDS-01 — placa perfurada dupla face 24 × 18 — COM trilhas de + e -

Mapas: `perfurada_com_trilhas_cima.svg` e `perfurada_com_trilhas_baixo.svg`. Furo = (coluna, linha) na vista de cima.

## 1. Peças e furos

| Peça | Furos |
|---|---|
| J1 fêmea 2×20 (por baixo) | linhas 1–2, colunas 2 a 21; pino 1 do Pi em (2, 2), pino 2 em (2, 1) |
| J2 ventoinha | + (3, 4), - (4, 4) |
| R1 330 | (5, 4), (5, 7) |
| D1 verde | + (5, 9), - (5, 10) |
| R2 330 | (8, 4), (8, 7) |
| D2 amarelo | + (8, 9), - (8, 10) |
| R3 330 | (11, 4), (11, 7) |
| D3 vermelho | + (11, 9), - (11, 10) |
| R4 1k | (18, 4), (18, 7) |
| Q1 BC338 | C (17, 9), B (18, 9), E (19, 9) |
| BZ1 buzzer | + (14, 12), - (17, 12) |
| D4 1N4148 | K (14, 15), A (17, 15) |
| SW1 botão | a (21, 8), a (21, 11), b (23, 8), b (23, 11) |

## 2. Ligações retas por baixo (fio nu ou perna dobrada)

| De | Até | O que é |
|---|---|---|
| (5, 7) | (5, 9) | R1 -> + do LED verde |
| (8, 7) | (8, 9) | R2 -> + do LED amarelo |
| (11, 7) | (11, 9) | R3 -> + do LED vermelho |
| (18, 7) | (18, 9) | R4 -> base (B) do Q1 |
| (17, 9) | (17, 15) | coletor (C) -> - do buzzer -> A do D4 |
| (14, 12) | (14, 15) | + do buzzer -> K (faixa) do D4 |
| (2, 3) | (14, 3) | TRILHA DE +5V (linha 3) |
| (3, 3) | (3, 4) | trilha + -> ventoinha + |
| (14, 3) | (14, 12) | trilha + -> + do buzzer |
| (4, 16) | (23, 16) | TRILHA DE GND (linha 16) |
| (4, 4) | (4, 16) | ventoinha - -> trilha - |
| (5, 10) | (5, 16) | - do LED verde -> trilha - |
| (8, 10) | (8, 16) | - do LED amarelo -> trilha - |
| (11, 10) | (11, 16) | - do LED vermelho -> trilha - |
| (19, 9) | (19, 16) | emissor (E) -> trilha - |
| (23, 11) | (23, 16) | botão (lado b) -> trilha - |

## 3. Fios encapados

| De | Até | Lado | O que é |
|---|---|---|---|
| (9, 2) | (5, 4) | cima | pino 15 (GPIO22) -> R1 (LED verde) |
| (9, 1) | (8, 4) | cima | pino 16 (GPIO23) -> R2 (LED amarelo) |
| (10, 1) | (11, 4) | cima | pino 18 (GPIO24) -> R3 (LED vermelho) |
| (18, 2) | (18, 4) | cima | pino 33 (GPIO13) -> R4 (buzzer) |
| (8, 2) | (21, 8) | cima | pino 13 (GPIO27) -> botão (lado a) |
| (2, 1) | (2, 3) | cima | pino 2 (5V) -> trilha + |
| (18, 1) | (20, 16) | cima | pino 34 (GND) -> trilha - |
