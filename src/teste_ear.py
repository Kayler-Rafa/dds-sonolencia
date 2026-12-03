#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — banco de testes no notebook
Mesma biblioteca e mesmo algoritmo que vão rodar no Raspberry Pi 3 Model B.

Serve para você ver o comportamento do EAR e do PERCLOS antes da placa estar pronta,
e para calibrar o seu limiar pessoal.

    pip install -r requirements.txt
    python teste_ear.py

Teclas:
    c  calibrar (30 s olhando normalmente para a câmera)
    j  alternar a janela do PERCLOS entre 15 s (teste) e 60 s (norma)
    r  zerar a janela
    s  salvar um print da tela
    q  sair
"""

import argparse, collections, csv, math, os, sys, time

import cv2
import numpy as np
import mediapipe as mp

try:
    # se dds_core.py estiver na mesma pasta, usa ele (é o que roda no Raspberry Pi)
    import dds_core as C
except ModuleNotFoundError:
    # dds_core.py não foi encontrado ao lado deste arquivo: usa uma cópia embutida
    # aqui mesmo, com o MESMO código, para o teste no PC funcionar sozinho.
    import types

    C = types.ModuleType("dds_core")

    def _c_ear(landmarks, indices, largura, altura):
        p = [(landmarks[i].x * largura, landmarks[i].y * altura) for i in indices]
        horizontal = math.dist(p[0], p[3])
        if horizontal < 1e-6:
            return 0.0
        return (math.dist(p[1], p[5]) + math.dist(p[2], p[4])) / (2.0 * horizontal)

    def _c_ear_medio(landmarks, largura, altura):
        return (_c_ear(landmarks, C.OLHO_ESQ, largura, altura) +
                _c_ear(landmarks, C.OLHO_DIR, largura, altura)) / 2.0

    class _CDetector:
        """Janela deslizante de PERCLOS + máquina de estados do alerta."""

        def __init__(self, limiar_ear=0.21, janela_s=60.0):
            self.limiar_ear = limiar_ear
            self.janela_s   = janela_s
            self.hist       = collections.deque()
            self.fechado_desde = None
            self.nivel      = 0
            self.nivel_desde = 0.0
            self.perclos    = 0.0
            self.aquecido   = False

        def zerar(self):
            self.hist.clear()
            self.fechado_desde = None
            self.nivel, self.perclos, self.aquecido = 0, 0.0, False

        def atualizar(self, valor_ear, agora=None):
            agora = agora if agora is not None else time.time()

            if valor_ear is None:
                self.fechado_desde = None
                self._mudar(0, agora)
                return self.nivel

            fechado = valor_ear < self.limiar_ear
            self.hist.append((agora, fechado))
            while self.hist and agora - self.hist[0][0] > self.janela_s:
                self.hist.popleft()

            self.perclos = sum(1 for _, f in self.hist if f) / len(self.hist)

            span = agora - self.hist[0][0]
            self.aquecido = span >= min(C.AQUECIMENTO_S, self.janela_s * 0.5)

            self.fechado_desde = (self.fechado_desde or agora) if fechado else None
            longo = (self.fechado_desde is not None and
                     agora - self.fechado_desde >= C.OLHO_FECHADO_S)

            if longo:
                alvo = 3
            elif not self.aquecido:
                alvo = 0
            elif self.perclos >= C.LIMIAR_N3:
                alvo = 3
            elif self.perclos >= C.LIMIAR_N2:
                alvo = 2
            elif self.perclos >= C.LIMIAR_N1:
                alvo = 1
            else:
                alvo = 0

            self._mudar(alvo, agora)
            return self.nivel

        def _mudar(self, alvo, agora):
            if alvo > self.nivel:
                self.nivel, self.nivel_desde = alvo, agora
            elif alvo < self.nivel and agora - self.nivel_desde >= C.PERMANENCIA_S:
                self.nivel, self.nivel_desde = alvo, agora

    C.OLHO_ESQ = [362, 385, 387, 263, 373, 380]
    C.OLHO_DIR = [33, 160, 158, 133, 153, 144]
    C.LIMIAR_N1, C.LIMIAR_N2, C.LIMIAR_N3 = 0.10, 0.15, 0.25
    C.OLHO_FECHADO_S = 1.2
    C.AQUECIMENTO_S  = 10.0
    C.PERMANENCIA_S  = 3.0
    C.NOMES = ["VIGILANCIA", "NIVEL 1", "NIVEL 2", "NIVEL 3"]
    C.ear = _c_ear
    C.ear_medio = _c_ear_medio
    C.Detector = _CDetector

    print("[aviso] dds_core.py nao encontrado nesta pasta - usando copia embutida no proprio arquivo.")

OLHO_ESQ, OLHO_DIR = C.OLHO_ESQ, C.OLHO_DIR
LIMIAR_N1, LIMIAR_N2, LIMIAR_N3 = C.LIMIAR_N1, C.LIMIAR_N2, C.LIMIAR_N3
NOMES = C.NOMES

LIMIAR_EAR = 0.21             # sobrescrito pela calibração
ARQ_CALIB  = "calibracao.txt"
ARQ_LOG    = "perclos_log.csv"
INTERVALO_LOG_S = 0.5         # uma linha de log a cada 0,5 s, igual ao ear_live.py

CORES = [(90, 190, 90), (0, 190, 240), (0, 140, 255), (60, 60, 240)]  # BGR por nível

# --------------------------------------------------------------------- som
class Bipe:
    """Tom curto pelo alto-falante do notebook. Usa o sounddevice que já vem com o mediapipe."""
    def __init__(self):
        self.ok = False
        try:
            import sounddevice as sd
            self.sd = sd
            self.fs = 44100
            self.ok = True
        except Exception:
            pass
        self.proximo = 0.0

    def tocar(self, freq=2600, dur=0.18):
        agora = time.time()
        if not self.ok or agora < self.proximo:
            return
        self.proximo = agora + 0.45
        try:
            t = np.linspace(0, dur, int(self.fs * dur), endpoint=False)
            env = np.minimum(1.0, np.minimum(t / 0.01, (dur - t) / 0.02))
            onda = 0.25 * env * np.sin(2 * np.pi * freq * t)
            self.sd.play(onda.astype(np.float32), self.fs)
        except Exception:
            self.ok = False


# --------------------------------------------------------------------- HUD
def painel(img, ear_v, perclos, nivel, serie, limiar, fps, ms, janela,
           calibrando, restante, aquecido=True):
    h, w = img.shape[:2]
    cor = CORES[nivel]

    # faixa translucida no topo
    faixa = img[0:104, 0:w].copy()
    img[0:104, 0:w] = cv2.addWeighted(faixa, 0.22, np.zeros_like(faixa), 0.78, 0)

    # ---- coluna 1: EAR
    cv2.putText(img, "EAR", (14, 26), cv2.FONT_HERSHEY_SIMPLEX, .46, (165,165,165), 1)
    txt = f"{ear_v:.3f}" if ear_v is not None else "--"
    cv2.putText(img, txt, (14, 62), cv2.FONT_HERSHEY_SIMPLEX, 1.05, cor, 2)
    cv2.putText(img, f"limiar {limiar:.3f}", (14, 84), cv2.FONT_HERSHEY_SIMPLEX, .40, (150,150,150), 1)

    # ---- coluna 2: PERCLOS
    x0 = 136
    cv2.putText(img, f"PERCLOS  janela {janela:.0f}s", (x0, 26), cv2.FONT_HERSHEY_SIMPLEX, .46, (165,165,165), 1)
    if aquecido:
        cv2.putText(img, f"{perclos*100:.1f}%", (x0, 62), cv2.FONT_HERSHEY_SIMPLEX, 1.0, cor, 2)
    else:
        cv2.putText(img, "aquecendo...", (x0, 58), cv2.FONT_HERSHEY_SIMPLEX, .56, (130,170,210), 1)
    bw, bh, by = 196, 11, 74
    cv2.rectangle(img, (x0, by), (x0+bw, by+bh), (68,68,68), -1)
    if aquecido:
        cv2.rectangle(img, (x0, by), (x0+int(bw*min(perclos/0.40, 1.0)), by+bh), cor, -1)
    for lim in (LIMIAR_N1, LIMIAR_N2, LIMIAR_N3):
        xm = x0 + int(bw*lim/0.40)
        cv2.line(img, (xm, by-3), (xm, by+bh+3), (215,215,215), 1)
    cv2.putText(img, "10   15        25 %", (x0, by+24), cv2.FONT_HERSHEY_SIMPLEX, .36, (145,145,145), 1)

    # ---- coluna 3: estado + LEDs simulados
    x1 = 368
    cv2.putText(img, "ESTADO", (x1, 26), cv2.FONT_HERSHEY_SIMPLEX, .46, (165,165,165), 1)
    cv2.putText(img, NOMES[nivel], (x1, 58), cv2.FONT_HERSHEY_SIMPLEX, .70, cor, 2)
    for i, (c, on) in enumerate([((90,190,90), nivel == 0),
                                 ((0,190,240), nivel in (1,2)),
                                 ((60,60,240), nivel == 3)]):
        cx = x1 + 12 + i*30
        cv2.circle(img, (cx, 84), 8, c if on else (52,52,52), -1)
        cv2.circle(img, (cx, 84), 8, (22,22,22), 1)
    cv2.putText(img, "LEDs", (x1+104, 88), cv2.FONT_HERSHEY_SIMPLEX, .38, (145,145,145), 1)

    # ---- coluna 4: desempenho
    x2 = 528
    cv2.putText(img, "DESEMPENHO", (x2, 26), cv2.FONT_HERSHEY_SIMPLEX, .40, (165,165,165), 1)
    cv2.putText(img, f"{fps:.1f} fps", (x2, 52), cv2.FONT_HERSHEY_SIMPLEX, .54, (232,232,232), 1)
    cv2.putText(img, f"{ms:.0f} ms/quadro", (x2, 72), cv2.FONT_HERSHEY_SIMPLEX, .38, (168,168,168), 1)
    cv2.putText(img, f"~{ms*2.4:.0f} ms no Pi 3B", (x2, 90), cv2.FONT_HERSHEY_SIMPLEX, .36, (125,170,215), 1)

    # ---- grafico do EAR (canto inferior direito, acima do rodape)
    gw, gh = 232, 66
    gx, gy = w - gw - 14, h - gh - 40
    over = img[gy:gy+gh, gx:gx+gw].copy()
    img[gy:gy+gh, gx:gx+gw] = cv2.addWeighted(over, 0.22, np.zeros_like(over), 0.78, 0)
    cv2.rectangle(img, (gx, gy), (gx+gw, gy+gh), (85,85,85), 1)
    lo, hi = 0.06, 0.42
    yl = gy + gh - int((limiar-lo)/(hi-lo)*gh)
    cv2.line(img, (gx+1, yl), (gx+gw-1, yl), (0,140,255), 1)
    if len(serie) > 1:
        passo = gw/max(len(serie)-1, 1); ant = None
        for i, v in enumerate(serie):
            if v is None:
                ant = None; continue
            yy = gy + gh - int(np.clip((v-lo)/(hi-lo), 0, 1)*gh)
            xx = int(gx + i*passo)
            if ant: cv2.line(img, ant, (xx, yy), (120,220,120), 1)
            ant = (xx, yy)
    cv2.putText(img, "EAR ao longo do tempo", (gx+4, gy-7), cv2.FONT_HERSHEY_SIMPLEX, .38, (155,155,155), 1)

    # ---- rodape
    rod = img[h-30:h, 0:w].copy()
    img[h-30:h, 0:w] = cv2.addWeighted(rod, 0.22, np.zeros_like(rod), 0.78, 0)
    cv2.putText(img, "c calibrar   j janela 15s/60s   r zerar   s print   q sair",
                (14, h-11), cv2.FONT_HERSHEY_SIMPLEX, .42, (195,195,195), 1)

    if calibrando:
        cv2.rectangle(img, (0, h//2-42), (w, h//2+26), (28,28,28), -1)
        cv2.putText(img, f"CALIBRANDO - olhe para a camera   {restante:.0f}s",
                    (20, h//2-6), cv2.FONT_HERSHEY_SIMPLEX, .66, (90,220,250), 2)
        cv2.putText(img, "pisque normalmente; nao force os olhos abertos",
                    (20, h//2+16), cv2.FONT_HERSHEY_SIMPLEX, .46, (170,170,170), 1)


# -------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0, help="índice da webcam (padrão 0)")
    ap.add_argument("--video", help="arquivo de vídeo em vez da webcam")
    ap.add_argument("--sem-som", action="store_true")
    args = ap.parse_args()

    global LIMIAR_EAR
    if os.path.exists(ARQ_CALIB):
        LIMIAR_EAR = float(open(ARQ_CALIB).read().strip())
        print(f"[ok] limiar calibrado carregado: {LIMIAR_EAR:.3f}")
    else:
        print(f"[info] usando limiar padrao {LIMIAR_EAR:.3f} — tecle 'c' para calibrar no seu rosto")

    fonte = args.video if args.video else args.camera
    cap = cv2.VideoCapture(fonte)
    if not args.video:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        sys.exit("[erro] não consegui abrir a câmera. Tente --camera 1")

    malha = mp.solutions.face_mesh.FaceMesh(
        max_num_faces=1, refine_landmarks=False,
        min_detection_confidence=0.5, min_tracking_confidence=0.5)
    CONT = (list(mp.solutions.face_mesh.FACEMESH_LEFT_EYE) +
            list(mp.solutions.face_mesh.FACEMESH_RIGHT_EYE))

    bipe = Bipe()
    if not bipe.ok and not args.sem_som:
        print("[aviso] som indisponivel; o alerta sera apenas visual")

    janela   = 15.0
    det      = C.Detector(limiar_ear=LIMIAR_EAR, janela_s=janela)
    serie    = collections.deque(maxlen=160)
    lat      = collections.deque(maxlen=60)
    amostras = []
    calib_ate = 0.0
    t_log    = 0.0

    log  = open(ARQ_LOG, "a", newline="")
    wlog = csv.writer(log)
    if log.tell() == 0:
        wlog.writerow(["timestamp", "ear", "perclos", "nivel", "fps", "origem"])

    print("[info] janela do tela aberta. 'q' para sair.")
    while True:
        t0 = time.time()
        ok, frame = cap.read()
        if not ok:
            break
        if not args.video:
            frame = cv2.flip(frame, 1)          # espelha: fica natural olhando a tela
        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        res = malha.process(rgb)

        ear_v = None
        if res.multi_face_landmarks:
            lms = res.multi_face_landmarks[0].landmark
            ear_v = C.ear_medio(lms, w, h)
            if time.time() < calib_ate:
                amostras.append(ear_v)

        agora = time.time()
        nivel = det.atualizar(ear_v, agora)
        perclos = det.perclos
        serie.append(ear_v)

        if nivel >= 2 and not args.sem_som:
            bipe.tocar(2600 if nivel == 3 else 2000)

        # desenho dos olhos
        if res.multi_face_landmarks:
            lms = res.multi_face_landmarks[0].landmark
            cor = CORES[nivel]
            for a, b in CONT:
                pa = (int(lms[a].x*w), int(lms[a].y*h)); pb = (int(lms[b].x*w), int(lms[b].y*h))
                cv2.line(frame, pa, pb, cor, 1)
            for i in OLHO_ESQ + OLHO_DIR:
                cv2.circle(frame, (int(lms[i].x*w), int(lms[i].y*h)), 3, (255, 255, 255), -1)
                cv2.circle(frame, (int(lms[i].x*w), int(lms[i].y*h)), 3, cor, 1)

        lat.append((time.time() - t0) * 1000)
        ms  = sum(lat) / len(lat)
        fps = 1000.0 / ms if ms else 0.0

        calibrando = time.time() < calib_ate
        painel(frame, ear_v, perclos, nivel, list(serie), LIMIAR_EAR,
               fps, ms, janela, calibrando, calib_ate - time.time(), det.aquecido)

        # mesmo intervalo de log do ear_live.py (a contagem pelo tamanho da janela era irregular)
        if ear_v is not None and agora - t_log >= INTERVALO_LOG_S:
            t_log = agora
            wlog.writerow([f"{agora:.2f}", f"{ear_v:.4f}", f"{perclos:.4f}",
                           nivel, f"{fps:.1f}", "notebook"]); log.flush()

        cv2.imshow("DDS-01 — banco de testes", frame)
        k = cv2.waitKey(1) & 0xFF
        if k == ord("q"):
            break
        elif k == ord("c"):
            amostras = []; calib_ate = time.time() + 30
            print("[info] calibrando por 30 s...")
        elif k == ord("j"):
            janela = 60.0 if janela == 15.0 else 15.0
            det.janela_s = janela; det.zerar()
            print(f"[info] janela do PERCLOS: {janela:.0f} s")
        elif k == ord("r"):
            det.zerar(); serie.clear(); print("[info] janela zerada")
        elif k == ord("s"):
            nome = f"print_{int(time.time())}.png"
            cv2.imwrite(nome, frame); print(f"[ok] salvo em {nome}")

        if calib_ate and not calibrando and amostras:
            base = float(np.percentile(amostras, 50))
            LIMIAR_EAR = round(base * 0.75, 4)
            det.limiar_ear = LIMIAR_EAR
            open(ARQ_CALIB, "w").write(f"{LIMIAR_EAR:.4f}")
            print(f"[ok] EAR de repouso (mediana) = {base:.3f}")
            print(f"[ok] limiar = 75% disso = {LIMIAR_EAR:.3f}  (gravado em {ARQ_CALIB})")
            amostras = []; calib_ate = 0.0

    log.close(); cap.release(); cv2.destroyAllWindows()
    print("[info] encerrado. Dados em", ARQ_LOG)


if __name__ == "__main__":
    main()
