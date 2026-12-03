#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — toca os sons dos níveis 1, 2 e 3 exatamente como o ear_live.py (sem câmera).

    source ~/dds-venv/bin/activate
    python ~/rasp/tools/ouvir_niveis.py
"""
import os, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ear_live as E    # noqa: E402  (usa a mesma sinalizar() e os mesmos tons)

if not E.TEM_GPIO:
    sys.exit("[erro] GPIO indisponível")
print(f"[info] tom: {E.TOM_HZ} Hz")
for nivel, nome, espera in ((1, "nível 1: 1 bipe", 1.5), (2, "nível 2: 3 bipes", 1.5),
                            (3, "nível 3: contínuo (3 s)", 3.0)):
    print(f"[info] {nome}")
    E.sinalizar(nivel)
    time.sleep(espera)
    E.sinalizar(0)
    time.sleep(0.8)
E.sinalizar(0)
print("[ok] fim")
