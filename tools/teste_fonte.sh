#!/usr/bin/env bash
# DDS-01 — teste da fonte sob carga: ear_live.py rodando e depois os 4 núcleos a 100 %.
# Amostra get_throttled, temperatura e clock a cada 2 s e salva em ../evidencias/fonte_*.csv
#   bash ~/rasp/tools/teste_fonte.sh [seg_ear_live] [seg_4_nucleos]
DUR_EAR=${1:-90}
DUR_CPU=${2:-30}
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$RAIZ/evidencias"
TS=$(date +%Y-%m-%d_%H%M%S)
CSV="$RAIZ/evidencias/fonte_$TS.csv"
echo "t_s,fase,throttled,temp_c,clock_mhz,volt_core" > "$CSV"

amostrar() {  # fase
  local t0=$1 fase=$2
  local th tc ck vc
  th=$(vcgencmd get_throttled | cut -d= -f2)
  tc=$(vcgencmd measure_temp | tr -dc '0-9.')
  ck=$(( $(vcgencmd measure_clock arm | cut -d= -f2) / 1000000 ))
  vc=$(vcgencmd measure_volts core | tr -dc '0-9.')
  echo "$(( $(date +%s) - t0 )),$fase,$th,$tc,$ck,$vc" >> "$CSV"
}

T0=$(date +%s)
echo "[info] inicio $(date +%T) | $(vcgencmd get_throttled) | $(vcgencmd measure_temp)"
amostrar "$T0" repouso

echo "[info] fase 1: ear_live.py --headless por ${DUR_EAR} s"
( source ~/dds-venv/bin/activate; cd "$RAIZ/src" && python -u ear_live.py --headless --duracao "$DUR_EAR" < /dev/null > /tmp/fonte_ear.out 2>&1 ) &
PID=$!
while kill -0 "$PID" 2>/dev/null; do amostrar "$T0" ear_live; sleep 2; done

echo "[info] fase 2: 4 núcleos a 100 % por ${DUR_CPU} s"
for _ in 1 2 3 4; do timeout "$DUR_CPU" sh -c 'while :; do :; done' & done
FIM=$(( $(date +%s) + DUR_CPU ))
while [ "$(date +%s)" -lt "$FIM" ]; do amostrar "$T0" cpu_100; sleep 2; done
wait
amostrar "$T0" fim

echo "[info] fim $(date +%T) | $(vcgencmd get_throttled) | $(vcgencmd measure_temp)"
echo "== resumo por fase"
awk -F, 'NR>1 { n[$2]++; if ($3 != "0x0") bad[$2]++; if ($4 > tmax[$2]) tmax[$2] = $4;
                if (cmin[$2] == "" || $5 < cmin[$2]) cmin[$2] = $5; if ($5 > cmax[$2]) cmax[$2] = $5; th[$2] = $3 }
     END { for (f in n) printf "%-9s amostras %3d | throttled != 0x0: %d | temp máx %.1f °C | clock %d–%d MHz | último %s\n",
                              f, n[f], bad[f], tmax[f], cmin[f], cmax[f], th[f] }' "$CSV" | sort
grep -E 'fps' /tmp/fonte_ear.out | tr '\r' '\n' | grep '^\[info\] EAR' | tail -1
echo "[info] CSV: $CSV"
