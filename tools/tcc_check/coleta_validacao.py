#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — coleta das sessões de validação (S1, S4, S5, S5b, S7) com marcações de referência.

Roda NO PI, com o serviço parado (sudo systemctl stop dds). Usa o MESMO dds_core.Detector e
as MESMAS funções de câmera e GPIO do src/ear_live.py (importa o ear_live; nada é alterado).
Diferença para o ear_live: grava UMA LINHA POR QUADRO (resolução de ~60 ms em vez de 0,5 s)
e um arquivo de marcações com o início/fim de cada fechamento (a referência).

    source ~/dds-venv/bin/activate
    python ~/rasp/tools/tcc_check/coleta_validacao.py S5            # guiado por bipes (padrão)
    python ~/rasp/tools/tcc_check/coleta_validacao.py S5 --manual   # Enter = fechou, Enter = abriu
    python ~/rasp/tools/tcc_check/coleta_validacao.py S5 --simular  # ensaio sem câmera (EAR sintético)

Sessões (roteiro): S1 10 min olhos abertos | S4 10 min uso normal (conversar, olhar o
retrovisor quando o script mandar) | S5 10 fechamentos de 2 s | S5b 10 piscadas longas de
0,8 s | S7 5 fechamentos de 2 s no escuro. Intervalo de 30 s entre fechamentos.

Modo guiado: 3 bipes curtos de contagem, 1 bipe = FECHE, 2 bipes = ABRA. Os bipes saem no
terminal de quem está no SSH (notebook): deixe o som ligado. A marca gravada é o instante do
bipe; o tempo de reação (~0,2–0,4 s) entra na latência medida (ver --atraso-reacao na análise).

