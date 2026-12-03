#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — simulação da integração nível -> LED/buzzer (apoio à C8, sem circuito)

Alimenta o MESMO dds_core.Detector e a MESMA sinalizar() do ear_live.py com
sequências sintéticas de EAR, em tempo simulado a 10 fps, com pinos mock do gpiozero.
Confere a cada mudança de nível qual LED acendeu e qual tom o buzzer recebeu.

    python simular_integracao.py            # roda os cenários e grava em ../evidencias/simulacao/
    python simular_integracao.py --fps 8
"""

import argparse, csv, os, sys, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from gpiozero import Device                                   # noqa: E402
from gpiozero.pins.mock import MockFactory, MockPWMPin        # noqa: E402
Device.pin_factory = MockFactory(pin_class=MockPWMPin)

import dds_core as C                                          # noqa: E402
import ear_live as E                                          # noqa: E402  (usa a sinalizar() real)

DIR_SAIDA = os.path.join(RAIZ, "evidencias", "simulacao")
ABERTO, FECHADO, LIMIAR = 0.28, 0.10, 0.21


def piscadas(dur, periodo=4.0, piscada=0.15):
    """EAR(t): olho aberto com uma piscada curta a cada `periodo` s."""
    return lambda t: FECHADO if (t % periodo) < piscada else ABERTO


def cenarios():
    normal = piscadas(9999)
    return {
        "1_piscar_normal_2min": (120, piscadas(120)),
        "2_microssono_2s": (24, lambda t: FECHADO if 20.0 <= t < 22.0 else normal(t)),
        "3_sonolencia_progressiva": (150, lambda t:
            # fração de olho fechado sobe: 4 % -> 12 % -> 20 % -> 30 % a cada 30 s (piscadas longas)
            FECHADO if (t % 2.0) < 2.0 * (0.04 if t < 30 else 0.12 if t < 60 else 0.20 if t < 90 else 0.30)
            else ABERTO),
        "4_perde_rosto": (30, lambda t: None if 15.0 <= t < 25.0 else
                          (FECHADO if (t % 1.0) < 0.5 else ABERTO)),
    }


def estado_hw():
    led = "verde" if E.led_ok.value else "amarelo" if E.led_warn.value else "vermelho" if E.led_alarm.value else "nenhum"
    return led, (None if E.buzzer.tone is None else round(E.buzzer.tone.frequency))


def rodar(nome, dur, ear_de_t, fps, out):
    det = C.Detector(limiar_ear=LIMIAR, janela_s=60.0)
    E.sinalizar(0)
    time.sleep(0.05)
    dt = 1.0 / fps
    t0_real = 1_000_000.0
    nivel_ant, eventos, linhas = 0, [], []
    t_fechou = None
    for i in range(int(dur * fps)):
        t = i * dt
        ear = ear_de_t(t)
        if ear is not None and ear < LIMIAR and t_fechou is None:
            t_fechou = t
        elif ear is None or ear >= LIMIAR:
            t_fechou = None
        nivel = det.atualizar(ear, t0_real + t)
        if nivel != nivel_ant:
            E.sinalizar(nivel)
            time.sleep(0.03)                 # deixa a thread do bipe começar
            led, tom = estado_hw()
            eventos.append((t, nivel_ant, nivel, led, tom,
                            None if t_fechou is None else t - t_fechou))
            nivel_ant = nivel
        if i % max(1, int(fps / 2)) == 0:     # CSV no mesmo formato do ear_live (a cada ~0,5 s)
            linhas.append([f"{t0_real + t:.2f}", "" if ear is None else f"{ear:.4f}",
                           f"{det.perclos:.4f}", nivel, f"{fps:.1f}", "simulado", "",
                           0 if ear is None else 1])

    with open(os.path.join(DIR_SAIDA, nome + ".csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(E.COLUNAS_LOG); w.writerows(linhas)

    print(f"\n== {nome} ({dur} s a {fps} fps, limiar {LIMIAR})", file=out)
    if not eventos:
        print("   nenhuma mudança de nível (ficou em VIGILANCIA)", file=out)
    for t, a, b, led, tom, fechado_ha in eventos:
        extra = f" | olho fechado há {fechado_ha:.2f} s" if fechado_ha is not None else ""
        print(f"   t={t:6.1f}s  {C.NOMES[a]:<10} -> {C.NOMES[b]:<10} | LED {led:<8} | buzzer {tom or '-'} Hz{extra}",
              file=out)
    return eventos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fps", type=float, default=10.0)
    args = ap.parse_args()
    os.makedirs(DIR_SAIDA, exist_ok=True)

    import io
    out = io.StringIO()
    print(f"DDS-01 — simulação nível -> LED/buzzer — {time.strftime('%Y-%m-%d %H:%M:%S')}", file=out)
    print("Detector e sinalizar() reais; pinos mock (sem circuito); tempo simulado.", file=out)
    res = {n: rodar(n, d, f, args.fps, out) for n, (d, f) in cenarios().items()}

    # critérios (seção 7 do PROJETO.md, no que a simulação alcança)
    chk = []
    ev = res["1_piscar_normal_2min"]
    chk.append(("piscar normal 2 min fica em nível 0", not ev))
    ev = [e for e in res["2_microssono_2s"] if e[2] == 3]
    lat = ev[0][5] if ev and ev[0][5] is not None else None
    chk.append((f"microssono: nível 3 em <= 1,5 s (medido {lat:.2f} s)" if lat is not None else "microssono: nível 3", bool(ev) and lat is not None and lat <= 1.5))
    chk.append((f"nível 3: LED vermelho + tom contínuo {E.TOM_CONTINUO} Hz", bool(ev) and ev[0][3] == "vermelho" and ev[0][4] == E.TOM_CONTINUO))
    niveis = [e[2] for e in res["3_sonolencia_progressiva"]]
    chk.append((f"sonolência progressiva passa por 1, 2 e 3 (sequência {niveis})", {1, 2, 3} <= set(niveis)))
    ok1 = [e for e in res["3_sonolencia_progressiva"] if e[2] == 1]
    chk.append((f"nível 1: LED amarelo + bipe {E.TOM_HZ} Hz", bool(ok1) and ok1[0][3] == "amarelo" and ok1[0][4] == E.TOM_HZ))
    ev4 = res["4_perde_rosto"]
    chk.append(("perder o rosto leva a nível 0 (LED verde, buzzer mudo)",
                any(e[2] == 0 and e[3] == "verde" and e[4] is None for e in ev4) or not ev4))

    print("\n== critérios", file=out)
    for txt, ok in chk:
        print(f"   {'OK   ' if ok else 'FALHA'} {txt}", file=out)
    print(f"\nresultado: {'APROVADO' if all(ok for _, ok in chk) else 'REPROVADO'}", file=out)

    rel = out.getvalue()
    print(rel)
    caminho = os.path.join(DIR_SAIDA, time.strftime("simulacao_%Y-%m-%d_%H%M%S.txt"))
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(rel)
    print(f"[ok] relatório: {caminho}")
    E.sinalizar(0)


if __name__ == "__main__":
    main()
