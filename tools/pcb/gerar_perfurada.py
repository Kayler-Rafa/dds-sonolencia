# DDS-01 — mapas de montagem em placa perfurada (ilhada, DUPLA FACE, 5 x 7 cm = 24 x 18 furos).
# Duas variantes, cada uma vista de CIMA (componentes) e de BAIXO (solda, espelhada):
#   com_trilhas : uma trilha de +5V (linha 3) e uma de GND (linha 16), em fio nu por baixo
#   sem_trilhas : sem barras; 5V e GND ponto a ponto com fio encapado
# Gera perfurada_<variante>_<cima|baixo>.svg e perfurada_<variante>.md.   python gerar_perfurada.py
# Furo = (coluna, linha), coluna 1 à esquerda e linha 1 em cima NA VISTA DE CIMA.
import os
DIR = os.path.dirname(os.path.abspath(__file__))
COLS, ROWS, P, MX, MY = 24, 18, 30, 70, 110

def pino(n):                                  # pino físico do Pi -> furo (pares na linha 1, ímpares na 2)
    return ((n + 1) // 2 + 1, 2 if n % 2 else 1)

PECAS = [  # (ref, texto, [(furo, rótulo)], cor)
    ("J2", "ventoinha", [((3, 4), "+"), ((4, 4), "-")], "#555"),
    ("R1", "330", [((5, 4), ""), ((5, 7), "")], "#c9a063"), ("D1", "verde", [((5, 9), "+"), ((5, 10), "-")], "#3fae49"),
    ("R2", "330", [((8, 4), ""), ((8, 7), "")], "#c9a063"), ("D2", "amarelo", [((8, 9), "+"), ((8, 10), "-")], "#e6c300"),
    ("R3", "330", [((11, 4), ""), ((11, 7), "")], "#c9a063"), ("D3", "vermelho", [((11, 9), "+"), ((11, 10), "-")], "#e53935"),
    ("R4", "1k", [((18, 4), ""), ((18, 7), "")], "#c9a063"),
    ("Q1", "BC338", [((17, 9), "C"), ((18, 9), "B"), ((19, 9), "E")], "#333"),
    ("BZ1", "buzzer", [((14, 12), "+"), ((17, 12), "-")], "#222"),
    ("D4", "1N4148", [((14, 15), "K"), ((17, 15), "A")], "#d9822b"),
    ("SW1", "botão", [((21, 8), "a"), ((21, 11), "a"), ((23, 8), "b"), ((23, 11), "b")], "#1e66d0"),
]
# ligações retas por baixo, iguais nas duas variantes (fio nu / perna dobrada): (de, até, cor, o que é)
NUS_BASE = [((5, 7), (5, 9), "#7d7d7d", "R1 -> + do LED verde"), ((8, 7), (8, 9), "#7d7d7d", "R2 -> + do LED amarelo"),
            ((11, 7), (11, 9), "#7d7d7d", "R3 -> + do LED vermelho"), ((18, 7), (18, 9), "#7d7d7d", "R4 -> base (B) do Q1"),
            ((17, 9), (17, 15), "#7d7d7d", "coletor (C) -> - do buzzer -> A do D4"),
            ((14, 12), (14, 15), "#c0392b", "+ do buzzer -> K (faixa) do D4")]
SINAIS = [(pino(15), (5, 4), "#2e9e3f", "pino 15 (GPIO22) -> R1 (LED verde)", "cima"),
          (pino(16), (8, 4), "#d4b000", "pino 16 (GPIO23) -> R2 (LED amarelo)", "cima"),
          (pino(18), (11, 4), "#e53935", "pino 18 (GPIO24) -> R3 (LED vermelho)", "cima"),
          (pino(33), (18, 4), "#1e66d0", "pino 33 (GPIO13) -> R4 (buzzer)", "cima"),
          (pino(13), (21, 8), "#8e44ad", "pino 13 (GPIO27) -> botão (lado a)", "cima")]
VARIANTES = {
    "com_trilhas": dict(
        titulo="COM trilhas de + e -",
        nus=NUS_BASE + [((2, 3), (14, 3), "#c0392b", "TRILHA DE +5V (linha 3)"), ((3, 3), (3, 4), "#c0392b", "trilha + -> ventoinha +"),
                        ((14, 3), (14, 12), "#c0392b", "trilha + -> + do buzzer"),
                        ((4, 16), (23, 16), "#222", "TRILHA DE GND (linha 16)"), ((4, 4), (4, 16), "#222", "ventoinha - -> trilha -"),
                        ((5, 10), (5, 16), "#222", "- do LED verde -> trilha -"), ((8, 10), (8, 16), "#222", "- do LED amarelo -> trilha -"),
                        ((11, 10), (11, 16), "#222", "- do LED vermelho -> trilha -"), ((19, 9), (19, 16), "#222", "emissor (E) -> trilha -"),
                        ((23, 11), (23, 16), "#222", "botão (lado b) -> trilha -")],
        fios=SINAIS + [(pino(2), (2, 3), "#ff8c00", "pino 2 (5V) -> trilha +", "cima"),
                       (pino(34), (20, 16), "#111", "pino 34 (GND) -> trilha -", "cima")],
        usados={2, 13, 15, 16, 18, 33, 34}),
    "sem_trilhas": dict(
        titulo="SEM trilhas (ponto a ponto)",
        nus=NUS_BASE,
        fios=SINAIS + [(pino(2), (14, 12), "#ff8c00", "pino 2 (5V) -> + do buzzer", "cima"),
                       (pino(4), (3, 4), "#d40000", "pino 4 (5V) -> ventoinha +", "cima"),
                       (pino(6), (4, 4), "#111", "pino 6 (GND) -> ventoinha -", "cima"),
                       (pino(34), (19, 9), "#111", "pino 34 (GND) -> emissor (E)", "cima"),
                       ((19, 9), (23, 11), "#111", "GND: emissor -> botão (lado b)", "baixo"),
                       ((19, 9), (11, 10), "#111", "GND: emissor -> - do LED vermelho", "baixo"),
                       ((11, 10), (8, 10), "#111", "GND: - vermelho -> - amarelo", "baixo"),
                       ((8, 10), (5, 10), "#111", "GND: - amarelo -> - verde", "baixo")],
        usados={2, 4, 6, 13, 15, 16, 18, 33, 34}),
}

def desenhar(nome, v, lado):
    esp = lado == "baixo"
    def xy(f):
        c = COLS + 1 - f[0] if esp else f[0]
        return MX + (c - 1) * P, MY + (f[1] - 1) * P
    o = []
    W, H = MX * 2 + (COLS - 1) * P, MY + (ROWS - 1) * P + 150
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif">')
    o.append(f'<rect width="{W}" height="{H}" fill="#fff"/>')
    vista = "vista por BAIXO (lado da solda, espelhada)" if esp else "vista de CIMA (lado dos componentes)"
    o.append(f'<text x="{MX-40}" y="34" font-size="16" font-weight="bold">DDS-01 — placa perfurada 24 x 18 — {v["titulo"]} — {vista}</text>')
    sub = ("Como você vê a placa virada para soldar: a coluna 1 fica à DIREITA. Conector fêmea deste lado (linhas 1-2)."
           if esp else "Conector fêmea 2x20 por BAIXO nas linhas 1-2 (colunas 2 a 21); pino 1 do Pi = furo (2, 2).")
    o.append(f'<text x="{MX-40}" y="58" font-size="14" fill="#555">{sub}</text>')
    o.append(f'<rect x="{MX-22}" y="{MY-22}" width="{(COLS-1)*P+44}" height="{(ROWS-1)*P+44}" rx="10" fill="{"#d9cfa8" if esp else "#e9dfc0"}" stroke="#8a7a4a" stroke-width="2"/>')
    xa, ya = xy((2, 1)); xb, yb = xy((21, 2))
    o.append(f'<rect x="{min(xa,xb)-13}" y="{ya-13}" width="{abs(xb-xa)+26}" height="{yb-ya+26}" fill="{"#3a3a3a" if esp else "#cfcfcf"}" opacity="{0.55 if esp else 1}" stroke="#444" stroke-width="1.5"/>')
    o.append(f'<text x="{MX+(COLS-1)*P/2}" y="{xy((1,18))[1]-8}" font-size="13" text-anchor="middle" fill="#7a2a2a">linhas 17-18: livres — serrar aqui se o flat da câmera encostar</text>')
    for c in range(1, COLS + 1):
        o.append(f'<text x="{xy((c,1))[0]}" y="{MY-30}" font-size="11" text-anchor="middle" fill="#666">{c}</text>')
        for r in range(1, ROWS + 1):
            x, y = xy((c, r)); o.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="#fff" stroke="#b09a55"/>')
    for r in range(1, ROWS + 1):
        o.append(f'<text x="{MX-34}" y="{xy((1,r))[1]+4}" font-size="11" text-anchor="end" fill="#666">{r}</text>')
    # ligações retas por baixo: fortes na vista de baixo, apagadas na de cima
    for a, b, cor, _ in v["nus"]:
        (x1, y1), (x2, y2) = xy(a), xy(b)
        o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{cor}" stroke-width="{8 if esp else 7}" stroke-linecap="round" opacity="{0.9 if esp else 0.45}"/>')
    for n in v["usados"]:
        x, y = xy(pino(n))
        o.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#111"/><text x="{x}" y="{y+3.5}" font-size="9" text-anchor="middle" fill="#fff" font-weight="bold">{n}</text>')
    for ref, txt, pernas, cor in PECAS:
        pts = [xy(f) for f, _ in pernas]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        op = 0.12 if esp else 0.4                      # de baixo o corpo da peça aparece só como sombra
        if ref == "BZ1":
            o.append(f'<circle cx="{cx}" cy="{cy}" r="{2.36*P}" fill="{cor}" opacity="{op*0.7}" stroke="{cor}"/>')
        elif ref == "SW1":
            o.append(f'<rect x="{min(xs)-8}" y="{min(ys)-8}" width="{max(xs)-min(xs)+16}" height="{max(ys)-min(ys)+16}" rx="5" fill="{cor}" opacity="{op*0.6}" stroke="{cor}"/>')
        elif ref == "Q1":
            o.append(f'<path d="M{min(xs)-12},{cy+11} h{max(xs)-min(xs)+24} v-8 a{(max(xs)-min(xs))/2+12},22 0 0 0 -{max(xs)-min(xs)+24},0 z" fill="{cor}" opacity="{op}" stroke="{cor}"/>')
            if not esp:
                o.append(f'<text x="{cx}" y="{cy+25}" font-size="10" text-anchor="middle" fill="#333">lado reto p/ baixo</text>')
        elif not any(a == pernas[0][0] and b == pernas[-1][0] for a, b, *_ in v["nus"]):
            o.append(f'<line x1="{xs[0]}" y1="{ys[0]}" x2="{xs[-1]}" y2="{ys[-1]}" stroke="{cor}" stroke-width="13" stroke-linecap="round" opacity="{op}"/>')
        for (x, y), (_, rot) in zip(pts, pernas):
            o.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="{cor}" stroke="#000"/>')
            if rot:
                o.append(f'<text x="{x+9}" y="{y-7}" font-size="12" font-weight="bold">{rot}</text>')
        if ref in ("BZ1", "D4", "J2", "SW1"):
            lx, anc = cx, "middle"
            ly = cy + 26 if ref == "BZ1" else (max(ys) + 26 if ref == "SW1" else min(ys) - 14)
        else:
            lx, ly, anc = max(xs) + 14, (cy - 8 if ref == "Q1" else cy + 4), "start"
        o.append(f'<text x="{lx}" y="{ly}" font-size="12" text-anchor="{anc}"><tspan font-weight="bold">{ref}</tspan> {txt}</text>')
    # fios encapados: cheios no lado em que ficam, tracejados e fracos no outro
    for i, (a, b, cor, _, onde) in enumerate(v["fios"]):
        (x1, y1), (x2, y2) = xy(a), xy(b)
        aqui = onde == lado
        estilo = f'stroke="{cor}" stroke-width="{2.8 if aqui else 1.6}" fill="none" opacity="{1 if aqui else 0.45}"' + ("" if aqui else ' stroke-dasharray="5 4"')
        if onde == "cima" and abs(x1 - x2) > 1:        # sai do conector, corre na horizontal logo abaixo dele e desce
            ym = MY + 2 * P + 12 + (i % 4) * 4
            o.append(f'<path d="M{x1},{y1} L{x1},{ym} L{x2},{ym} L{x2},{y2}" {estilo}/>')
        else:
            o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {estilo}/>')
        o.append(f'<circle cx="{x2}" cy="{y2}" r="3" fill="{cor}" opacity="{1 if aqui else 0.5}"/>')
    yl = MY + (ROWS - 1) * P + 50
    o.append(f'<line x1="{MX}" y1="{yl}" x2="{MX+40}" y2="{yl}" stroke="#7d7d7d" stroke-width="7" stroke-linecap="round"/><text x="{MX+50}" y="{yl+5}" font-size="13">reta grossa: ligação por BAIXO com fio nu ou perna dobrada (vermelho = +5V, preto = GND, cinza = sinal)</text>')
    o.append(f'<line x1="{MX}" y1="{yl+24}" x2="{MX+40}" y2="{yl+24}" stroke="#1e66d0" stroke-width="2.8"/><text x="{MX+50}" y="{yl+29}" font-size="13">linha fina cheia: fio ENCAPADO deste lado; tracejada: fio encapado do OUTRO lado</text>')
    o.append(f'<text x="{MX}" y="{yl+54}" font-size="13" fill="#7a2a2a">Bolinha preta com número = pino do Pi usado. Fios encapados podem se cruzar; as retas grossas não se tocam fora das junções.</text>')
    o.append("</svg>")
    open(os.path.join(DIR, f"perfurada_{nome}_{lado}.svg"), "w", encoding="utf-8").write("\n".join(o))

def conferir(nome, v):
    """Furos sem dupla ocupação; retas nuas só tocam furos da MESMA rede (união por ligação)."""
    ocup = {}
    for ref, _, pernas, _ in PECAS:
        for f, _ in pernas:
            assert f not in ocup, (ref, f); ocup[f] = ref
    for n in range(1, 41):
        assert pino(n) not in ocup; ocup[pino(n)] = f"J1.{n}"
    pai = {}
    def raiz(x):
        pai.setdefault(x, x)
        while pai[x] != x: x = pai[x]
        return x
    caminhos = []
    for a, b, *_ in v["nus"]:
        assert a[0] == b[0] or a[1] == b[1], ("reta torta", a, b)
        cam = [(c, r) for c in range(min(a[0], b[0]), max(a[0], b[0]) + 1) for r in range(min(a[1], b[1]), max(a[1], b[1]) + 1)]
        caminhos.append(cam)
        for f in cam: pai[raiz(f)] = raiz(cam[0])
    for a, b, *_ in v["fios"]: pai[raiz(a)] = raiz(b)
    for s in ("SW1",):                                    # pernas do mesmo lado do botão são ligadas por dentro
        pai[raiz((21, 8))] = raiz((21, 11)); pai[raiz((23, 8))] = raiz((23, 11))
    lig = lambda a, b: raiz(a) == raiz(b)
    R = {ref: [f for f, _ in pernas] for ref, _, pernas, _ in PECAS}
    testes = [("5V no + do buzzer e no K do D4", lig(pino(2), (14, 12)) and lig(pino(2), (14, 15))),
              ("ventoinha: + no 5V, - no GND", lig(R["J2"][0], pino(2)) or lig(R["J2"][0], pino(4))),
              ("ventoinha - no GND", lig(R["J2"][1], pino(34)) or lig(R["J2"][1], pino(6))),
              ("LEDs: pino -> R -> +LED; -LED no GND", all(lig(pino(p), R[r][0]) and lig(R[r][1], R[d][0]) and lig(R[d][1], pino(34))
                                                        for p, r, d in ((15, "R1", "D1"), (16, "R2", "D2"), (18, "R3", "D3")))),
              ("buzzer: pino 33 -> R4 -> B; C -> buzzer - e A do D4; E no GND",
               lig(pino(33), (18, 4)) and lig((18, 7), (18, 9)) and lig((17, 9), (17, 12)) and lig((17, 9), (17, 15)) and lig((19, 9), pino(34))),
              ("botão: pino 13 no lado a; lado b no GND", lig(pino(13), (21, 8)) and lig((23, 11), pino(34))),
              ("5V e GND separados", not lig(pino(2), pino(34))),
              ("sinais separados entre si e de 5V/GND",
               len({raiz(x) for x in (pino(13), pino(15), pino(16), pino(18), pino(33), (17, 9), (18, 9), (5, 9), (8, 9), (11, 9), pino(2), pino(34))}) == 12)]
    for t, ok in testes:
        print(f"  {'OK   ' if ok else 'FALHA'} {t}")
        assert ok, (nome, t)

for nome, v in VARIANTES.items():
    print(nome); conferir(nome, v)
    for lado in ("cima", "baixo"):
        desenhar(nome, v, lado)
    md = [f"# DDS-01 — placa perfurada dupla face 24 × 18 — {v['titulo']}", "",
          f"Mapas: `perfurada_{nome}_cima.svg` e `perfurada_{nome}_baixo.svg`. Furo = (coluna, linha) na vista de cima.", "",
          "## 1. Peças e furos", "", "| Peça | Furos |", "|---|---|",
          "| J1 fêmea 2×20 (por baixo) | linhas 1–2, colunas 2 a 21; pino 1 do Pi em (2, 2), pino 2 em (2, 1) |"]
    md += [f"| {ref} {txt} | " + ", ".join(f"{rot + ' ' if rot else ''}({f[0]}, {f[1]})" for f, rot in pernas) + " |" for ref, txt, pernas, _ in PECAS]
    md += ["", "## 2. Ligações retas por baixo (fio nu ou perna dobrada)", "", "| De | Até | O que é |", "|---|---|---|"]
    md += [f"| ({a[0]}, {a[1]}) | ({b[0]}, {b[1]}) | {d} |" for a, b, _, d in v["nus"]]
    md += ["", "## 3. Fios encapados", "", "| De | Até | Lado | O que é |", "|---|---|---|---|"]
    md += [f"| ({a[0]}, {a[1]}) | ({b[0]}, {b[1]}) | {onde} | {d} |" for a, b, _, d, onde in v["fios"]]
    open(os.path.join(DIR, f"perfurada_{nome}.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print("ok: 4 mapas e 2 listas gerados")
