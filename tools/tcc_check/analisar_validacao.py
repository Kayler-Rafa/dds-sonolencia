#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DDS-01 — métricas de validação (S1, S4, S5, S5b, S7) a partir do CSV do detector + marcações.

Entrada de cada sessão:
  - CSV por quadro do coleta_validacao.py (<S>_<data>_quadros.csv), ou o CSV de 0,5 s do
    ear_live.py (resolução pior: avisado no relatório);
  - arquivo de marcações (<S>_<data>_marcas.csv: t,evento,origem,nota com eventos fecha/abre).
    Se não houver, a sessão é tratada como "olho aberto o tempo todo" (S1/S4).

    python analisar_validacao.py ~/rasp/logs/validacao/            # todas as sessões da pasta
    python analisar_validacao.py S5_..._quadros.csv --atraso-reacao 0.3
    python analisar_validacao.py ../../logs/2026-11-30_101500.csv --sessao S4 --limiar 0.209

Definições (as mesmas no relatório):
  Por quadro — positivo = olho fechado. Referência: fechado entre (fecha + margem) e
  (abre − margem); aberto fora de [fecha − margem, abre + margem]; os quadros na margem
  (transição) e os sem rosto ficam fora da matriz. Predição: EAR < limiar (a coluna
  `fechado`, ou recalculada com --limiar).
  Por evento — um fechamento "chegou ao nível 3" se houver nível 3 em [fecha, abre + tolerância];
  latência = 1º quadro com nível 3 − fecha. Entrada em N3 = transição de nível < 3 para 3.
  Alerta verdadeiro = entrada em N3 dentro de [fecha, abre + tolerância] de um fechamento de
  duração ≥ 1,2 s; as demais entradas em N3 são falsos alertas.
  Proporção de falsos alertas = FP / (VP + FP), dada por quadro e por alerta (N3).
