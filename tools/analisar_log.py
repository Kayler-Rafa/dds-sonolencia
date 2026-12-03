#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — análise dos logs de sessão (tarefa C11)

Lê os CSVs gravados pelo ear_live.py (../logs/AAAA-MM-DD_HHMMSS.csv) e gera, por sessão:
  - resumo em texto: duração, fps médio/p5, latência, % com rosto, tempo em cada nível,
    temperatura máx., estatísticas do EAR;
  - gráfico EAR e PERCLOS x tempo, com o nível de alerta ao fundo.

    python analisar_log.py ../logs/2026-10-12_101500.csv
    python analisar_log.py ../logs/                       # todas as sessões da pasta
    python analisar_log.py sessao.csv --limiar 0.187 --ignorar-inicio 5

Aceita também o formato antigo (sem as colunas temp_cpu e face).
"""

import argparse, csv, glob, math, os, statistics, sys

NOMES = ["VIGILANCIA", "NIVEL 1", "NIVEL 2", "NIVEL 3"]
CORES_NIVEL = ["#5aa05a", "#e0b000", "#e07a00", "#d03030"]
DIR_EVID = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidencias", "analises")


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def ler(caminho):
    linhas = []
    with open(caminho, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = _num(r.get("timestamp"))
            if t is None:
                continue
            ear = _num(r.get("ear"))
            face = r.get("face")
            linhas.append({
                "t": t,
                "ear": ear,
                "perclos": _num(r.get("perclos")),
                "nivel": int(_num(r.get("nivel")) or 0),
                "fps": _num(r.get("fps")),
                "temp": _num(r.get("temp_cpu")),
                # formato antigo só gravava linhas com rosto
                "face": (ear is not None) if face in (None, "") else face.strip() == "1",
            })
    return linhas


def percentil(v, p):
    if not v:
        return None
    v = sorted(v)
    k = (len(v) - 1) * p / 100.0
    a, b = math.floor(k), math.ceil(k)
    return v[a] + (v[b] - v[a]) * (k - a)


def resumir(linhas, ignorar_inicio):
    t0 = linhas[0]["t"]
    dur = linhas[-1]["t"] - t0
    uteis = [l for l in linhas if l["t"] - t0 >= ignorar_inicio] or linhas
    fps = [l["fps"] for l in uteis if l["fps"]]
    lat = [1000.0 / f for f in fps if f > 0]
    ear = [l["ear"] for l in linhas if l["ear"] is not None]
    temps = [l["temp"] for l in linhas if l["temp"] is not None]

    # tempo em cada nível: cada intervalo conta para o nível da linha anterior
    tempo_nivel = [0.0] * 4
    for a, b in zip(linhas, linhas[1:]):
        tempo_nivel[a["nivel"]] += b["t"] - a["t"]

    return {
        "inicio": t0, "duracao_s": dur, "linhas": len(linhas),
        "intervalo_medio_s": dur / (len(linhas) - 1) if len(linhas) > 1 else None,
        "face_pct": 100.0 * sum(l["face"] for l in linhas) / len(linhas),
        "fps_medio": statistics.mean(fps) if fps else None,
        "fps_p5": percentil(fps, 5),
        "fps_min": min(fps) if fps else None,
        "lat_media_ms": statistics.mean(lat) if lat else None,
        "lat_p95_ms": percentil(lat, 95),
        "tempo_nivel_s": tempo_nivel,
        "perclos_max": max((l["perclos"] for l in linhas if l["perclos"] is not None), default=None),
        "temp_max": max(temps) if temps else None,
        "temp_media": statistics.mean(temps) if temps else None,
        "ear_mediana": statistics.median(ear) if ear else None,
        "ear_p10": percentil(ear, 10), "ear_p90": percentil(ear, 90),
        "ear_min": min(ear) if ear else None,
    }


def texto(nome, r, ignorar_inicio, limiar):
    f = lambda v, fmt: ("—" if v is None else format(v, fmt))
    dur = r["duracao_s"] or 1e-9
    out = [f"== {nome}",
           f"duração            {f(r['duracao_s'], '.1f')} s  ({r['linhas']} linhas, a cada {f(r['intervalo_medio_s'], '.2f')} s)",
           f"quadros com rosto  {f(r['face_pct'], '.1f')} %",
           f"fps (após {ignorar_inicio:.0f} s)     médio {f(r['fps_medio'], '.1f')} | p5 {f(r['fps_p5'], '.1f')} | mín {f(r['fps_min'], '.1f')}",
           f"latência           média {f(r['lat_media_ms'], '.0f')} ms | p95 {f(r['lat_p95_ms'], '.0f')} ms",
           f"temperatura CPU    média {f(r['temp_media'], '.1f')} °C | máx {f(r['temp_max'], '.1f')} °C",
           f"EAR                mediana {f(r['ear_mediana'], '.3f')} | p10 {f(r['ear_p10'], '.3f')} | p90 {f(r['ear_p90'], '.3f')} | mín {f(r['ear_min'], '.3f')}",
           f"PERCLOS máx.       {f(None if r['perclos_max'] is None else r['perclos_max'] * 100, '.1f')} %",
           "tempo em cada nível:"]
    for i, s in enumerate(r["tempo_nivel_s"]):
        out.append(f"   {NOMES[i]:<11} {s:7.1f} s  ({100 * s / dur:5.1f} %)")
    if limiar:
        out.append(f"limiar usado no gráfico: {limiar:.3f}")
    return "\n".join(out)


def grafico(linhas, caminho_png, titulo, limiar):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t0 = linhas[0]["t"]
    tt = [l["t"] - t0 for l in linhas]
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=120)

    # nível ao fundo
    for a, b in zip(linhas, linhas[1:]):
        if a["nivel"] > 0:
            ax.axvspan(a["t"] - t0, b["t"] - t0, color=CORES_NIVEL[a["nivel"]], alpha=0.18, lw=0)

    ear = [l["ear"] if l["ear"] is not None else float("nan") for l in linhas]
    ax.plot(tt, ear, color="#2a6fb0", lw=1.2, label="EAR")
    if limiar:
        ax.axhline(limiar, color="#d03030", lw=1, ls="--", label=f"limiar {limiar:.3f}")
    ax.set_xlabel("tempo (s)")
    ax.set_ylabel("EAR")
    ax.set_ylim(0, max(0.45, max((e for e in ear if e == e), default=0.45) * 1.05))

    ax2 = ax.twinx()
    ax2.plot(tt, [100 * (l["perclos"] or 0) for l in linhas], color="#555555", lw=1, alpha=0.8, label="PERCLOS (%)")
    for lim in (10, 15, 25):
        ax2.axhline(lim, color="#999999", lw=0.6, ls=":")
    ax2.set_ylabel("PERCLOS (%)")
    ax2.set_ylim(0, 100)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8, frameon=False)
    ax.set_title(titulo, fontsize=10)
    fig.tight_layout()
    fig.savefig(caminho_png)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entradas", nargs="+", help="CSVs ou pastas com CSVs")
    ap.add_argument("--limiar", type=float, help="limiar de EAR para desenhar no gráfico")
    ap.add_argument("--ignorar-inicio", type=float, default=5.0,
                    help="segundos iniciais fora do fps (média móvel ainda enchendo); padrão 5")
    ap.add_argument("--saida", default=DIR_EVID, help="pasta dos resumos e gráficos")
    ap.add_argument("--sem-grafico", action="store_true")
    args = ap.parse_args()

    arquivos = []
    for e in args.entradas:
        arquivos += sorted(glob.glob(os.path.join(e, "*.csv"))) if os.path.isdir(e) else [e]
    if not arquivos:
        sys.exit("[erro] nenhum CSV encontrado")

    os.makedirs(args.saida, exist_ok=True)
    for arq in arquivos:
        linhas = ler(arq)
        nome = os.path.splitext(os.path.basename(arq))[0]
        if len(linhas) < 2:
            print(f"[aviso] {nome}: menos de 2 linhas, ignorado")
            continue
        r = resumir(linhas, args.ignorar_inicio)
        txt = texto(nome, r, args.ignorar_inicio, args.limiar)
        print(txt + "\n")
        with open(os.path.join(args.saida, nome + "_resumo.txt"), "w", encoding="utf-8") as f:
            f.write(txt + "\n")
        if not args.sem_grafico:
            png = os.path.join(args.saida, nome + "_ear.png")
            grafico(linhas, png, f"DDS-01 — {nome}", args.limiar)
            print(f"[ok] gráfico: {png}\n")


if __name__ == "__main__":
    main()
