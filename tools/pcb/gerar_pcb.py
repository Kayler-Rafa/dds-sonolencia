# DDS-01 — gera a PCB (formato HAT do Raspberry Pi 3) no KiCad, com as peças e as trilhas.
# Rodar com o Python do KiCad (tem o módulo pcbnew):
#   "%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" gerar_pcb.py
# Saída: tools/pcb/kicad/dds01_hat.kicad_pcb (projeto editável). Os Gerbers saem com fabricar.ps1.
# Plano das posições: layout_plano.md. Circuito: esquema_pcb.svg (gerar_esquema.py).
import os, sys
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

DIR = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(DIR, "kicad")
os.makedirs(SAIDA, exist_ok=True)
ARQ = os.path.join(SAIDA, "dds01_hat.kicad_pcb")
LIBS = os.path.join(os.path.dirname(os.path.dirname(pcbnew.__file__ if hasattr(pcbnew, "__file__") else sys.executable)),
                    "share", "kicad", "footprints")
if not os.path.isdir(LIBS):
    LIBS = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "share", "kicad", "footprints")

def P(x, y): return VECTOR2I(FromMM(x), FromMM(y))

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = FromMM(0.2)
ds.m_MinClearance = FromMM(0.2)
ds.m_ViasMinSize = FromMM(0.5)
ds.m_HoleClearance = FromMM(0.25)
ds.SetCopperLayerCount(2)

# ---------------------------------------------------------------- redes
NOMES = ["GND", "+5V", "LED_VERDE", "LED_AMARELO", "LED_VERMELHO", "D1_A", "D2_A", "D3_A",
         "BUZZER", "Q1_B", "Q1_C", "BOTAO"]
REDE = {}
for n in NOMES:
    ni = pcbnew.NETINFO_ITEM(board, n)
    board.Add(ni)
    REDE[n] = ni