"""

import argparse, csv, glob, os, statistics, sys

NOMES = ["N0", "N1", "N2", "N3"]
MICROSSONO_S = 1.2


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def ler_quadros(caminho, limiar):
    q = []
    for r in csv.DictReader(open(caminho, newline="", encoding="utf-8")):
        t = num(r.get("timestamp"))
        if t is None:
            continue
        ear = num(r.get("ear"))
        face = (r.get("face") or ("1" if ear is not None else "0")).strip() == "1" and ear is not None
        if limiar is not None and ear is not None:
            fech = ear < limiar
        elif (r.get("fechado") or "").strip() in ("0", "1"):
            fech = r["fechado"].strip() == "1"
        else:
            fech = None
        q.append({"t": t, "ear": ear, "face": face, "fechado": fech,
                  "nivel": int(num(r.get("nivel")) or 0), "lat": num(r.get("lat_ms")), "fps": num(r.get("fps"))})
    return q


def ler_marcas(caminho, atraso):
    if not caminho or not os.path.exists(caminho):
        return [], []
    fech, olhar, aberto = [], [], None
    for r in csv.DictReader(open(caminho, newline="", encoding="utf-8")):
        t, ev = float(r["t"]) + atraso, r["evento"].strip()
        if ev == "fecha":
            aberto = t
        elif ev == "abre" and aberto is not None:
            fech.append((aberto, t)); aberto = None
        elif ev == "olhar":
            olhar.append(t)
    return fech, olhar


def analisar(q, fech, sessao, margem, tol, piscada_max=0.4):
    r = {"sessao": sessao, "quadros": len(q), "dur_s": q[-1]["t"] - q[0]["t"]}
    dts = [b["t"] - a["t"] for a, b in zip(q, q[1:])]
    r["periodo_mediano_s"] = statistics.median(dts) if dts else None
    r["sem_rosto"] = sum(not x["face"] for x in q)

    # ---- matriz por quadro
    vp = fn = fp = vn = trans = 0
    fora = []                                   # quadros de referência "aberto" (para achar piscadas)
    for x in q:
        if not x["face"] or x["fechado"] is None:
            continue
        dentro = any(a + margem <= x["t"] <= b - margem for a, b in fech)
        perto = any(a - margem <= x["t"] <= b + margem for a, b in fech)
        if not dentro and perto:
            trans += 1; continue
        if dentro:
            vp += x["fechado"]; fn += not x["fechado"]
        else:
            fp += x["fechado"]; vn += not x["fechado"]
            fora.append(x)
    r.update(vp=vp, fn=fn, fp=fp, vn=vn, transicao=trans)

    # piscadas espontâneas: sequências de quadros "fechado" fora das marcas com duração <= piscada_max.
    # São fechamentos reais (o EAR acertou), só não estão no roteiro; saem da matriz "sem piscadas".
    per = r["periodo_mediano_s"] or 0.0
    fp_pisc, n_pisc, run = 0, 0, []
    for x in fora + [None]:
        if x is not None and x["fechado"] and (not run or x["t"] - run[-1]["t"] <= 2.5 * per):
            run.append(x); continue
        if run and (run[-1]["t"] - run[0]["t"] + per) <= piscada_max:
            fp_pisc += len(run); n_pisc += 1
        run = [x] if (x is not None and x["fechado"]) else []
    r.update(fp_piscadas=fp_pisc, n_piscadas=n_pisc)

    # ---- tempo em cada nível e entradas em N3
    tempo = [0.0] * 4
    for a, b in zip(q, q[1:]):
        tempo[a["nivel"]] += b["t"] - a["t"]
    r["tempo_nivel_s"] = tempo
    entradas = {n: [q[i]["t"] for i in range(1, len(q)) if q[i]["nivel"] >= n > q[i - 1]["nivel"]] for n in (1, 2, 3)}
    r["entradas"] = {n: len(v) for n, v in entradas.items()}

    # ---- por fechamento
    eventos = []
    for k, (a, b) in enumerate(fech, 1):
        n3 = [x["t"] for x in q if a <= x["t"] <= b + tol and x["nivel"] == 3]
        ja = any(x["nivel"] == 3 for x in q if a - 0.5 <= x["t"] < a)
        eventos.append({"k": k, "ini": a, "dur": b - a, "n3": bool(n3),
                        "lat": (n3[0] - a) if n3 else None, "ja_em_n3": ja})
    r["eventos"] = eventos

    # ---- alertas N3 verdadeiros x falsos
    av = af = 0
    for t in entradas[3]:
        if any(a <= t <= b + tol and (b - a) >= MICROSSONO_S for a, b in fech):
            av += 1
        else:
            af += 1
    r["alertas_vp"], r["alertas_fp"] = av, af
    return r


def pct(a, b):
    return "—" if not b else f"{100 * a / b:.1f} %"


def relatorio(r, resolucao_baixa):
    L = [f"== {r['sessao']}  ({r['arquivo']})",
         f"   duração {r['dur_s']:.1f} s | {r['quadros']} linhas | período mediano {r['periodo_mediano_s']:.3f} s"
         + (" | [aviso] CSV de 0,5 s: latência com resolução de ~0,5 s" if resolucao_baixa else ""),
         f"   sem rosto: {r['sem_rosto']} ({pct(r['sem_rosto'], r['quadros'])}) | fechamentos marcados: {len(r['eventos'])}"]
    vp, fn, fp, vn = r["vp"], r["fn"], r["fp"], r["vn"]
    tot = vp + fn + fp + vn
    L.append(f"   por quadro: VP {vp} | FN {fn} | FP {fp} | VN {vn} | transição (fora) {r['transicao']}")
    L.append(f"   acurácia {pct(vp + vn, tot)} | sensibilidade {pct(vp, vp + fn)} | especificidade {pct(vn, vn + fp)}"
             f" | falsos/positivos FP/(VP+FP) {pct(fp, vp + fp)}")
    fp2, tot2 = fp - r["fp_piscadas"], tot - r["fp_piscadas"]
    L.append(f"   sem piscadas espontâneas ({r['n_piscadas']} piscadas, {r['fp_piscadas']} quadros fora): FP {fp2}"
             f" | acurácia {pct(vp + vn, tot2)} | especificidade {pct(vn, vn + fp2)} | FP/(VP+FP) {pct(fp2, vp + fp2)}")
    t = r["tempo_nivel_s"]; d = sum(t) or 1e-9
    L.append("   tempo em nível: " + " | ".join(f"{NOMES[i]} {t[i]:.1f} s ({100 * t[i] / d:.1f} %)" for i in range(4)))
    h = r["dur_s"] / 3600.0
    L.append(f"   entradas em N1/N2/N3: {r['entradas'][1]}/{r['entradas'][2]}/{r['entradas'][3]}"
             f" | N3 por hora: {r['entradas'][3] / h:.1f}" if h else "")
    L.append(f"   alertas N3: verdadeiros {r['alertas_vp']} | falsos {r['alertas_fp']}"
             f" | FP/(VP+FP) por alerta {pct(r['alertas_fp'], r['alertas_vp'] + r['alertas_fp'])}"
             f" | falsos N3 por hora {r['alertas_fp'] / h:.1f}" if h else "")
    if r["eventos"]:
        lat = [e["lat"] for e in r["eventos"] if e["lat"] is not None]
        L.append(f"   fechamentos que chegaram ao N3: {sum(e['n3'] for e in r['eventos'])}/{len(r['eventos'])}"
                 + (f" | latência média {statistics.mean(lat):.2f} s (mín {min(lat):.2f}, máx {max(lat):.2f})" if lat else ""))
        for e in r["eventos"]:
            L.append(f"      #{e['k']:>2} dur {e['dur']:.2f} s -> {'N3' if e['n3'] else '--'}"
                     + (f" em {e['lat']:.2f} s" if e["lat"] is not None else "")
                     + (" [já estava em N3]" if e["ja_em_n3"] else ""))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entradas", nargs="+", help="CSVs de quadros (ou do ear_live) ou pastas")
    ap.add_argument("--marcas", help="arquivo de marcações (padrão: <base>_marcas.csv)")
    ap.add_argument("--sessao", help="nome da sessão (padrão: prefixo do arquivo)")
    ap.add_argument("--limiar", type=float, help="recalcula fechado = EAR < limiar")
    ap.add_argument("--margem", type=float, default=0.2, help="s ignorados em torno de cada marca (padrão 0,2)")
    ap.add_argument("--tolerancia", type=float, default=1.0, help="s depois do 'abre' em que N3 ainda conta (padrão 1,0)")
    ap.add_argument("--atraso-reacao", type=float, default=0.0,
                    help="s somados às marcas (tempo de reação ao bipe no modo guiado; ex. 0,3)")
    ap.add_argument("--piscada-max", type=float, default=0.4,
                    help="fechamentos fora das marcas com até N s contam como piscada espontânea (padrão 0,4)")
    ap.add_argument("--saida", help="grava o relatório neste arquivo")
    args = ap.parse_args()

    arqs = []
    for e in args.entradas:
        arqs += sorted(glob.glob(os.path.join(e, "*_quadros.csv"))) if os.path.isdir(e) else [e]
    if not arqs:
        sys.exit("[erro] nenhum CSV")

    out, soma = [], {"vp": 0, "fn": 0, "fp": 0, "vn": 0, "av": 0, "af": 0, "fpp": 0}
    for arq in arqs:
        nome = os.path.basename(arq)
        marcas = args.marcas or (arq.replace("_quadros.csv", "_marcas.csv") if arq.endswith("_quadros.csv") else None)
        sessao = args.sessao or nome.split("_")[0]
        q = ler_quadros(arq, args.limiar)
        if len(q) < 2:
            print(f"[aviso] {nome}: poucas linhas"); continue
        fech, _ = ler_marcas(marcas, args.atraso_reacao)
        r = analisar(q, fech, sessao, args.margem, args.tolerancia, args.piscada_max)
        r["arquivo"] = nome
        baixa = r["periodo_mediano_s"] and r["periodo_mediano_s"] > 0.3
        out.append(relatorio(r, baixa))
        for k in ("vp", "fn", "fp", "vn"):
            soma[k] += r[k]
        soma["av"] += r["alertas_vp"]; soma["af"] += r["alertas_fp"]; soma["fpp"] += r["fp_piscadas"]

    vp, fn, fp, vn = soma["vp"], soma["fn"], soma["fp"], soma["vn"]
    out.append(f"\n== TOTAL ({len(out)} sessões; margem {args.margem} s, tolerância {args.tolerancia} s, "
               f"atraso de reação {args.atraso_reacao} s, piscada ≤ {args.piscada_max} s)")
    out.append(f"   por quadro: VP {vp} | FN {fn} | FP {fp} | VN {vn} | acurácia {pct(vp + vn, vp + fn + fp + vn)}"
               f" | sensibilidade {pct(vp, vp + fn)} | especificidade {pct(vn, vn + fp)} | FP/(VP+FP) {pct(fp, vp + fp)}")
    fp2 = fp - soma["fpp"]
    out.append(f"   sem piscadas espontâneas: FP {fp2} | acurácia {pct(vp + vn, vp + fn + fp2 + vn)}"
               f" | especificidade {pct(vn, vn + fp2)} | FP/(VP+FP) {pct(fp2, vp + fp2)}")
    out.append(f"   alertas N3: verdadeiros {soma['av']} | falsos {soma['af']} | FP/(VP+FP) {pct(soma['af'], soma['av'] + soma['af'])}")
    txt = "\n".join(out)
    print(txt)
    if args.saida:
        open(args.saida, "w", encoding="utf-8").write(txt + "\n")
        print(f"[ok] {args.saida}")


if __name__ == "__main__":
    main()
