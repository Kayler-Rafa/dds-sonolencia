#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — foto de evidência com a detecção desenhada

Tira foto(s) pela câmera NoIR, roda o mesmo Face Mesh do ear_live.py e desenha
os 12 pontos do EAR, o valor do EAR e a data/hora. Salva em ../evidencias/fotos/.

    python foto_evidencia.py                       # 1 foto
    python foto_evidencia.py --n 5 --intervalo 2   # 5 fotos, uma a cada 2 s
    python foto_evidencia.py --rotulo olho_fechado # entra no nome do arquivo
    python foto_evidencia.py --teste               # não salva nada; só diz se achou rosto
"""

import argparse, os, sys, time

import cv2
import mediapipe as mp

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import dds_core as C  # noqa: E402

DIR_FOTOS = os.path.join(RAIZ, "evidencias", "fotos")
LARGURA, ALTURA = 640, 480


def abrir_camera():
    from picamera2 import Picamera2
    try:
        tuning = Picamera2.load_tuning_file("ov5647_noir.json")
    except Exception:
        tuning = None
    cam = Picamera2(tuning=tuning)
    cam.configure(cam.create_still_configuration(main={"size": (LARGURA, ALTURA), "format": "RGB888"}))
    cam.start(); time.sleep(1.5)   # tempo para a exposição automática assentar
    return cam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--intervalo", type=float, default=2.0)
    ap.add_argument("--rotulo", default="")
    ap.add_argument("--teste", action="store_true", help="não salva imagem")
    args = ap.parse_args()

    limiar = None
    arq_calib = os.path.join(RAIZ, "src", "calibracao.txt")
    if os.path.exists(arq_calib):
        limiar = float(open(arq_calib).read().strip())

    cam = abrir_camera()
    malha = mp.solutions.face_mesh.FaceMesh(
        static_image_mode=True, max_num_faces=1, refine_landmarks=False,
        min_detection_confidence=0.5)
    os.makedirs(DIR_FOTOS, exist_ok=True)

    try:
        for i in range(args.n):
            frame = cam.capture_array()          # ordem BGR, como no ear_live.py
            h, w = frame.shape[:2]
            res = malha.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            carimbo = time.strftime("%Y-%m-%d %H:%M:%S")

            if res.multi_face_landmarks:
                lms = res.multi_face_landmarks[0].landmark
                ear_v = C.ear_medio(lms, w, h)
                fechado = limiar is not None and ear_v < limiar
                cor = (60, 60, 240) if fechado else (90, 190, 90)
                for idx in C.OLHO_ESQ + C.OLHO_DIR:
                    p = (int(lms[idx].x * w), int(lms[idx].y * h))
                    cv2.circle(frame, p, 3, (255, 255, 255), -1)
                    cv2.circle(frame, p, 3, cor, 1)
                txt = f"EAR {ear_v:.3f}"
                if limiar is not None:
                    txt += f"  limiar {limiar:.3f}  {'FECHADO' if fechado else 'ABERTO'}"
                print(f"[ok] foto {i + 1}/{args.n}: rosto detectado, {txt}")
            else:
                cor, txt = (0, 190, 240), "sem rosto"
                print(f"[aviso] foto {i + 1}/{args.n}: sem rosto")

            # texto só em ASCII (fonte do OpenCV)
            cv2.rectangle(frame, (0, 0), (w, 52), (25, 25, 25), -1)
            cv2.putText(frame, txt, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, cor, 2)
            cv2.putText(frame, f"DDS-01  Pi 3B + NoIR  {carimbo}", (10, 44),
                        cv2.FONT_HERSHEY_SIMPLEX, .45, (200, 200, 200), 1)

            if not args.teste:
                nome = time.strftime("%Y-%m-%d_%H%M%S")
                if args.rotulo:
                    nome += "_" + args.rotulo
                if args.n > 1:
                    nome += f"_{i + 1:02d}"
                caminho = os.path.join(DIR_FOTOS, nome + ".png")
                cv2.imwrite(caminho, frame)
                print(f"    salvo em {caminho}")
            if i < args.n - 1:
                time.sleep(args.intervalo)
    finally:
        cam.stop()


if __name__ == "__main__":
    main()
