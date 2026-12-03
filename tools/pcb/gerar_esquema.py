# DDS-01 — esquema elétrico da PCB (placa que encaixa no conector de 40 pinos do Raspberry Pi 3).
# Gera tools/pcb/esquema_pcb.svg e tools/pcb/ligacoes_e_componentes.md.
# Os circuitos são os da bancada (14/11): 3 LEDs + 330 Ω, buzzer passivo com BC338 + 1 kΩ, botão,
# ventoinha nos pinos 4/6. A câmera vai pelo flat no conector CSI do Pi e não passa pela PCB.
#   python gerar_esquema.py
import os

DIR = os.path.dirname(os.path.abspath(__file__))

# conector de 40 pinos do Pi 3: número físico -> nome
PI3 = {1: "3V3", 2: "5V", 3: "GPIO2 SDA", 4: "5V", 5: "GPIO3 SCL", 6: "GND", 7: "GPIO4", 8: "GPIO14 TXD",
       9: "GND", 10: "GPIO15 RXD", 11: "GPIO17", 12: "GPIO18", 13: "GPIO27", 14: "GND", 15: "GPIO22",
       16: "GPIO23", 17: "3V3", 18: "GPIO24", 19: "GPIO10", 20: "GND", 21: "GPIO9", 22: "GPIO25",
       23: "GPIO11", 24: "GPIO8", 25: "GND", 26: "GPIO7", 27: "ID_SD", 28: "ID_SC", 29: "GPIO5",
       30: "GND", 31: "GPIO6", 32: "GPIO12", 33: "GPIO13", 34: "GND", 35: "GPIO19", 36: "GPIO16",
       37: "GPIO26", 38: "GPIO20", 39: "GND", 40: "GPIO21"}
# pinos usados: número físico -> rede (o mesmo nome aparece no circuito)
USADOS = {2: "+5V", 4: "FAN+", 6: "FAN-", 13: "BOTAO", 15: "LED_VERDE", 16: "LED_AMARELO",
          18: "LED_VERMELHO", 33: "BUZZER", 34: "GND"}
RESERVADOS = {27, 28}

W, H = 1500, 1000
out = []
def add(s): out.append(s)
def linha(x1, y1, x2, y2, cor="#222", w=2): add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{cor}" stroke-width="{w}"/>')
def texto(x, y, t, tam=14, anc="start", cor="#222", peso="normal"):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    add(f'<text x="{x}" y="{y}" font-size="{tam}" text-anchor="{anc}" fill="{cor}" font-weight="{peso}" '
        f'font-family="Consolas, monospace">{t}</text>')
