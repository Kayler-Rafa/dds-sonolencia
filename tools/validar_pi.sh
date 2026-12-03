#!/usr/bin/env bash
# DDS-01 — bateria de validação no Pi (sem circuito, sem fonte nova).
# Roda tudo o que dá para conferir por software e salva a saída em ../evidencias/.
#   bash ~/rasp/tools/validar_pi.sh [segundos_do_ear_live]
DUR=${1:-25}
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
source ~/dds-venv/bin/activate
mkdir -p "$RAIZ/evidencias"
SAIDA="$RAIZ/evidencias/validacao_$(date +%Y-%m-%d_%H%M%S).txt"
exec > >(tee "$SAIDA") 2>&1
filtro() { grep -v -E 'W0000|I0000|INFO|absl::|cpuinfo|inference_feedback|XNNPACK'; }

echo "== DDS-01 — validação no Pi — $(date '+%F %T')"
echo "[info] $(uname -m) | $(. /etc/os-release; echo "$PRETTY_NAME") | $(python --version)"
echo "[info] $(vcgencmd get_throttled) | $(vcgencmd measure_temp) | $(vcgencmd measure_clock arm)"
python -c 'import mediapipe, numpy, cv2; print("[info] mediapipe", mediapipe.__version__, "| numpy", numpy.__version__, "| opencv", cv2.__version__)' 2>&1 | filtro

echo; echo "== 1. sintaxe"
python -m py_compile "$RAIZ"/src/*.py "$RAIZ"/tools/*.py && echo "[ok] todos os .py compilam"

echo; echo "== 2. C7 teste_gpio.py --mock (pinos simulados)"
python "$RAIZ/tools/teste_gpio.py" --mock 2>&1 | filtro

echo; echo "== 3. C10 ear_live.py --headless --duracao $DUR, sem terminal (como no systemd)"
ANTES=$(ls "$RAIZ/logs" 2>/dev/null | wc -l)
( cd "$RAIZ/src" && python -u ear_live.py --headless --duracao "$DUR" < /dev/null 2>&1 | cat ) | filtro
NOVO=$(ls -t "$RAIZ"/logs/*.csv 2>/dev/null | head -1)
echo "[info] CSVs em logs/: antes $ANTES, depois $(ls "$RAIZ/logs" | wc -l)"
echo "[info] cabeçalho: $(head -1 "$NOVO")"
echo "[info] linhas de dados: $(($(wc -l < "$NOVO") - 1)) | últimas:"
tail -2 "$NOVO"

echo; echo "== 4. C11 analisar_log.py (sessão nova + teste de fumaça antigo, formato sem temp/face)"
python "$RAIZ/tools/analisar_log.py" "$NOVO" "$RAIZ"/src/perclos_log_fumaca_*.csv --limiar 0.21 2>&1 | filtro

echo; echo "== 5. foto_evidencia.py --teste (não salva imagem)"
python "$RAIZ/tools/foto_evidencia.py" --teste 2>&1 | filtro

echo; echo "== 6. dds.service (só sintaxe; NÃO instalado)"
systemd-analyze verify "$RAIZ/pi/dds.service" 2>&1 | grep -v -E 'Unknown key name|Failed to resolve unit' || true
echo "[ok] arquivo presente: $RAIZ/pi/dds.service"

echo; echo "[info] fim $(date '+%T') | $(vcgencmd get_throttled) | $(vcgencmd measure_temp)"
echo "[info] saída salva em $SAIDA"
