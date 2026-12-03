#!/usr/bin/env bash
# DDS-01 — recalibração do limiar (ear_live.py --calibrar, 30 s) + conferência 5 s aberto / 5 s fechado.
# Rode pelo notebook, com som ligado:
#   ssh -t <usuario>@<ip-do-pi> "bash ~/rasp/tools/tcc_check/calibrar_conferir.sh"
# Código de bipes: sempre UM bipe por evento. Calibração: bipe no fim.
#   Conferência: olhos abertos até o 1º bipe; 1º bipe FECHA, 2º ABRE, 3º = acabou.
# Usa o próprio src/ear_live.py (sem alteração). Resultado em ~/rasp/logs/conferencia/.

set -u
CAL="$HOME/rasp/src/calibracao.txt"
OUT="$HOME/rasp/logs/conferencia"
STAMP=$(date +%Y-%m-%d_%H%M%S)
MARCAS="$OUT/conferencia_${STAMP}_marcas.csv"
RESUMO="$OUT/conferencia_${STAMP}_resumo.txt"

source "$HOME/dds-venv/bin/activate" || { echo "[erro] não ativou o ~/dds-venv"; exit 1; }
cd "$HOME/rasp/src" || exit 1
mkdir -p "$OUT"
if systemctl is-active --quiet dds 2>/dev/null; then
    echo "[erro] dds.service ativo. Rode: sudo systemctl stop dds"; exit 1
fi

trap 'kill $(jobs -p) 2>/dev/null' EXIT
echo "== DDS-01 — calibração + conferência"
echo "[info] limiar atual: $(cat "$CAL" 2>/dev/null || echo 'sem arquivo')"
echo
echo "PASSO A — calibração (30 s)."
echo "   Sente na MESMA posição e luz das sessões, SEM óculos. Olhos abertos, olhando para a frente,"
echo "   piscando normalmente. Não feche os olhos de propósito."
if [ "${1:-}" = "conferir" ]; then
    echo "[info] 'conferir': pulando a calibração; usando o limiar atual."
else
    read -r -p "Enter para começar a calibração (~45 s, olhos abertos; no fim toca 1 bipe). " _
    python ear_live.py --headless --calibrar
    rc=$?
    printf '\a'                                 # bipe: calibração terminou
    [ "$rc" -ne 0 ] && { echo "[erro] calibração saiu com código $rc"; exit "$rc"; }
fi
LIMIAR=$(cat "$CAL")
echo "[info] limiar em uso agora: $LIMIAR"

echo
echo "PASSO B — conferência. Depois do Enter, olhos ABERTOS olhando para a frente (~20 s, sem bipe)."
echo "   1º bipe = FECHE (5 s) | 2º bipe = ABRA | 3º bipe (~3 s depois) = acabou."
read -r -p "Enter para começar; fique de olhos abertos até o bipe. " _
REF=$(mktemp); sleep 1
python ear_live.py --headless &
PID=$!

# espera o CSV novo do ear_live ter rosto em 3 linhas seguidas (~1,5 s)
# (o csv do Python termina as linhas em CRLF: tira o CR antes de comparar a coluna face)
tem_rosto() { [ "$(tail -n 3 "$1" | awk -F, '{ sub(/\r$/, "") } $8 == 1' | wc -l)" -eq 3 ]; }
LOG=""
for _ in $(seq 120); do
    sleep 0.5
    kill -0 "$PID" 2>/dev/null || { echo; echo "[erro] o ear_live.py terminou antes da conferência"; exit 1; }
    LOG=$(find "$HOME/rasp/logs" -maxdepth 1 -name '*.csv' -newer "$REF" | head -1)
    [ -n "$LOG" ] || continue
    tem_rosto "$LOG" && break
done
rm -f "$REF"
if [ -z "$LOG" ] || ! tem_rosto "$LOG"; then
    echo; echo "[erro] sem rosto em 60 s. Ajuste a posição e rode de novo."; kill -TERM "$PID"; wait "$PID"; exit 1
fi

echo "t,evento" > "$MARCAS"
marca() { echo "$(date +%s.%N),$1" >> "$MARCAS"; }
marca aberto; echo; echo ">>> (sem bipe) olhos ABERTOS, olhando para a frente (6 s)"; sleep 6
printf '\a'; marca fecha;  echo; echo ">>> FECHE os olhos (5 s)";                      sleep 5
printf '\a'; marca abre; echo; echo "<<< ABRA."
sleep 1
kill -TERM "$PID"; wait "$PID"
sleep 2; printf '\a'; echo "[info] acabou."   # bipe: conferência terminou
cp "$LOG" "$OUT/conferencia_${STAMP}_ear_live.csv"

python - "$LOG" "$MARCAS" "$LIMIAR" <<'EOF' | tee "$RESUMO"
import csv, sys, statistics as st
log, mar, lim = sys.argv[1], sys.argv[2], float(sys.argv[3])
m = {r["evento"]: float(r["t"]) for r in csv.DictReader(open(mar))}
rows = [(float(r["timestamp"]), float(r["ear"])) for r in csv.DictReader(open(log)) if r["ear"]]
def trecho(a, b):   # descarta o 1º segundo (tempo de reação ao bipe)
    return [e for t, e in rows if a + 1.0 <= t < b]
ab, fe = trecho(m["aberto"], m["fecha"]), trecho(m["fecha"], m["abre"])
print(f"limiar = {lim:.4f}")
for nome, v in (("aberto", ab), ("fechado", fe)):
    if v:
        print(f"{nome:8s}: mediana EAR = {st.median(v):.3f} | n = {len(v)} | min {min(v):.3f} | max {max(v):.3f}")
    else:
        print(f"{nome:8s}: sem amostras com rosto")
EOF
echo "[info] arquivos em $OUT/conferencia_${STAMP}_*"