def ponto(x, y): add(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#222"/>')
def rede(x, y, nome, lado="dir"):
    """Rótulo de rede (bandeirinha). lado = para onde o rótulo aponta a partir do fio."""
    w = 8.4 * len(nome) + 14
    if lado == "dir":
        add(f'<path d="M{x},{y} l8,-10 h{w} v20 h-{w} z" fill="#eef4ff" stroke="#3366cc" stroke-width="1.5"/>')
        texto(x + 12, y + 5, nome, 13, cor="#1a3d8f", peso="bold")
    else:
        add(f'<path d="M{x},{y} l-8,-10 h-{w} v20 h{w} z" fill="#eef4ff" stroke="#3366cc" stroke-width="1.5"/>')
        texto(x - 12, y + 5, nome, 13, anc="end", cor="#1a3d8f", peso="bold")
def gnd(x, y):
    linha(x, y, x, y + 10)
    for i, m in enumerate((14, 9, 4)):
        linha(x - m, y + 10 + 5 * i, x + m, y + 10 + 5 * i)
def mais5v(x, y):
    linha(x, y, x, y - 12)
    linha(x - 10, y - 12, x + 10, y - 12, w=2.5)
    texto(x, y - 18, "+5V", 13, "middle", peso="bold")
def resistor_v(x, y1, y2, ref, val):
    """Resistor vertical (retângulo IEC) entre y1 e y2."""
    m = (y1 + y2) / 2
    linha(x, y1, x, m - 22); linha(x, m + 22, x, y2)
    add(f'<rect x="{x-8}" y="{m-22}" width="16" height="44" fill="#fff" stroke="#222" stroke-width="2"/>')
    texto(x + 14, m - 3, ref, 13, peso="bold"); texto(x + 14, m + 13, val, 13)
def resistor_h(x1, x2, y, ref, val):
    m = (x1 + x2) / 2
    linha(x1, y, m - 22, y); linha(m + 22, y, x2, y)
    add(f'<rect x="{m-22}" y="{y-8}" width="44" height="16" fill="#fff" stroke="#222" stroke-width="2"/>')
    texto(m, y - 14, ref, 13, "middle", peso="bold"); texto(m, y + 26, val, 13, "middle")
def led_v(x, y1, y2, ref, cor_nome, cor):
    """LED vertical, anodo em cima (y1), catodo embaixo (y2)."""
    m = (y1 + y2) / 2
    linha(x, y1, x, m - 10); linha(x, m + 10, x, y2)
    add(f'<path d="M{x-11},{m-10} h22 l-11,20 z" fill="{cor}" stroke="#222" stroke-width="2"/>')
    linha(x - 12, m + 10, x + 12, m + 10)
    for dy in (-6, 2):                                   # setinhas de luz
        add(f'<path d="M{x+14},{m+dy} l10,-8 m-5,0 h5 v5" fill="none" stroke="#222" stroke-width="1.5"/>')
    texto(x + 30, m - 3, ref, 13, peso="bold"); texto(x + 30, m + 13, cor_nome, 13)
def diodo_v(x, y1, y2, ref, val):
    """Diodo vertical com o catodo em cima (para o +5V)."""
    m = (y1 + y2) / 2
    linha(x, y1, x, m - 10); linha(x, m + 10, x, y2)
    add(f'<path d="M{x-10},{m+10} h20 l-10,-20 z" fill="#fff" stroke="#222" stroke-width="2"/>')
    linha(x - 11, m - 10, x + 11, m - 10)
    texto(x + 16, m - 3, ref, 13, peso="bold"); texto(x + 16, m + 13, val, 12)

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
texto(40, 42, "DDS-01 — esquema elétrico da placa (PCB) sobre o Raspberry Pi 3 Model B", 22, peso="bold")
texto(40, 66, "J1 = conector de 40 pinos do Pi 3 (numeração física). Rótulos azuis iguais = mesma ligação.", 14, cor="#555")

# ------------------------------------------------------------ J1: conector do Pi 3
X0, X1, Y0, P = 180, 420, 120, 24
add(f'<rect x="{X0}" y="{Y0-16}" width="{X1-X0}" height="{20*P+8}" rx="6" fill="#f7f7f2" stroke="#222" stroke-width="2"/>')
texto((X0 + X1) / 2, Y0 - 24, "J1 — Raspberry Pi 3 (GPIO 40 pinos)", 14, "middle", peso="bold")
for k in range(20):
    y = Y0 + k * P
    for n, x, anc, dx in ((2 * k + 1, X0, "start", 14), (2 * k + 2, X1, "end", -14)):
        usado, reserv = n in USADOS, n in RESERVADOS
        cor = "#222" if usado else ("#b03030" if reserv else "#9a9a9a")
        add(f'<circle cx="{x}" cy="{y}" r="5" fill="{"#222" if usado else "#fff"}" stroke="{cor}" stroke-width="1.5"/>')
        nome = PI3[n] + (" ✕" if reserv else "")
        rot = f"{n:>2} {nome}" if anc == "start" else f"{nome} {n:>2}"
        texto(x + dx, y + 5, rot, 13, anc, cor, "bold" if usado else "normal")
        if usado:
            if anc == "start":                           # pinos ímpares: fio para a esquerda
                linha(X0 - 5, y, X0 - 55, y); rede(X0 - 55, y, USADOS[n], "esq")
            elif n not in (4, 6):                        # pares: para a direita (4 e 6 vão à ventoinha)
                linha(X1 + 5, y, X1 + 55, y); rede(X1 + 55, y, USADOS[n], "dir")

# ventoinha J2 ligada direto nos pinos 4 (5V) e 6 (GND)
yf4, yf6 = Y0 + 1 * P, Y0 + 2 * P
JX = 560
linha(X1 + 5, yf4, JX, yf4); linha(X1 + 5, yf6, JX, yf6)
add(f'<rect x="{JX}" y="{yf4-14}" width="46" height="{yf6-yf4+28}" fill="#f7f7f2" stroke="#222" stroke-width="2"/>')
for y, t in ((yf4, "1 +"), (yf6, "2 −")):
    add(f'<circle cx="{JX}" cy="{y}" r="4" fill="#222"/>'); texto(JX + 8, y + 5, t, 12)
texto(JX + 56, yf4 + 2, "J2 ventoinha 5 V", 13, peso="bold")
texto(JX + 56, yf4 + 18, "vermelho no 1 (pino 4)", 12, cor="#555")
texto(JX + 56, yf4 + 34, "preto no 2 (pino 6)", 12, cor="#555")

# ------------------------------------------------------------ LEDs
add('<rect x="820" y="95" width="640" height="10" fill="none"/>')
texto(830, 112, "Sinalização (LEDs)", 15, peso="bold")
for i, (rd, ref_r, ref_d, nome, cor, pino) in enumerate((
        ("LED_VERDE", "R1", "D1", "verde", "#4caf50", "pino 15"),
        ("LED_AMARELO", "R2", "D2", "amarelo", "#ffd400", "pino 16"),
        ("LED_VERMELHO", "R3", "D3", "vermelho", "#e53935", "pino 18"))):
    x = 860 + i * 200
    rede(x, 150, rd, "dir"); texto(x + 12, 176, pino, 11, cor="#555")
    linha(x, 150, x, 190)
    resistor_v(x, 190, 280, ref_r, "330 Ω")
    led_v(x, 280, 350, ref_d, nome, cor)
    linha(x, 350, x, 370); gnd(x, 370)

# ------------------------------------------------------------ buzzer com transistor
texto(830, 425, "Alarme sonoro (buzzer passivo + transistor)", 15, peso="bold")
yb = 600
rede(860, yb, "BUZZER", "esq"); texto(800, yb + 26, "pino 33", 11, "end", cor="#555")
linha(860, yb, 880, yb)
resistor_h(880, 990, yb, "R4", "1 kΩ")
# Q1 NPN BC338 (círculo, base à esquerda, coletor em cima, emissor embaixo)
qx, qy = 1030, yb
add(f'<circle cx="{qx}" cy="{qy}" r="28" fill="#fff" stroke="#222" stroke-width="2"/>')
linha(990, yb, qx - 10, yb)
linha(qx - 10, qy - 16, qx - 10, qy + 16, w=3)
linha(qx - 10, qy - 7, qx + 12, qy - 24); linha(qx + 12, qy - 24, qx + 12, qy - 50)     # coletor
linha(qx - 10, qy + 7, qx + 12, qy + 24); linha(qx + 12, qy + 24, qx + 12, qy + 50)     # emissor
add(f'<path d="M{qx+12},{qy+24} l-11,-2 l5,-8 z" fill="#222"/>')                        # seta do emissor
texto(qx + 36, qy - 4, "Q1", 13, peso="bold"); texto(qx + 36, qy + 12, "BC338 (NPN)", 13)
texto(qx - 4, qy - 34, "C", 11, "end", cor="#555"); texto(qx - 18, qy - 8, "B", 11, "end", cor="#555")
texto(qx - 4, qy + 44, "E", 11, "end", cor="#555")
gnd(qx + 12, qy + 50)
# buzzer entre +5V e o coletor, com diodo de proteção em paralelo
yc_top, yc_bot = 470, qy - 50
bx = qx + 12
linha(bx, yc_bot, bx, yc_bot - 14)
ytop_bz, ybot_bz = 492, 530
add(f'<rect x="{bx-18}" y="{ytop_bz}" width="36" height="{ybot_bz-ytop_bz}" rx="4" fill="#333" stroke="#222" stroke-width="2"/>')
texto(bx, ytop_bz + 24, "BZ", 12, "middle", "#fff", "bold")
linha(bx, ybot_bz, bx, yc_bot - 14)
linha(bx, ytop_bz, bx, yc_top); mais5v(bx, yc_top)
texto(bx - 26, ytop_bz + 8, "+", 14, "end", peso="bold"); texto(bx - 26, ybot_bz, "−", 14, "end", peso="bold")
texto(bx - 26, ytop_bz + 26, "BZ1", 13, "end", peso="bold")
# D4 em paralelo
dx_ = bx + 70
linha(bx, yc_top + 6, dx_, yc_top + 6); ponto(bx, yc_top + 6)
linha(bx, yc_bot - 14, dx_, yc_bot - 14); ponto(bx, yc_bot - 14)
diodo_v(dx_, yc_top + 6, yc_bot - 14, "D4", "1N4148*")
texto(bx - 160, 712, "Q1 conduz quando BUZZER = 1: o − do buzzer vai ao GND.", 12, cor="#555")
texto(bx - 160, 728, "Tom de 2000 Hz (PWM do GPIO13).", 12, cor="#555")

# ------------------------------------------------------------ botão
texto(1240, 425, "Botão (reconhecer alerta)", 15, peso="bold")
sx, sy = 1300, 520
rede(sx, sy, "BOTAO", "esq"); texto(sx - 70, sy + 26, "pino 13", 11, "end", cor="#555")
linha(sx, sy, sx + 30, sy)
ponto(sx + 30, sy); ponto(sx + 80, sy)
linha(sx + 28, sy - 16, sx + 84, sy - 6)                               # alavanca aberta
linha(sx + 56, sy - 12, sx + 56, sy - 26); linha(sx + 46, sy - 26, sx + 66, sy - 26)
linha(sx + 80, sy, sx + 110, sy); linha(sx + 110, sy, sx + 110, sy + 20); gnd(sx + 110, sy + 20)
texto(sx + 56, sy + 34, "SW1", 13, "middle", peso="bold")
texto(sx + 56, sy + 50, "táctil 6 mm", 12, "middle")
texto(1240, 610, "Sem resistor: pull-up interno", 12, cor="#555")
texto(1240, 626, "do Pi (solto = 1, apertado = 0).", 12, cor="#555")

# ------------------------------------------------------------ alimentação
texto(830, 772, "Alimentação da placa", 15, peso="bold")
rede(860, 820, "+5V", "esq"); linha(860, 820, 900, 820); linha(900, 820, 900, 808); mais5v(900, 808)
texto(870, 850, "pino 2 do Pi", 12, cor="#555")
rede(1060, 820, "GND", "esq"); linha(1060, 820, 1100, 820); linha(1100, 820, 1100, 826); gnd(1100, 826)
texto(1070, 870, "pino 34 do Pi", 12, cor="#555")

# ------------------------------------------------------------ notas
ny = 640
notas = [
    "Notas",
    "• Câmera NoIR: flat direto no conector CSI do Pi (entre o HDMI e o áudio).",
    "  Não usa nenhum pino do J1 — deixar rasgo/espaço na PCB para o flat passar.",
    "• Pinos 27 e 28 (ID_SD/ID_SC, marcados ✕): reservados do Pi, não ligar nada.",
    "• GPIOs trabalham em 3,3 V; os LEDs e o botão ligam direto neles.",
    "• Pinos 2 e 4 (5 V) são a mesma alimentação; 6 e 34 (GND) também.",
    "• BC338: olhando o lado reto, pernas C - B - E da esquerda p/ direita.",
    "• * D4 (1N4148 ou 1N4007) é recomendado: protege o Q1 do pico da",
    "  bobina do buzzer. Faixa do diodo (catodo) no lado do +5V.",
    "• Software: src/ear_live.py — LEDs GPIO22/23/24, buzzer GPIO13,",
    "  botão GPIO27 (os números BCM, não os físicos).",
]
for i, t in enumerate(notas):
    texto(40, ny + 20 * i + (0 if i == 0 else 8), t, 15 if i == 0 else 13, peso="bold" if i == 0 else "normal",
          cor="#222" if i == 0 else "#333")
add("</svg>")

with open(os.path.join(DIR, "esquema_pcb.svg"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))

# ------------------------------------------------------------ lista de ligações e componentes
md = ["# DDS-01 — PCB sobre o Raspberry Pi 3: ligações e componentes", "",
      "Gerado por `tools/pcb/gerar_esquema.py` (esquema em `esquema_pcb.svg`).", "",
      "## Ligações (redes)", "",
      "| Rede | Pino físico do Pi 3 | GPIO (BCM) | Liga em |", "|---|---|---|---|",
      "| +5V | 2 | — | BZ1 (+), catodo de D4 |",
      "| GND | 34 | — | catodos de D1, D2, D3; emissor de Q1; SW1 |",
      "| LED_VERDE | 15 | GPIO22 | R1 → anodo de D1 |",
      "| LED_AMARELO | 16 | GPIO23 | R2 → anodo de D2 |",
      "| LED_VERMELHO | 18 | GPIO24 | R3 → anodo de D3 |",
      "| BUZZER | 33 | GPIO13 (PWM) | R4 → base de Q1 |",
      "| (coletor) | — | — | coletor de Q1, BZ1 (−), anodo de D4 |",
      "| BOTAO | 13 | GPIO27 | SW1 (o outro lado no GND) |",
      "| FAN+ | 4 | — | J2 pino 1 (fio vermelho da ventoinha) |",
      "| FAN− | 6 | — | J2 pino 2 (fio preto da ventoinha) |", "",
      "Câmera: flat no conector CSI do Pi, fora do J1. Pinos 27/28: não usar.", "",
      "## Componentes", "",
      "| Ref. | Componente | Valor / modelo | Qtd. |", "|---|---|---|---|",
      "| J1 | conector fêmea 2×20, passo 2,54 mm (encaixa no GPIO do Pi 3) | — | 1 |",
      "| J2 | conector 2 pinos, passo 2,54 mm (ventoinha) | — | 1 |",
      "| R1, R2, R3 | resistor 1/4 W | 330 Ω | 3 |",
      "| R4 | resistor 1/4 W (base do transistor) | 1 kΩ | 1 |",
      "| D1 / D2 / D3 | LED 5 mm | verde / amarelo / vermelho | 3 |",
      "| Q1 | transistor NPN TO-92 | BC338 | 1 |",
      "| BZ1 | buzzer passivo | 12 mm, 5 V | 1 |",
      "| D4 | diodo de proteção (recomendado) | 1N4148 ou 1N4007 | 1 |",
      "| SW1 | chave táctil | 6 × 6 mm | 1 |", ""]
with open(os.path.join(DIR, "ligacoes_e_componentes.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md))
print("gravado esquema_pcb.svg e ligacoes_e_componentes.md em", DIR)