Saída: ~/rasp/logs/validacao/<SESSAO>_<data>_{quadros.csv, marcas.csv, info.txt}
"""

import argparse, csv, os, random, subprocess, sys, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import dds_core as C  # noqa: E402

# (duração do fechamento em s, quantidade, duração total da sessão em s)
ROTEIROS = {
    "S1":  {"fechar": 0.0, "n": 0,  "dur": 600, "texto": "olhos abertos, olhando para a frente, piscar natural"},
    "S4":  {"fechar": 0.0, "n": 0,  "dur": 600, "texto": "uso normal: conversar em voz alta, olhar o retrovisor quando mandar"},
    "S5":  {"fechar": 2.0, "n": 10, "dur": None, "texto": "10 fechamentos de 2 s (microssono simulado)"},
    "S5b": {"fechar": 0.8, "n": 10, "dur": None, "texto": "10 piscadas longas de ~0,8 s (controle)"},
    "S7":  {"fechar": 2.0, "n": 5,  "dur": None, "texto": "5 fechamentos de 2 s NO ESCURO (só IR)"},
}
PRIMEIRO_S, INTERVALO_S, FOLGA_FIM_S = 20.0, 30.0, 15.0   # 1º fechamento depois do aquecimento de 10 s
OLHAR_A_CADA_S, OLHAR_DUR_S = 60.0, 1.0                    # S4: retrovisor 1x/min por ~1 s
COLUNAS = ["timestamp", "ear", "fechado", "perclos", "nivel", "face", "lat_ms", "temp_cpu"]


def cmd(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def bipe(n=1, pausa=0.18):
    for _ in range(n):
        sys.stdout.write("\a"); sys.stdout.flush(); time.sleep(pausa)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sessao", choices=list(ROTEIROS))
    ap.add_argument("--manual", action="store_true", help="marcas por Enter (operador observando)")
    ap.add_argument("--simular", action="store_true", help="sem câmera: EAR sintético (ensaio do script)")
    ap.add_argument("--duracao", type=float, help="sobrescreve a duração da sessão (s)")
    ap.add_argument("--saida", default=os.path.join(RAIZ, "logs", "validacao"))
    ap.add_argument("--obs", default="", help="observação livre para o info.txt (luz, óculos, IR...)")
    ap.add_argument("--bipe-unico", action="store_true",
                    help="sem bipes de contagem e ABRA com 1 bipe só (um bipe fecha, o seguinte abre)")
    args = ap.parse_args()

    R = ROTEIROS[args.sessao]
    dur = args.duracao or R["dur"] or (PRIMEIRO_S + (R["n"] - 1) * INTERVALO_S + R["fechar"] + FOLGA_FIM_S)

    if not args.simular and cmd("systemctl", "is-active", "dds") == "active":
        sys.exit("[erro] o dds.service está rodando (segura câmera e GPIO). Rode: sudo systemctl stop dds")

    # ------------------------------------------------------------ entrada
    if args.simular:
        E = None
        limiar = 0.209
        estado = {"fechado": False}
        rnd = random.Random(1)
        t_ini_sim = [None]

        def ler_ear():
            time.sleep(1 / 17.0)                       # ~17 quadros/s, como no Pi
            t = time.time() - t_ini_sim[0]
            if estado["fechado"] or (t % 4.0) < 0.15:  # fechamento do roteiro ou piscada normal
                return 0.10 + rnd.uniform(-0.02, 0.02)
            return 0.28 + rnd.uniform(-0.03, 0.03)
        fechar_cam = lambda: None
        sinalizar = lambda n: None
        temp_cpu = lambda: None
    else:
        import cv2
        import mediapipe as mp
        import ear_live as E                          # GPIO, câmera e sinalizar() do sistema real
        limiar = float(open(E.ARQ_CALIB).read().strip()) if os.path.exists(E.ARQ_CALIB) else 0.21
        ler, fechar_cam = E.abrir_camera()
        malha = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1, refine_landmarks=False,
            min_detection_confidence=0.5, min_tracking_confidence=0.5)
        sinalizar, temp_cpu = E.sinalizar, E.temp_cpu

        def ler_ear():
            while True:
                frame = ler()
                if frame is not None:
                    break
            h, w = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            res = malha.process(rgb)
            if res.multi_face_landmarks:
                return C.ear_medio(res.multi_face_landmarks[0].landmark, w, h)
            return None

    # ------------------------------------------------------------ arquivos
    os.makedirs(args.saida, exist_ok=True)
    base = os.path.join(args.saida, f"{args.sessao}_{time.strftime('%Y-%m-%d_%H%M%S')}")
    fq = open(base + "_quadros.csv", "w", newline="")
    wq = csv.writer(fq); wq.writerow(COLUNAS)
    fm = open(base + "_marcas.csv", "w", newline="")
    wm = csv.writer(fm); wm.writerow(["t", "evento", "origem", "nota"])
    trava = threading.Lock()

    def marcar(evento, origem, nota=""):
        with trava:
            if not fm.closed:
                wm.writerow([f"{time.time():.3f}", evento, origem, nota]); fm.flush()

    th_ini = cmd("vcgencmd", "get_throttled") or "n/d"
    print(f"== DDS-01 coleta {args.sessao}: {R['texto']}")
    print(f"[info] duração {dur:.0f} s | limiar {limiar:.4f} | marcação {'manual (Enter)' if args.manual else 'guiada (bipes)'}"
          f"{' | SIMULADO' if args.simular else ''} | {th_ini}")
    if th_ini not in ("n/d", "throttled=0x0"):
        print("[aviso] get_throttled diferente de 0x0: a medição de desempenho fica contaminada (anote)")

    fim_flag = threading.Event()

    # ------------------------------------------------------------ marcações
    def roteiro(t_ini):
        eventos = []
        for k in range(R["n"]):
            t = PRIMEIRO_S + k * INTERVALO_S
            eventos += [(t - 3, "conta", 3), (t - 2, "conta", 2), (t - 1, "conta", 1),
                        (t, "fecha", k + 1), (t + R["fechar"], "abre", k + 1)]
        if args.sessao == "S4":
            t = OLHAR_A_CADA_S / 2
            while t < dur - 5:
                eventos += [(t, "olhar", ""), (t + OLHAR_DUR_S, "fim_olhar", "")]
                t += OLHAR_A_CADA_S
        for t, ev, k in sorted(eventos, key=lambda e: e[0]):
            espera = t_ini + t - time.time()
            if espera > 0 and fim_flag.wait(espera):
                return
            if ev == "conta":
                print(f"   ... {k}", flush=True)
                if not args.bipe_unico:
                    bipe(1, 0.05)
            elif ev == "fecha":
                if args.simular:
                    threading.Timer(0.25, lambda: estado.__setitem__("fechado", True)).start()
                marcar("fecha", "roteiro", k); bipe(1)
                print(f"[{k}/{R['n']}] >>> FECHE os olhos", flush=True)
            elif ev == "abre":
                if args.simular:
                    threading.Timer(0.25, lambda: estado.__setitem__("fechado", False)).start()
                marcar("abre", "roteiro", k); bipe(1 if args.bipe_unico else 2)
                print(f"[{k}/{R['n']}] <<< ABRA", flush=True)
            elif ev == "olhar":
                marcar("olhar", "roteiro"); bipe(1)
                print(">>> olhe o RETROVISOR (~1 s) e volte", flush=True)
            elif ev == "fim_olhar":
                marcar("fim_olhar", "roteiro")

    def teclado():
        fechado = False
        for linha in sys.stdin:
            if linha.strip().lower() == "q":
                fim_flag.set(); return
            if args.manual:
                fechado = not fechado
                marcar("fecha" if fechado else "abre", "enter")
                print("   [marca] FECHOU" if fechado else "   [marca] ABRIU", flush=True)

    # ------------------------------------------------------------ laço
    det = C.Detector(limiar_ear=limiar, janela_s=60.0)
    t_ini = time.time()
    if args.simular:
        t_ini_sim[0] = t_ini
    if not args.manual:
        threading.Thread(target=roteiro, args=(t_ini,), daemon=True).start()
    threading.Thread(target=teclado, daemon=True).start()
    print("[info] rodando. 'q' + Enter encerra antes do fim." + (" Enter marca fechou/abriu." if args.manual else ""))

    ultimo = [time.time()]

    def vigia():
        while not fim_flag.wait(1.0):
            if time.time() - ultimo[0] > 10:
                # o capture_array() pode ficar bloqueado para sempre: sai como o ear_live.py
                print("\n[erro] câmera sem quadro há 10 s; encerrando (confira o flat)", flush=True)
                fim_flag.set()
                try:
                    sinalizar(0); fq.flush()
                except Exception:
                    pass
                os._exit(2)
    threading.Thread(target=vigia, daemon=True).start()

    nivel_ant, n_quadros, n_face, t_temp, tc = -1, 0, 0, 0.0, None
    try:
        while not fim_flag.is_set() and time.time() - t_ini < dur:
            t0 = time.time()
            ear_v = ler_ear()
            ultimo[0] = time.time()
            agora = time.time()
            nivel = det.atualizar(ear_v, agora)
            if nivel != nivel_ant:
                sinalizar(nivel); nivel_ant = nivel
            lat = (time.time() - t0) * 1000          # mesmo intervalo que o ear_live.py mede
            if agora - t_temp >= 0.5:
                t_temp, tc = agora, temp_cpu()
            n_quadros += 1; n_face += ear_v is not None
            wq.writerow([f"{agora:.3f}", "" if ear_v is None else f"{ear_v:.4f}",
                         "" if ear_v is None else int(ear_v < limiar), f"{det.perclos:.4f}",
                         nivel, int(ear_v is not None), f"{lat:.1f}", "" if tc is None else f"{tc:.1f}"])
            if n_quadros % 30 == 0:
                fq.flush()
                print(f"\r   t={agora - t_ini:5.0f}s  EAR {'--' if ear_v is None else f'{ear_v:.3f}'}  "
                      f"PERCLOS {det.perclos * 100:4.1f}%  {C.NOMES[nivel]:<10}", end="", flush=True)
    except KeyboardInterrupt:
        print("\n[info] interrompido")
    finally:
        fim_flag.set()
        sinalizar(0); fechar_cam(); fq.close()
        th_fim = cmd("vcgencmd", "get_throttled") or "n/d"
        with trava:
            fm.close()
        dur_real = time.time() - t_ini
        with open(base + "_info.txt", "w", encoding="utf-8") as f:
            f.write(f"sessao={args.sessao}\nroteiro={R['texto']}\ninicio={time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t_ini))}\n"
                    f"duracao_s={dur_real:.1f}\nquadros={n_quadros}\nquadros_com_rosto={n_face}\nlimiar={limiar:.4f}\n"
                    f"marcacao={'manual' if args.manual else 'roteiro'}\nsimulado={int(args.simular)}\n"
                    f"bipes={'unico (sem contagem; 1 bipe fecha, 1 bipe abre)' if args.bipe_unico else 'contagem 3-2-1; 1 fecha, 2 abre'}\n"
                    f"throttled_ini={th_ini}\nthrottled_fim={th_fim}\nobs={args.obs}\n")
        print(f"\n[ok] {n_quadros} quadros ({n_face} com rosto) em {dur_real:.0f} s | {th_fim}")
        print(f"[ok] arquivos: {base}_quadros.csv / _marcas.csv / _info.txt")


if __name__ == "__main__":
    main()
