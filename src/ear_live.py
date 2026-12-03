#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — detector de sonolência | versão embarcada
Raspberry Pi 3 Model B + câmera NoIR 5MP (OV5647)

Usa o mesmo núcleo (dds_core.py) do banco de testes do notebook.

    python ear_live.py              # com preview (monitor conectado)
    python ear_live.py --headless   # sem janela, via SSH
    python ear_live.py --calibrar   # mede o EAR de repouso por 30 s
    python ear_live.py --headless --duracao 300   # encerra sozinho após 5 min

Cada execução grava um CSV próprio em ../logs/AAAA-MM-DD_HHMMSS.csv.
"""

import argparse, collections, csv, os, signal, sys, threading, time

import numpy as np
import cv2
import mediapipe as mp

import dds_core as C

LARGURA, ALTURA = 640, 480
QUADRO_US       = 33333     # 30 fps fixos: a exposição automática não alonga o quadro no escuro
JANELA_PERCLOS  = 60.0
DIR_SRC         = os.path.dirname(os.path.abspath(__file__))
ARQ_CALIB       = os.path.join(DIR_SRC, "calibracao.txt")
DIR_LOGS        = os.path.join(os.path.dirname(DIR_SRC), "logs")
INTERVALO_LOG_S = 0.5       # uma linha de log a cada 0,5 s (com ou sem rosto)
INTERVALO_STATUS_S = 10.0   # sem terminal (systemd): uma linha de status a cada 10 s
VIGIA_CAMERA_S  = 10.0      # sem quadro novo por 10 s = câmera travada: sai com erro (o systemd religa)
COLUNAS_LOG     = ["timestamp", "ear", "perclos", "nivel", "fps", "origem", "temp_cpu", "face"]


def temp_cpu():
    """Temperatura da CPU em °C (None fora do Pi)."""
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return int(f.read()) / 1000.0
    except (OSError, ValueError):
        return None

# um tom só, o que soou melhor no buzzer do protótipo (Rafael, 29/10)
TOM_HZ = 2000
# padrões de bipe por nível: [(frequência Hz, duração s), ...]; frequência 0 = pausa
BIPES = {1: [(TOM_HZ, 0.20)],
         2: [(TOM_HZ, 0.15), (0, 0.10), (TOM_HZ, 0.15), (0, 0.10), (TOM_HZ, 0.15)]}
TOM_CONTINUO = TOM_HZ       # nível 3

# ------------------------------------------------------------------- GPIO
try:
    from gpiozero import LED, Button, TonalBuzzer
    from gpiozero.tones import Tone
    led_ok, led_warn, led_alarm = LED(22), LED(23), LED(24)
    # a faixa padrão do TonalBuzzer é 220–880 Hz; centrada em 2 kHz com 1 oitava
    # ela vai de ~988 a ~3951 Hz e cobre 2000/2600/2800/3200
    buzzer = TonalBuzzer(13, mid_tone=Tone(2000.0), octaves=1)
    botao  = Button(27, pull_up=True, bounce_time=0.05)
    TEM_GPIO = True
    print("[ok] GPIO inicializado")
except Exception as e:
    print(f"[aviso] GPIO indisponível ({e.__class__.__name__}: {e}); seguindo só com a tela.")
    TEM_GPIO = False
    led_ok = led_warn = led_alarm = buzzer = botao = None

# o som roda fora do laço principal; cada mudança de nível incrementa a
# "geração" e o padrão antigo para no próximo passo
_som_lock = threading.Lock()
_som_ger  = 0


def _erro_buzzer(e):
    print(f"\n[erro] buzzer: {e.__class__.__name__}: {e}")


def _tocar_bipes(padrao, ger):
    try:
        for f, dur in padrao:
            with _som_lock:
                if ger != _som_ger:
                    return
                if f:
                    buzzer.play(Tone(float(f)))
                else:
                    buzzer.stop()
            time.sleep(dur)
        with _som_lock:
            if ger == _som_ger:
                buzzer.stop()
    except Exception as e:
        _erro_buzzer(e)


def sinalizar(nivel):
    """Acende o LED do nível e dispara o som sem bloquear o laço da câmera."""
    global _som_ger
    if not TEM_GPIO:
        return
    led_ok.value    = 1 if nivel == 0 else 0
    led_warn.value  = 1 if nivel in (1, 2) else 0
    led_alarm.value = 1 if nivel == 3 else 0
    try:
        with _som_lock:
            _som_ger += 1
            ger = _som_ger
            if nivel == 3:
                buzzer.play(Tone(float(TOM_CONTINUO)))
            else:
                buzzer.stop()
    except Exception as e:
        _erro_buzzer(e)
        return
    if nivel in BIPES:
        threading.Thread(target=_tocar_bipes, args=(BIPES[nivel], ger),
                         daemon=True).start()


# ---------------------------------------------------------------- câmera
def abrir_camera():
    """Câmera CSI pelo picamera2; cai para webcam USB se não houver."""
    try:
        from picamera2 import Picamera2
        # câmera NoIR: sem o tuning próprio a imagem fica rosada
        try:
            tuning = Picamera2.load_tuning_file("ov5647_noir.json")
            print("[ok] tuning NoIR carregado (ov5647_noir.json)")
        except Exception as e:
            tuning = None
            print(f"[aviso] tuning NoIR indisponível ({e}); usando o padrão")
        cam = Picamera2(tuning=tuning)
        cam.configure(cam.create_preview_configuration(
            main={"size": (LARGURA, ALTURA), "format": "RGB888"},
            controls={"FrameDurationLimits": (QUADRO_US, QUADRO_US)}))
        cam.start(); time.sleep(1.0)
        print("[ok] câmera CSI aberta (picamera2)")
        # o "RGB888" do picamera2 chega ao numpy em ordem BGR, que é o que o OpenCV espera
        return (lambda: cam.capture_array()), cam.stop
    except Exception as e:
        print(f"[aviso] picamera2 indisponível ({e}); tentando webcam USB...")
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA)
        if not cap.isOpened():
            sys.exit("[erro] nenhuma câmera disponível.")
        print("[ok] webcam USB aberta (OpenCV)")
        return (lambda: (cap.read() or (False, None))[1]), cap.release


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--calibrar", action="store_true")
    ap.add_argument("--duracao", type=float, default=0,
                    help="encerra sozinho após N segundos (0 = sem limite)")
    args = ap.parse_args()
    # sem área de trabalho (Pi OS Lite, SSH) a janela do OpenCV derruba o programa
    if not args.headless and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("[aviso] sem tela gráfica: rodando sem janela (--headless)")
        args.headless = True

    limiar = 0.21
    if os.path.exists(ARQ_CALIB) and not args.calibrar:
        limiar = float(open(ARQ_CALIB).read().strip())
        print(f"[ok] limiar calibrado: {limiar:.3f}")

    ler, fechar = abrir_camera()
    malha = mp.solutions.face_mesh.FaceMesh(
        max_num_faces=1, refine_landmarks=False,
        min_detection_confidence=0.5, min_tracking_confidence=0.5)

    det   = C.Detector(limiar_ear=limiar, janela_s=JANELA_PERCLOS)
    lat   = collections.deque(maxlen=120)
    amostras, t_ini = [], time.time()
    silenciado_ate, nivel_ant = 0.0, -1
    t_log = 0.0

    # o systemd para o serviço com SIGTERM: trata como Ctrl+C para apagar LEDs e buzzer
    def _sigterm(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _sigterm)
    em_terminal = sys.stdout.isatty()
    t_status = 0.0

    # um CSV por sessão (C10)
    os.makedirs(DIR_LOGS, exist_ok=True)
    arq_log = os.path.join(DIR_LOGS, time.strftime("%Y-%m-%d_%H%M%S") + ".csv")
    log  = open(arq_log, "w", newline="")
    wlog = csv.writer(log)
    wlog.writerow(COLUNAS_LOG)
    print(f"[info] log desta sessão: {arq_log}")

    # vigia de câmera: em 19/10 o capture_array() ficou bloqueado para sempre, sem erro
    ultimo_quadro = [time.time()]
    def _vigia():
        while True:
            time.sleep(1.0)
            parado = time.time() - ultimo_quadro[0]
            if parado > VIGIA_CAMERA_S:
                print(f"\n[erro] câmera sem quadro há {parado:.0f} s; encerrando "
                      "(confira o flat da câmera)", flush=True)
                try:
                    sinalizar(0); log.flush()
                except Exception:
                    pass
                os._exit(2)
    threading.Thread(target=_vigia, daemon=True).start()

    print("[info] rodando. Ctrl+C encerra.")
    try:
        while True:
            t0 = time.time()
            frame = ler()
            if frame is None:
                continue
            ultimo_quadro[0] = time.time()
            h, w = frame.shape[:2]

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            res = malha.process(rgb)

            ear_v = None
            if res.multi_face_landmarks:
                lms = res.multi_face_landmarks[0].landmark
                ear_v = C.ear_medio(lms, w, h)
                if args.calibrar:
                    amostras.append(ear_v)

            agora = time.time()
            nivel = det.atualizar(ear_v, agora)

            if TEM_GPIO and botao.is_pressed:
                silenciado_ate = agora + 60
                print("\n[info] alerta reconhecido — silenciado por 60 s")
            efetivo = 0 if agora < silenciado_ate else nivel
            if efetivo != nivel_ant:
                sinalizar(efetivo); nivel_ant = efetivo

            lat.append((time.time() - t0) * 1000)
            ms  = sum(lat) / len(lat)
            fps = 1000.0 / ms if ms else 0.0

            if agora - t_log >= INTERVALO_LOG_S:
                t_log = agora
                tc = temp_cpu()
                wlog.writerow([f"{agora:.2f}",
                               f"{ear_v:.4f}" if ear_v is not None else "",
                               f"{det.perclos:.4f}", efetivo, f"{fps:.1f}", "pi3b",
                               f"{tc:.1f}" if tc is not None else "",
                               0 if ear_v is None else 1]); log.flush()

            if args.calibrar and agora - t_ini > 30:
                if not amostras:
                    print("\n[erro] nenhum rosto em 30 s; calibração não gravada.")
                    break
                base = float(np.percentile(amostras, 50))
                limiar = round(base * 0.75, 4)
                open(ARQ_CALIB, "w").write(f"{limiar:.4f}")
                print(f"\n[ok] EAR de repouso (mediana) = {base:.3f} em {len(amostras)} quadros")
                print(f"[ok] limiar = {limiar:.3f} gravado em {ARQ_CALIB}")
                break

            if args.duracao and agora - t_ini >= args.duracao:
                print(f"\n[info] {args.duracao:.0f} s concluídos.")
                break

            if args.headless:
                e = f"{ear_v:.3f}" if ear_v is not None else " -- "
                aq = "" if det.aquecido else " (aquecendo)"
                linha = (f"EAR {e} | PERCLOS {det.perclos*100:5.1f}%{aq} | "
                         f"{C.NOMES[efetivo]:<11} | {fps:4.1f} fps | {ms:5.1f} ms")
                if em_terminal:
                    print(f"\r{linha}   ", end="", flush=True)
                elif agora - t_status >= INTERVALO_STATUS_S:
                    t_status = agora
                    print(f"[info] {linha}", flush=True)
            else:
                cor = [(90,190,90),(0,190,240),(0,140,255),(60,60,240)][efetivo]
                cv2.putText(frame, f"EAR {ear_v:.3f}" if ear_v is not None else "sem face",
                            (10,30), cv2.FONT_HERSHEY_SIMPLEX, .8, cor, 2)
                cv2.putText(frame, f"PERCLOS {det.perclos*100:.1f}%  {C.NOMES[efetivo]}",
                            (10,62), cv2.FONT_HERSHEY_SIMPLEX, .65, cor, 2)
                cv2.putText(frame, f"{fps:.1f} fps  {ms:.0f} ms",
                            (10,90), cv2.FONT_HERSHEY_SIMPLEX, .55, (200,200,200), 1)
                if res.multi_face_landmarks:
                    lms = res.multi_face_landmarks[0].landmark
                    for i in C.OLHO_ESQ + C.OLHO_DIR:
                        cv2.circle(frame, (int(lms[i].x*w), int(lms[i].y*h)), 2, cor, -1)
                cv2.imshow("DDS-01", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    except KeyboardInterrupt:
        print("\n[info] encerrando...")
    finally:
        sinalizar(0); log.close(); fechar(); cv2.destroyAllWindows()
        print(f"[info] log salvo em {arq_log}")


if __name__ == "__main__":
    main()