# ---------------------------------------------------------------- contorno (65 x 56,5, raio 3) e rasgo da câmera
def contorno_arredondado(x0, y0, x1, y1, r, camada=pcbnew.Edge_Cuts, w=0.1):
    segs = [((x0 + r, y0), (x1 - r, y0)), ((x1, y0 + r), (x1, y1 - r)),
            ((x1 - r, y1), (x0 + r, y1)), ((x0, y1 - r), (x0, y0 + r))]
    for a, b in segs:
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(camada); s.SetWidth(FromMM(w)); board.Add(s)
    for cx, cy, ax, ay in ((x0 + r, y0 + r, x0, y0 + r), (x1 - r, y0 + r, x1 - r, y0),
                           (x1 - r, y1 - r, x1, y1 - r), (x0 + r, y1 - r, x0 + r, y1)):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(P(cx, cy)); s.SetStart(P(ax, ay)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        s.SetLayer(camada); s.SetWidth(FromMM(w)); board.Add(s)

contorno_arredondado(0, 0, 65, 56.5, 3)
# rasgo para o flat da câmera: conector CSI do Pi 3 a 45 mm da esquerda, ~11,5 mm da borda de baixo
RASGO = (36.5, 43.5, 53.5, 45.5)
contorno_arredondado(*RASGO, 0.99)

# ---------------------------------------------------------------- peças
def carregar(lib, nome):
    fp = pcbnew.FootprintLoad(os.path.join(LIBS, lib + ".pretty"), nome)
    if fp is None:
        sys.exit(f"[erro] pegada não encontrada: {lib}:{nome}")
    return fp

def pads_de(fp):
    d = {}
    for p in fp.Pads():
        d.setdefault(p.GetNumber(), []).append(p)
    return d

def posicionar(fp, alvos, ref, valor, verso=False):
    """Gira/espelha a pegada até os pads caírem nos alvos {pad: (x, y)} (olhando de cima)."""
    board.Add(fp)
    fp.SetReference(ref); fp.SetValue(valor)
    if verso:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    primeiro = next(iter(alvos))
    for ang in (0, 90, 180, 270):
        fp.SetOrientationDegrees(ang)
        p0 = pads_de(fp)[primeiro][0].GetPosition()
        alvo0 = P(*alvos[primeiro])
        fp.Move(alvo0 - p0)
        ok = True
        for nome, (x, y) in alvos.items():
            pos = [p.GetPosition() for p in pads_de(fp)[nome]]
            if not any(abs(ToMM(q.x) - x) < 0.06 and abs(ToMM(q.y) - y) < 0.06 for q in pos):
                ok = False
        if ok:
            return fp
    sys.exit(f"[erro] não consegui alinhar {ref}")

def redes(fp, mapa):
    for p in fp.Pads():
        n = mapa.get(p.GetNumber())
        if n:
            p.SetNet(REDE[n])

def pad_xy(fp, nome):
    q = pads_de(fp)[nome][0].GetPosition()
    return ToMM(q.x), ToMM(q.y)

# J1: fêmea 2x20 soldada por baixo (encaixa no GPIO do Pi). Pino n no mesmo lugar do pino n do Pi.
def pino_pi(n):
    col = (n - 1) // 2
    return 8.37 + 2.54 * col, (4.77 if n % 2 else 2.23)
J1 = posicionar(carregar("Connector_PinSocket_2.54mm", "PinSocket_2x20_P2.54mm_Vertical"),
                {"1": pino_pi(1), "2": pino_pi(2), "3": pino_pi(3)}, "J1", "GPIO Pi 3", verso=True)
GND_PI = {"6", "9", "14", "20", "25", "30", "34", "39"}
redes(J1, {**{g: "GND" for g in GND_PI}, "2": "+5V", "4": "+5V", "13": "BOTAO", "15": "LED_VERDE",
           "16": "LED_AMARELO", "18": "LED_VERMELHO", "33": "BUZZER"})

J2 = posicionar(carregar("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical"),
                {"1": (12.18, 9.5), "2": (14.72, 9.5)}, "J2", "VENTOINHA")
redes(J2, {"1": "+5V", "2": "GND"})

RES = "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
LEDS = [("R1", "D1", 11.54, 9.0, "LED_VERDE", "D1_A", "verde"),
        ("R2", "D2", 19.54, 17.0, "LED_AMARELO", "D2_A", "amarelo"),
        ("R3", "D3", 29.96, 25.0, "LED_VERMELHO", "D3_A", "vermelho")]
pecas = {}
for rref, dref, xr, xk, rede_in, rede_a, cor in LEDS:
    r = posicionar(carregar("Resistor_THT", RES), {"1": (xr, 30.0), "2": (xr, 37.62)}, rref, "330")
    redes(r, {"1": rede_in, "2": rede_a})
    d = posicionar(carregar("LED_THT", "LED_D5.0mm"), {"1": (xk, 49.0), "2": (xk + 2.54, 49.0)}, dref, f"LED {cor}")
    redes(d, {"1": "GND", "2": rede_a})
    pecas[rref], pecas[dref] = r, d

R4 = posicionar(carregar("Resistor_THT", RES), {"1": (49.01, 10.0), "2": (49.01, 17.62)}, "R4", "1k")
redes(R4, {"1": "BUZZER", "2": "Q1_B"})
# pegada "Wide": pernas abertas a 2,54 mm (a de 1,27 mm é ruim de soldar à mão e faz ponte de solda)
Q1 = posicionar(carregar("Package_TO_SOT_THT", "TO-92_Inline_Wide"),
                {"1": (46.47, 22.0), "2": (49.01, 22.0), "3": (51.55, 22.0)}, "Q1", "BC338")
redes(Q1, {"1": "Q1_C", "2": "Q1_B", "3": "GND"})
BZ = posicionar(carregar("Buzzer_Beeper", "Buzzer_12x9.5RM7.6"), {"1": (34.2, 24.0), "2": (41.8, 24.0)},
                "BZ1", "buzzer passivo")
redes(BZ, {"1": "+5V", "2": "Q1_C"})
D4 = posicionar(carregar("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal"), {"1": (34.2, 15.0), "2": (41.82, 15.0)},
                "D4", "1N4148")
redes(D4, {"1": "+5V", "2": "Q1_C"})
SW = posicionar(carregar("Button_Switch_THT", "SW_PUSH_6mm"), {"1": (52.0, 32.0), "2": (52.0, 36.5)}, "SW1", "botao")
redes(SW, {"1": "BOTAO", "2": "GND"})
for i, (x, y) in enumerate(((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)), 1):
    h = carregar("MountingHole", "MountingHole_2.7mm_M2.5")
    board.Add(h); h.SetReference(f"H{i}"); h.SetPosition(P(x, y)); h.Reference().SetVisible(False)

# ---------------------------------------------------------------- trilhas
F, B = pcbnew.F_Cu, pcbnew.B_Cu
def trilha(pontos, rede, camada=F, w=0.3):
    for a, b in zip(pontos, pontos[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(P(*a)); t.SetEnd(P(*b))
        t.SetWidth(FromMM(w)); t.SetLayer(camada); t.SetNet(REDE[rede]); board.Add(t)
def via(x, y, rede):
    v = pcbnew.PCB_VIA(board); v.SetPosition(P(x, y)); v.SetDrill(FromMM(0.3)); v.SetWidth(FromMM(0.6))
    v.SetNet(REDE[rede]); board.Add(v)

# +5V: pino 2 -> pino 4 -> J2.1 (ventoinha); por baixo até o D4 (catodo) e o + do buzzer
trilha([pino_pi(2), pino_pi(4)], "+5V", F, 0.5)
trilha([pino_pi(4), (12.18, 3.5), (12.18, 9.5)], "+5V", F, 0.3)
trilha([(12.18, 9.5), (12.18, 12.0), (34.2, 12.0), (34.2, 15.0)], "+5V", B, 0.5)
trilha([(34.2, 15.0), pad_xy(BZ, "1")], "+5V", F, 0.5)
# GND da ventoinha: pino 6 -> J2.2
trilha([pino_pi(6), (14.72, 3.5), (14.72, 9.5)], "GND", F, 0.3)
# LEDs: GPIO -> resistor -> LED (os pares saem entre os pads da fileira de dentro)
trilha([pino_pi(15), (26.15, 22.0), (11.54, 22.0), (11.54, 30.0)], "LED_VERDE")
trilha([pino_pi(16), (27.42, 3.5), (27.42, 24.0), (19.54, 24.0), (19.54, 30.0)], "LED_AMARELO")
trilha([pino_pi(18), (29.96, 3.5), (29.96, 30.0)], "LED_VERMELHO")
trilha([(11.54, 37.62), pad_xy(pecas["D1"], "2")], "D1_A")
trilha([(19.54, 37.62), pad_xy(pecas["D2"], "2")], "D2_A")
xa3, ya3 = pad_xy(pecas["D3"], "2")
trilha([(29.96, 37.62), (29.96, ya3 - (29.96 - xa3)), (xa3, ya3)], "D3_A")
# buzzer: GPIO13 -> 1k -> base; coletor -> buzzer (-) e anodo do D4
trilha([pino_pi(33), (49.01, 10.0)], "BUZZER")
trilha([(49.01, 17.62), (49.01, 22.0)], "Q1_B")
xbz, ybz = pad_xy(BZ, "2")
trilha([(46.47, 22.0), (46.47, ybz), (xbz, ybz)], "Q1_C", F, 0.5)
xd4, yd4 = pad_xy(D4, "2")
trilha([(xd4, yd4), (xd4, ybz - 1.5), (xbz, ybz)], "Q1_C", F, 0.5)
# botão: GPIO27 desce, passa para baixo por uma via e vai até o SW1
trilha([pino_pi(13), (23.61, 8.0)], "BOTAO")
via(23.61, 8.0, "BOTAO")
trilha([(23.61, 8.0), (54.5, 8.0), (54.5, 29.5), (52.0, 32.0)], "BOTAO", B)   # desvia do emissor do Q1
# o SW_PUSH_6mm tem dois pads "1" (e dois "2") que o KiCad não considera ligados entre si: liga os dois "1"
p1a, p1b = [(ToMM(p.GetPosition().x), ToMM(p.GetPosition().y)) for p in pads_de(SW)["1"]]
trilha([p1a, p1b], "BOTAO", B)

# ---------------------------------------------------------------- plano de GND nas duas faces
for camada in (F, B):
    z = pcbnew.ZONE(board)
    z.SetLayer(camada); z.SetNet(REDE["GND"])
    z.SetLocalClearance(FromMM(0.3)); z.SetMinThickness(FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(FromMM(0.4)); z.SetThermalReliefSpokeWidth(FromMM(0.4))
    o = z.Outline(); o.NewOutline()
    for x, y in ((0.5, 0.5), (64.5, 0.5), (64.5, 56.0), (0.5, 56.0)):
        o.Append(FromMM(x), FromMM(y))
    board.Add(z)

# ---------------------------------------------------------------- textos na serigrafia
def texto(t, x, y, tam=1.0, camada=pcbnew.F_SilkS):
    s = pcbnew.PCB_TEXT(board); s.SetText(t); s.SetPosition(P(x, y)); s.SetLayer(camada)
    s.SetTextSize(VECTOR2I(FromMM(tam), FromMM(tam))); s.SetTextThickness(FromMM(tam * 0.15)); board.Add(s)
texto("DDS-01  HAT Pi 3", 20.0, 54.6, 1.2)
texto("VENT + -", 13.4, 11.8, 0.8)
texto("CAMERA (flat)", 45.0, 47.6, 0.9)
texto("BOTAO", 55.3, 28.6, 0.8)
texto("lado reto", 49.0, 26.2, 0.8)          # a pegada TO-92 tem o lado reto para baixo (C B E da esquerda p/ direita)
texto("1", 6.6, 6.2, 0.8)
for (_, _, _, xk, _, _, cor) in LEDS:
    texto(cor.upper(), xk + 1.27, 43.4, 0.8)
# referências fora de cima dos pads/outras serigrafias
for fp, x, y in ((BZ, 38.0, 31.6), (SW, 55.25, 39.6), (Q1, 54.6, 20.0)):
    fp.Reference().SetPosition(P(x, y))

pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(ARQ)
# projeto mínimo para abrir no KiCad
pro = os.path.join(SAIDA, "dds01_hat.kicad_pro")
if not os.path.exists(pro):
    open(pro, "w", encoding="utf-8").write("{}\n")
print("[ok] gravado", ARQ)
for ref, fp in (("J1", J1), ("Q1", Q1), ("BZ1", BZ), ("SW1", SW), ("D4", D4), ("J2", J2)):
    print(f"   {ref}: lado {'baixo' if fp.IsFlipped() else 'cima'}, giro {fp.GetOrientationDegrees():.0f} graus")
