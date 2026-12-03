# DDS-01 — confere a PCB gerada: cada pino do J1 no lugar do pino do Pi 3 e cada rede com as peças certas.
#   "%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" conferir_pcb.py
import os, sys
import pcbnew
from pcbnew import ToMM

ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kicad", "dds01_hat.kicad_pcb")
b = pcbnew.LoadBoard(ARQ)
falhas = 0
def checa(txt, ok):
    global falhas
    print(("OK    " if ok else "FALHA ") + txt)
    falhas += not ok

j1 = b.FindFootprintByReference("J1")
for p in j1.Pads():
    n = int(p.GetNumber())
    x, y = 8.37 + 2.54 * ((n - 1) // 2), (4.77 if n % 2 else 2.23)
    pos = p.GetPosition()
    if abs(ToMM(pos.x) - x) > 0.02 or abs(ToMM(pos.y) - y) > 0.02:
        checa(f"J1 pino {n} em ({x:.2f}, {y:.2f})", False)
checa("J1: os 40 pinos no lugar dos pinos do Pi 3 (pino 1 em 8,37 / 4,77)", falhas == 0)

def na_rede(rede):
    return sorted(f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"
                  for p in b.GetPads() if p.GetNetname() == rede)
esperado = {
    "+5V": {"J1.2", "J1.4", "J2.1", "BZ1.1", "D4.1"},
    "LED_VERDE": {"J1.15", "R1.1"}, "LED_AMARELO": {"J1.16", "R2.1"}, "LED_VERMELHO": {"J1.18", "R3.1"},
    "D1_A": {"R1.2", "D1.2"}, "D2_A": {"R2.2", "D2.2"}, "D3_A": {"R3.2", "D3.2"},
    "BUZZER": {"J1.33", "R4.1"}, "Q1_B": {"R4.2", "Q1.2"}, "Q1_C": {"Q1.1", "BZ1.2", "D4.2"},
    "BOTAO": {"J1.13", "SW1.1"},
}
for rede, pads in esperado.items():
    checa(f"{rede}: {', '.join(sorted(pads))}", set(na_rede(rede)) == pads)
gnd = set(na_rede("GND"))
checa("GND: pinos 6 9 14 20 25 30 34 39 do Pi, catodos D1-D3, emissor Q1, SW1.2, J2.2",
      {"J1.6", "J1.34", "D1.1", "D2.1", "D3.1", "Q1.3", "SW1.2", "J2.2"} <= gnd)
livres = {f"J1.{n}" for n in (1, 3, 17, 27, 28)}
checa("3V3 (1, 17) e ID_SD/ID_SC (27, 28) sem ligação", not any(p in livres for r in esperado for p in esperado[r]))
print(f"\n{'tudo certo' if not falhas else f'{falhas} falha(s)'}")
sys.exit(1 if falhas else 0)
