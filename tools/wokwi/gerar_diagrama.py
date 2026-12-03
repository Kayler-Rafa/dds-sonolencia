# Gera tools/wokwi/diagram.json a partir de docs/CIRCUITO_MONTADO.md (montagem do Rafael, 25/10),
# com a orientação real da bancada (Rafael, 25/10): fileira "a" EMBAIXO, coluna 1 à esquerda,
# protoboard à esquerda do Pi. Correções combinadas com o Cowork: fio do buzzer no pino 33
# (não 38) e transistor com C em j23, B em j24, E em j25.
#
# A protoboard do Wokwi vem impressa com "a" em cima e não pode ser espelhada, só girada.
# Girada 180°, a fileira "a" fica embaixo e a coluna 30 do Wokwi fica à esquerda: por isso a
# coluna real n é o furo n' = 31 - n do Wokwi. O desenho fica igual à bancada; só os números
# impressos na placa do Wokwi ficam de cabeça para baixo (vale a legenda e os rótulos J1..J15).
# O Wokwi não tem transistor e o buzzer dele apita sem parar com o + fixo em 5V: no Wokwi o buzzer
# vai direto (sinal no +, - no GND); na bancada o BC338 continua.
# Medidas tiradas do próprio Wokwi (pinInfo e traçado dos fios): furo a cada 9,6 px.
#   python gerar_diagrama.py            -> grava diagram.json e confere se algum fio cruza outro
#   python gerar_diagrama.py --linha    -> imprime numa linha só (para colar no editor do Wokwi)
import json, sys, os

