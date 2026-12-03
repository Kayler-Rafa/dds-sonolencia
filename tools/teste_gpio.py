#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — teste do circuito pino a pino (tarefa C7)

Guia o Rafael, por texto, a validar cada componente montado na protoboard
conforme docs/CONEXOES.md. No fim grava um relatório em ../evidencias/.

    source ~/dds-venv/bin/activate
    python ~/rasp/tools/teste_gpio.py          # com o circuito montado
    python ~/rasp/tools/teste_gpio.py --mock   # sem circuito: pinos simulados, respostas automáticas
"""

import argparse, os, sys, time

# pinos (BCM) — os mesmos de src/ear_live.py e docs/CONEXOES.md
LED_VERDE, LED_AMARELO, LED_VERMELHO = 22, 23, 24
BUZZER, BOTAO = 13, 27
TONS_HZ = (2000, 2600, 3200)

DIR_EVID = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidencias")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="pinos simulados, sem circuito")
    args = ap.parse_args()

    from gpiozero import Device, LED, Button, TonalBuzzer
    from gpiozero.tones import Tone
    if args.mock:
        from gpiozero.pins.mock import MockFactory, MockPWMPin
        Device.pin_factory = MockFactory(pin_class=MockPWMPin)

    resultados = []

    def perguntar(item, pergunta, verificar_mock=None):
        if args.mock:
            ok = verificar_mock() if verificar_mock else True
            print(f"    (mock) {pergunta} -> {'s' if ok else 'n'}")
        else:
            while True:
                r = input(f"    {pergunta} [s/n] ").strip().lower()
                if r in ("s", "n"):
                    break
            ok = r == "s"
        resultados.append((item, ok))
        print(f"    {'[ok]' if ok else '[erro]'} {item}")
        return ok

    print("== DDS-01 — teste do circuito (C7)")
    print("[info] confira antes: Pi DESLIGADO enquanto monta; GPIO é 3,3 V.\n")

    # 1) LEDs: um de cada vez
    for nome, pino in (("LED verde (GPIO22, pino 15)", LED_VERDE),
                       ("LED amarelo (GPIO23, pino 16)", LED_AMARELO),
                       ("LED vermelho (GPIO24, pino 18)", LED_VERMELHO)):
        print(f"[info] {nome}: vai piscar 3 vezes")
        led = LED(pino)
        estados = []
        for _ in range(3):
            led.on();  estados.append(led.value); time.sleep(0.4)
            led.off(); estados.append(led.value); time.sleep(0.4)
        perguntar(nome, "Ele piscou 3 vezes e os outros ficaram apagados?",
                  lambda: estados == [1, 0] * 3)
        led.close()

    # 2) buzzer passivo
    bz = TonalBuzzer(BUZZER, mid_tone=Tone(2000.0), octaves=1)
    for f in TONS_HZ:
        print(f"[info] buzzer (GPIO13, pino 33): tom de {f} Hz por 0,6 s")
        bz.play(Tone(float(f)))
        tocado = bz.tone is not None and round(bz.tone.frequency) == f
        time.sleep(0.6)
        bz.stop()
        perguntar(f"buzzer {f} Hz", "Ouviu o tom?", lambda: tocado)
    perguntar("buzzer: tons diferentes", "Os 3 tons soaram diferentes (subindo)?")
    bz.close()

    # 3) botão com pull-up interno
    bt = Button(BOTAO, pull_up=True, bounce_time=0.05)
    print("[info] botão (GPIO27, pino 13 -> GND pino 14)")
    print("    solto ele deve ler 'não apertado'", "-> ok" if not bt.is_pressed else "-> [aviso] lendo apertado")
    if args.mock:
        bt.pin.drive_low()            # simula o aperto
        apertou = bt.wait_for_press(timeout=1)
        bt.pin.drive_high()
    else:
        print("    aperte o botão (30 s)...")
        apertou = bt.wait_for_press(timeout=30)
    resultados.append(("botão", bool(apertou)))
    print(f"    {'[ok]' if apertou else '[erro]'} botão {'detectado' if apertou else 'não detectado em 30 s'}")
    bt.close()

    # relatório
    ok_total = all(ok for _, ok in resultados)
    os.makedirs(DIR_EVID, exist_ok=True)
    nome = time.strftime("teste_gpio_%Y-%m-%d_%H%M%S") + ("_mock" if args.mock else "") + ".txt"
    caminho = os.path.join(DIR_EVID, nome)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(f"DDS-01 — teste do circuito (C7) — {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"modo: {'MOCK (pinos simulados, sem circuito)' if args.mock else 'circuito real'}\n\n")
        for item, ok in resultados:
            f.write(f"{'OK  ' if ok else 'FALHA'}  {item}\n")
        f.write(f"\nresultado: {'APROVADO' if ok_total else 'REPROVADO'}\n")
    print(f"\n{'[ok] circuito aprovado' if ok_total else '[erro] há itens com falha'} — relatório em {caminho}")
    if not ok_total:
        print("[info] dicas: LED invertido (perna longa no resistor), fio do buzzer fora do pino 33,"
              " buzzer ativo em vez de passivo (tons iguais/ruído)")
    sys.exit(0 if ok_total else 1)


if __name__ == "__main__":
    main()
