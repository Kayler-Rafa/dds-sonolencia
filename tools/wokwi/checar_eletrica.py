# Confere a parte elétrica de tools/wokwi/diagram.json: monta as "redes" (o que está ligado a quê),
# levando em conta que na protoboard os furos a-e (e f-j) de cada coluna são ligados por dentro
# e que cada trilho é contínuo. Depois verifica cada caminho do circuito e procura curtos.
#   python checar_eletrica.py
import json, os, re, sys

d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagram.json"), encoding="utf-8"))
pai = {}
def raiz(x):
    pai.setdefault(x, x)
    while pai[x] != x:
        pai[x] = pai[pai[x]]
        x = pai[x]
    return x
def une(a, b): pai[raiz(a)] = raiz(b)
def no(p):
    m = re.match(r"bb1:(\d+)t\.[a-e]$", p)
    if m: return f"col{m.group(1)}-cima"
    m = re.match(r"bb1:(\d+)b\.[f-j]$", p)
    if m: return f"col{m.group(1)}-baixo"
    m = re.match(r"bb1:(tp|tn|bp|bn)\.\d+$", p)
    if m: return {"tp": "+cima", "tn": "-cima", "bp": "+baixo", "bn": "-baixo"}[m.group(1)]
    if re.match(r"pico:GND\.\d+$", p): return "GND"
    return p
for a, b, *_ in d["connections"]:
    une(no(a), no(b))
lig = lambda a, b: raiz(no(a)) == raiz(no(b))

# Placa girada 180° no Wokwi: coluna real n = furo 31-n do Wokwi (ver gerar_diagrama.py)
def real(n, r): return f"bb1:{31 - n}{'t' if r in 'abcde' else 'b'}.{r}"
GND = "pico:GND.4"
testes = [
    ("pino 34 (GND) chega aos dois trilhos -", lig(GND, "bb1:tn.1") and lig(GND, "bb1:bn.1")),
    ("pino 2 (5V) chega aos dois trilhos +", lig("pico:VBUS", "bb1:tp.1") and lig("pico:VBUS", "bb1:bp.1")),
]
for cor, gp, r, led in [("verde", "GP10", "r1", "led1"), ("amarelo", "GP11", "r2", "led2"), ("vermelho", "GP12", "r3", "led3")]:
    testes += [
        (f"LED {cor}: pino -> resistor", lig(f"pico:{gp}", f"{r}:1")),
        (f"LED {cor}: resistor -> + do LED", lig(f"{r}:2", f"{led}:A")),
        (f"LED {cor}: - do LED -> GND", lig(f"{led}:C", GND)),
        (f"LED {cor}: sem curto (+ e - separados)", not lig(f"{led}:A", f"{led}:C")),
        (f"LED {cor}: resistor sem curto", not lig(f"{r}:1", f"{r}:2")),
    ]
# transistor BC338 (no Wokwi: porta NOT q1): C = j23, B = j24, E = j25
C, B, E = real(23, "j"), real(24, "j"), real(25, "j")
testes += [
    ("botao: pino 13 -> um lado (a28/e28)", lig("pico:GP16", "btn1:2.r")),
    ("botao: outro lado (f30/j30) -> GND", lig("btn1:1.l", GND)),
    ("botao: solto nao liga pino 13 ao GND", not lig("pico:GP16", GND)),
    ("buzzer: pino 33 -> 1k", lig("pico:GP13", "r4:1")),
    ("buzzer: 1k -> base (j24)", lig("r4:2", B)),
    ("buzzer: coletor (j23) -> buzzer (-)", lig(C, "bz1:1")),
    ("buzzer: buzzer (+) -> 5V", lig("bz1:2", "pico:VBUS")),
    ("buzzer: emissor (j25) -> GND", lig(E, GND)),
    ("transistor: C, B e E separados", len({raiz(no(x)) for x in (C, B, E)}) == 3),
    ("porta NOT: IN na base, OUT no coletor", lig("q1:IN", B) and lig("q1:OUT", C)),
    ("buzzer: 1k sem curto", not lig("r4:1", "r4:2")),
    ("pot (so simulacao): VCC 3V3, SIG GP28, GND", lig("pot1:VCC", "pico:3V3") and
     lig("pot1:SIG", "pico:GP28") and lig("pot1:GND", GND)),
    ("ventoinha: + no 5V (VSYS = pino 4), - no GND (pino 6)", lig("fan_p:J", "pico:VSYS") and lig("fan_n:J", GND)),
    ("ventoinha: + e - separados", not lig("fan_p:J", "fan_n:J")),
    ("jumpers dos LEDs, j30 e i25 no trilho - de cima", all(lig(real(c, "e"), "bb1:bn.1") for c in (7, 15, 23))
     and lig(real(30, "j"), "bb1:bn.1") and lig(real(25, "i"), "bb1:bn.1")),
    ("i26 (+ do buzzer) no trilho + de cima", lig(real(26, "i"), "bb1:bp.1")),
    ("5V e GND separados (sem curto na fonte)", not lig("pico:VBUS", GND)),
    ("pinos do Pico todos separados", len({raiz(no(f"pico:{p}")) for p in ("GP10", "GP11", "GP12", "GP13", "GP16", "GP28", "VBUS", "3V3", "GND.4")}) == 9),
]
falhas = 0
for txt, ok in testes:
    print(("OK    " if ok else "FALHA ") + txt)
    falhas += not ok
print(f"\n{len(testes) - falhas}/{len(testes)} verificacoes OK")
sys.exit(1 if falhas else 0)