# --- protoboard (wokwi-breadboard-half, girada 180°)
BB_L, BB_T = 0, 0
BB_W, BB_H = 329, 208                         # 87 x 55 mm arredondado: o Wokwi gira em torno deste centro
ROW_W = dict(a=51, b=60.6, c=70.2, d=79.8, e=89.4, f=118.2, g=127.8, h=137.4, i=147, j=156.6)
TRILHO_W = dict(tp=12.3, tn=22.3, bp=186.3, bn=196.3)
def col(n): return BB_L + BB_W - (26 + 9.6 * (30 - n))        # n = coluna real (1 = esquerda)
def lin(r): return BB_T + BB_H - ROW_W[r]
def furo(n, r): return f"bb1:{31 - n}{'t' if r in 'abcde' else 'b'}.{r}"
# depois do giro: em cima bn (- por fora) e bp (+ por dentro); embaixo tn (- por dentro) e tp (+ por fora)
Y_TRILHO = {k: BB_T + BB_H - v for k, v in TRILHO_W.items()}
def trilho(nome, k): return f"bb1:{nome}.{k}"
def x_trilho(k): return BB_L + BB_W - (34 + 9.6 * (k - 1 + (k - 1) // 5))

def f(v): return f"{v:g}"
def h(dx): return "h" + f(round(dx, 2))
def v(dy): return "v" + f(round(dy, 2))

# --- Pico (substituto só visual do Pi 3) girado 90°, à direita da placa, USB para a direita como no Pi:
# os pinos do lado esquerdo do Pico ficam na borda de cima, os do lado direito na de baixo.
P_L, P_T = 415, 4
LADO_E = {"GP10": 137.55, "GP11": 147.15, "GP12": 156.75, "GP13": 166.35, "GND.4": 175.95}
LADO_D = {"VBUS": 12.75, "VSYS": 22.35, "GND.8": 31.95, "3V3": 51.15, "GP28": 70.35,
          "GND.7": 79.95, "GP16": 195.15}
def pino_pico(nome):                         # medido no Wokwi (traçado dos fios)
    if nome in LADO_E:
        return P_L + 139.5 - LADO_E[nome], P_T + 66.5
    return P_L + 139.5 - LADO_D[nome], P_T + 132.5

parts = [
    {"id": "bb1", "type": "wokwi-breadboard-half", "top": BB_T, "left": BB_L, "rotate": 180, "attrs": {}},
    {"id": "pico", "type": "wokwi-pi-pico", "top": P_T, "left": P_L, "rotate": 90,
     "attrs": {"env": "micropython-20260406-v1.28.0"}},
]
con = []
def fio(a, b, cor, rota=()):
    con.append([a, b, cor, list(rota)])

# fio que sai da borda de cima do Pico, sobe até a "pista" y_pista, vai para a esquerda até x_desce
# e desce; quanto mais à direita o pino, mais alta a pista e mais à esquerda a descida (nada cruza)
def fio_de_cima(pino, destino, cor, y_pista, x_desce, y_quebra=None):
    x0, y0 = pino_pico(pino)
    rota = [v(y_pista - y0), h(x_desce - x0)]
    if y_quebra is not None:
        rota.append(v(y_quebra - y_pista))
    fio(f"pico:{pino}", destino, cor, rota)

# --- alimentação (pino 34 GND -> - de cima; pino 2 5V -> + de cima), pontes para os trilhos de baixo
# pistas acima da porta NOT (Q1): quanto mais à esquerda a descida, mais alta a pista
PISTA = dict(GND=-72, BUZ=-86, VERMELHO=-100, AMARELO=-114, VERDE=-128, VBUS=-144)
# o GND desce à esquerda da Q1 (bn.8) para não atravessá-la
fio_de_cima("GND.4", trilho("bn", 8), "black", PISTA["GND"], x_trilho(8))       # J1
# o 5V sai por baixo do Pico, contorna pela direita e passa por cima de tudo
x0, y0 = pino_pico("VBUS")
fio("pico:VBUS", trilho("bp", 24), "orange",                                    # J2
    [v(150 - y0), h(570 - x0), v(PISTA["VBUS"] - 150), h(x_trilho(24) - 570)])
# na bancada as duas pontes ficam pela esquerda e se cruzam; aqui o J4 vai pela direita
fio(trilho("bn", 25), trilho("tn", 25), "black",                                # J3, pela esquerda
    [h(-8 - x_trilho(25)), v(Y_TRILHO["tn"] - Y_TRILHO["bn"])])
fio(trilho("bp", 1), trilho("tp", 1), "red",                                    # J4, pela direita
    [h(318 - x_trilho(1)), v(Y_TRILHO["tp"] - Y_TRILHO["bp"])])

# --- LEDs: fio do Pi em "e", resistor d->d (+4), LED em "a" (+ à esquerda), jumper "e" -> - de cima
# (desvio, trilho bn) do jumper preto: sobe entre colunas até o trilho - de cima, como na bancada
leds = [("led1", "green", 2, "GP10", PISTA["VERDE"], col(2) + 4.8, 4.8, 20),      # pino 15 (J5, J6)
        ("led2", "yellow", 10, "GP11", PISTA["AMARELO"], col(10) - 4.8, 4.8, 13), # pino 16 (J7, J8)
        ("led3", "red", 18, "GP12", PISTA["VERMELHO"], col(18) - 4.8, -4.8, 7)]   # pino 18 (J9, J10)
cores_fio = {"green": "green", "yellow": "gold", "red": "red"}
for i, (lid, cor, c0, gp, y_pista, x_desce, desvio, k_bn) in enumerate(leds, 1):
    rid = f"r{i}"
    # LED girado 180°: pernas para cima na fileira a, corpo por cima dos trilhos de baixo
    parts.append({"id": lid, "type": "wokwi-led", "top": round(lin("a") - 8, 3),
                  "left": round(col(c0 + 4) - 15.2, 3), "rotate": 180, "attrs": {"color": cor}})
    # o resistor do Wokwi é mais longo que o real (6 furos, o real ocupa 4): pernas no MEIO entre
    # furos e uma perninha cinza até o furo certo (senão o Wokwi liga sozinho ao furo vizinho)
    parts.append({"id": rid, "type": "wokwi-resistor", "top": round(lin("d") - 5.65, 3),
                  "left": round(col(c0) - 15, 3), "attrs": {"value": "330"}})
    fio(f"{rid}:1", furo(c0, "d"), "gray", [])
    fio(f"{rid}:2", furo(c0 + 4, "d"), "gray", [])
    fio(f"{lid}:A", furo(c0 + 4, "a"), "", [])
    fio(f"{lid}:C", furo(c0 + 5, "a"), "", [])
    # do Pi: por cima da placa, desce entre colunas (parte de cima vazia) até o vão e entra em "e"
    fio_de_cima(gp, furo(c0, "e"), cores_fio[cor], y_pista, x_desce, 104)
    # jumper preto: e(c0+5) -> trilho - de cima
    fio(furo(c0 + 5, "e"), trilho("bn", k_bn), "black",
        [h(desvio), v(Y_TRILHO["bn"] - lin("e"))])

# --- botão atravessando o vão (e28 e30 f28 f30); pino 13 em a28 (por baixo); j30 -> - de cima
parts.append({"id": "btn1", "type": "wokwi-pushbutton-6mm", "top": round(lin("f") + 1, 3),
              "left": round(col(28) - 6, 3), "rotate": 90, "attrs": {"color": "blue"}})
fio("btn1:2.l", furo(28, "f"), "", [])
fio("btn1:1.l", furo(30, "f"), "", [])
fio("btn1:2.r", furo(28, "e"), "", [])
fio("btn1:1.r", furo(30, "e"), "", [])
x0, y0 = pino_pico("GP16")
fio("pico:GP16", furo(28, "a"), "purple", [v(215 - y0), h(col(28) - x0)])                # J11
# J12 sobe por dentro do J4 (passa entre os furos bp.1 e bp.2)
fio(furo(30, "j"), trilho("bn", 2), "black",                                             # J12
    [v(30 - lin("j")), h(x_trilho(1) - 5 - col(30)), v(Y_TRILHO["bn"] - 30)])

MODO_BUZZER = "accurate"
# --- buzzer + transistor BC338, igual à bancada: pino 33 -> j20 -> 1k (i20-i24) -> base j24;
# coletor j23 = buzzer (-) f23; buzzer (+) f26 -> J15 i26 -> + de cima; emissor j25 -> J14 i25 -> - de cima.
# O Wokwi não tem transistor: a porta NOT (Q1) faz o papel dele (base alta -> coletor no GND).
# No modo "accurate" o buzzer do Wokwi fica quieto com o + fixo em 5V (no padrão ele apitava sem parar).
fio_de_cima("GP13", furo(20, "j"), "blue", PISTA["BUZ"], col(20))               # J13, pino 33
# buzzer em cima de f23/f26 (o do Wokwi é maior que o real); pernas entre as fileiras g e f
BZ_L, BZ_T = col(23) + 4.8 - 27, (lin("g") + lin("f")) / 2 - 84
parts.append({"id": "bz1", "type": "wokwi-buzzer", "top": round(BZ_T, 3), "left": round(BZ_L, 3),
              "attrs": {"mode": MODO_BUZZER}})
fio("bz1:1", furo(23, "f"), "black", [h(-4.8)])                  # sem cor o Wokwi não desenha o fio
fio("bz1:2", furo(26, "f"), "red", [h(col(26) - (BZ_L + 37))])
# 1 kΩ i20-i24 (depois do buzzer na lista, para aparecer por cima dele)
r4_l = col(20) - 15
parts.append({"id": "r4", "type": "wokwi-resistor", "top": round(lin("i") - 5.65, 3),
              "left": round(r4_l, 3), "attrs": {"value": "1000"}})
fio("r4:1", furo(20, "i"), "gray", [])
fio("r4:2", furo(24, "i"), "gray", [])
# Q1: porta NOT acima da placa. IN = base (j24) desce reto; OUT = coletor (j23) contorna por cima
Q_L, Q_T = col(24), -56
parts.append({"id": "q1", "type": "wokwi-gate-not", "top": Q_T, "left": round(Q_L, 3), "attrs": {}})
fio("q1:IN", furo(24, "j"), "violet", [])                                        # perna B
fio("q1:OUT", furo(23, "j"), "gray", [v(-20), h(col(23) - (Q_L + 96))])           # perna C
fio(furo(25, "i"), trilho("bn", 5), "black",                                     # J14 emissor -> GND
    [h(4.8), v(Y_TRILHO["bn"] - lin("i"))])
fio(furo(26, "i"), trilho("bp", 4), "red",                                       # J15 buzzer + -> 5V
    [v(Y_TRILHO["bp"] - lin("i"))])

# --- ventoinha (fora da protoboard, direto no Pi: vermelho no pino 4 = 5V, preto no pino 6 = GND).
# O Wokwi não tem ventoinha: dois pontos de ligação + rótulo. No Pico: VSYS (5V) e GND.8.
FAN_X, FAN_P, FAN_N = 645, 160, 175
parts.append({"id": "fan_p", "type": "wokwi-junction", "top": FAN_P - 4.8, "left": FAN_X - 4.8, "attrs": {}})
parts.append({"id": "fan_n", "type": "wokwi-junction", "top": FAN_N - 4.8, "left": FAN_X - 4.8, "attrs": {}})
x0, y0 = pino_pico("VSYS")
fio("pico:VSYS", "fan_p:J", "red", [v(FAN_P - y0)])
x0, y0 = pino_pico("GND.8")
fio("pico:GND.8", "fan_n:J", "black", [v(FAN_N - y0)])

# --- só na simulação: potenciômetro deslizante no lugar da câmera (EAR), embaixo do Pico, girado
# 180° (GND à esquerda, SIG e VCC à direita) para a ventoinha usar o GND.8 sem cruzar fios
POT_L, POT_T = 514, 230
parts.append({"id": "pot1", "type": "wokwi-slide-potentiometer", "top": POT_T, "left": POT_L,
              "rotate": 180, "attrs": {"travelLength": "30", "value": "300"}})
x0, y0 = pino_pico("GND.7")
fio("pico:GND.7", "pot1:GND", "black", [v(POT_T + 67 - y0)])
x0, y0 = pino_pico("GP28")
fio("pico:GP28", "pot1:SIG", "orange", [v(220 - y0), h(POT_L + 221 - x0), v(POT_T + 47 - 220)])
x0, y0 = pino_pico("3V3")
fio("pico:3V3", "pot1:VCC", "red", [v(210 - y0), h(POT_L + 231 - x0), v(POT_T + 67 - 210)])

# --- etiquetas: J1..J15 e legenda
legenda = [
    "MONTAGEM DO RAFAEL (bancada de 14/11) - fileira a embaixo, coluna 1 a esquerda",
    "Pico = substituto visual do Pi 3. Na placa do Wokwi os numeros saem de cabeca para baixo: vale esta legenda.",
    "J1  pino 34 GND -> trilho - de cima      | J2  pino 2 5V -> trilho + de cima",
    "J3  ponte - de cima -> - de baixo        | J4  ponte + de cima -> + de baixo (na bancada: as duas pela esquerda)",
    "J5  verde    pino 15 -> e2  | 330R d2-d6   | LED verde a6(+) a7(-)       | J6  e7 -> - de cima",
    "J7  amarelo  pino 16 -> e10 | 330R d10-d14 | LED amarelo a14(+) a15(-)   | J8  e15 -> - de cima",
    "J9  vermelho pino 18 -> e18 | 330R d18-d22 | LED vermelho a22(+) a23(-)  | J10 e23 -> - de cima",
    "J11 roxo     pino 13 -> a28 | botao e28 e30 f28 f30                     | J12 j30 -> - de cima",
    "J13 azul     pino 33 -> j20 | 1k i20-i24 | buzzer f23(-) f26(+)",
    "Q1 transistor BC338: j23 = C, j24 = B, j25 = E, lado reto para a fileira a (no Wokwi: porta NOT)",
    "J14 i25 -> - de cima (emissor)           | J15 i26 -> + de cima (5V no + do buzzer)",
    "VENTOINHA: direto no Pi, vermelho no pino 4 (5V) e preto no pino 6 (GND) - no Pico: VSYS e GND",
    "Simulacao: o Pico roda tools/wokwi/main.py. EAR = potenciometro: deslize para a esquerda = olho fechando.",
]
for i, txt in enumerate(legenda):
    parts.append({"id": f"leg{i}", "type": "wokwi-text", "top": 360 + 16 * i, "left": -40, "attrs": {"text": txt}})
# (cada caractere ocupa ~7 px; o texto sai cinza claro, então nada de rótulo em cima da placa branca)
for tid, txt, top, left in [("t1", "J1", 20, 358), ("t2", "J2", 60, 574),
                            ("t3", "J3", 92, -30), ("t4", "J4", 100, 331),
                            ("t5", "J5", -141, 42), ("t6", "J6", -14, 88), ("t7", "J7", -127, 109),
                            ("t8", "J8", -14, 165), ("t9", "J9", -113, 186), ("t10", "J10", 210, 226),
                            ("t11", "J11 pino 13", 219, 300), ("t12", "J12", -14, 309),
                            ("t13", "J13", -99, 210), ("t14", "J14", -14, 262),
                            ("tq", "Q1 BC338", -71, 262),
                            ("t15", "J15", -14, 286),
                            ("tf", "VENTOINHA (pinos 4 e 6)", FAN_P - 6, FAN_X + 10),
                            ("tp", "EAR (olho)", POT_T + 112, POT_L + 70),
                            ("tpi", "Pi 3 (Pico)", 150, 400)]:
    parts.append({"id": tid, "type": "wokwi-text", "top": top, "left": left, "attrs": {"text": txt}})


# ---------------------------------------------------------------- checagem de cruzamentos
def coord(ref):
    """Posição (x, y) de um pino, com as medidas tiradas do Wokwi."""
    pid, pin = ref.split(":")
    if pid == "bb1":
        if pin[:2] in ("tp", "tn", "bp", "bn"):
            return x_trilho(int(pin.split(".")[1])), Y_TRILHO[pin[:2]]
        m, r = int(pin.split(".")[0][:-1]), pin.split(".")[1]
        return col(31 - m), lin(r)
    if pid == "pico":
        return pino_pico(pin)
    pt = next(p for p in parts if p["id"] == pid)
    L, T = pt["left"], pt["top"]
    if pt["type"] == "wokwi-led":                   # girado 180°
        return (L + 15 if pin == "A" else L + 25), T + 8
    if pt["type"] == "wokwi-resistor":
        return (L if pin == "1" else L + 58.8), T + 5.65
    if pt["type"] == "wokwi-gate-not":
        return (L if pin == "IN" else L + 96), T + 19.2
    if pt["type"] == "wokwi-buzzer":
        return (L + 27 if pin == "1" else L + 37), T + 84
    if pt["type"] == "wokwi-pushbutton-6mm":        # girado 90°, medido no Wokwi
        return L + (6 if pin[0] == "2" else 24.8), T + (-1 if pin.endswith("l") else 27)
    if pt["type"] == "wokwi-slide-potentiometer":
        if pt.get("rotate") == 180:                # girado em torno do centro (208 x 110)
            return {"VCC": (L + 207, T + 67), "SIG": (L + 207, T + 47), "GND": (L + 1, T + 67)}[pin]
        return {"VCC": (L + 1, T + 43), "SIG": (L + 1, T + 63), "GND": (L + 207, T + 43)}[pin]
    if pt["type"] == "wokwi-junction":
        return L + 4.8, T + 4.8
    raise KeyError(ref)

def tracado(c):
    a, b, _, rota = c
    x, y = coord(a)
    pts = [(x, y)]
    for passo in rota:
        d = float(passo[1:])
        x, y = (x + d, y) if passo[0] == "h" else (x, y + d)
        pts.append((x, y))
    bx, by = coord(b)
    if abs(bx - x) > 0.01 and abs(by - y) > 0.01:
        pts.append((bx, y))                       # o Wokwi faz um "L" no fim (horizontal, depois vertical)
    pts.append((bx, by))
    return pts

def cruza(s, t, eps=0.5):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = s[0], s[1], t[0], t[1]
    d = (x2 - x1) * (y4 - y3) - (y2 - y1) * (x4 - x3)
    if abs(d) < 1e-9:
        if abs((x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)) > 1e-6:
            return None
        ov = (max(0, min(max(x1, x2), max(x3, x4)) - max(min(x1, x2), min(x3, x4))) +
              max(0, min(max(y1, y2), max(y3, y4)) - max(min(y1, y2), min(y3, y4))))
        return "sobreposto" if ov > eps else None
    u = ((x3 - x1) * (y4 - y3) - (y3 - y1) * (x4 - x3)) / d
    w = ((x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)) / d
    L1, L2 = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5, ((x4 - x3) ** 2 + (y4 - y3) ** 2) ** .5
    if eps < u * L1 < L1 - eps and eps < w * L2 < L2 - eps:
        return "cruza"
    return None

def checar():
    segs = []
    for k, c in enumerate(con):
        pts = tracado(c)
        segs += [(k, pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    achados = set()
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if segs[i][0] != segs[j][0]:
                r = cruza(segs[i][1:], segs[j][1:])
                if r:
                    a, b = con[segs[i][0]], con[segs[j][0]]
                    achados.add(f"{r}: {a[0]}>{a[1]}  X  {b[0]}>{b[1]}")
    return len(segs), sorted(achados)

d = {"version": 1, "author": "Rafael Diniz - DDS-01", "editor": "wokwi",
     "parts": parts, "connections": con, "dependencies": {},
     "serialMonitor": {"display": "always"}}

if "--linha" in sys.argv:
    print(json.dumps(d, ensure_ascii=True))
else:
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagram.json")
    with open(destino, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)
    print("gravado", destino, "|", len(parts), "pecas,", len(con), "ligacoes")
    # versão para o professor: o mesmo circuito, sem a legenda de texto embaixo
    limpo = dict(d, parts=[p for p in parts if not p["id"].startswith("leg")])
    destino2 = os.path.join(os.path.dirname(destino), "diagram_professor.json")
    with open(destino2, "w", encoding="utf-8") as fh:
        json.dump(limpo, fh, ensure_ascii=False, indent=2)
    print("gravado", destino2, "(sem legenda)")
    n, problemas = checar()
    print(f"checagem: {n} segmentos de fio,", "nenhum cruzamento" if not problemas else f"{len(problemas)} problema(s):")
    for p in problemas:
        print("  ", p)
