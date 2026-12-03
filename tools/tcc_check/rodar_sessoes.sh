#!/usr/bin/env bash
# DDS-01 — sessões guiadas de validação em sequência: S1, S4, S5, S5b, SEM pausa entre elas.
# Rode pelo Windows Terminal, com som ligado (os bipes saem no SEU terminal):
#   ssh -t <usuario>@<ip-do-pi> "bash ~/rasp/tools/tcc_check/rodar_sessoes.sh"
# Ctrl+C aborta tudo. Dentro de uma sessão, 'q' + Enter encerra a sessão antes do fim.
#
# Sem pausa: cada sessão é um processo novo do coleta_validacao.py, com um dds_core.Detector
# novo (janela do PERCLOS vazia + aquecimento de 10 s). A pausa de 120 s não muda a medição.
#
# Código de bipes: sempre UM bipe por evento (o Rafael só distingue bipes isolados).
#   S1 ....... nenhum bipe até o fim
#   S4 ....... bipe = olhe o retrovisor ~1 s e volte (aos 30 s e depois 1 por minuto: 10 vezes)
#   S5/S5b ... um bipe FECHA, o bipe seguinte ABRE (10 vezes; sem contagem 3-2-1)
#   fim ...... um bipe quando a sessão termina -> aperte Enter para começar a próxima na hora

set -u
OBS="luz natural (dia), sem oculos, IR desligado"
COLETA="$HOME/rasp/tools/tcc_check/coleta_validacao.py"
SESSOES=(S1 S4 S5 S5b)

descricao() {
    case "$1" in
        S1)  echo "S1 — linha de base, 10 min. Nenhum bipe até o fim."
             echo "     Olhos ABERTOS, olhando para a frente, piscando normalmente." ;;
        S4)  echo "S4 — uso normal, 10 min."
             echo "     Converse em voz alta / se mexa como se dirigisse."
             echo "     Bipe (aos 30 s e depois 1 por minuto, 10 vezes) = olhe o RETROVISOR ~1 s e volte." ;;
        S5)  echo "S5 — 10 fechamentos de 2 s, ~5 min. 1º bipe ~20 s depois da câmera abrir."
             echo "     Bipe = FECHE; bipe seguinte (2 s depois) = ABRA. Um a cada 30 s." ;;
        S5b) echo "S5b — 10 piscadas longas de 0,8 s, ~5 min. 1º bipe ~20 s depois da câmera abrir."
             echo "     Bipe = FECHE; bipe seguinte (0,8 s depois) = ABRA. Um a cada 30 s." ;;
    esac
    echo "     No fim toca 1 bipe: aperte Enter para começar a próxima."
}

source "$HOME/dds-venv/bin/activate" || { echo "[erro] não ativou o ~/dds-venv"; exit 1; }
cd "$HOME/rasp" || exit 1

if systemctl is-active --quiet dds 2>/dev/null; then
    echo "[erro] dds.service está ativo (segura câmera e GPIO). Rode: sudo systemctl stop dds"
    exit 1
fi

echo "== DDS-01 — sessões de validação: ${SESSOES[*]} (sem pausa entre elas)"
echo "[info] obs: $OBS"
echo "[info] limiar: $(cat "$HOME/rasp/src/calibracao.txt")"
echo "[info] get_throttled no início: $(vcgencmd get_throttled)"

for i in "${!SESSOES[@]}"; do
    s="${SESSOES[$i]}"
    echo
    echo "=================================================================="
    echo " Sessão $((i + 1)) de ${#SESSOES[@]}"
    descricao "$s"
    echo "=================================================================="
    read -r -p "Sem óculos, enquadrado: Enter para começar $s. " _

    extra=()
    [ "$s" = "S1" ] && extra=(--duracao 600)
    python "$COLETA" "$s" "${extra[@]}" --bipe-unico --obs "$OBS"
    rc=$?
    printf '\a'                                 # bipe: a sessão terminou
    if [ "$rc" -ne 0 ]; then
        echo
        echo "[erro] a sessão $s saiu com código $rc. Parando aqui; nada mais foi rodado."
        echo "[info] get_throttled agora: $(vcgencmd get_throttled)"
        exit "$rc"
    fi
done

echo
echo "[ok] sessões concluídas: ${SESSOES[*]}"
echo "[info] get_throttled no fim: $(vcgencmd get_throttled)"
echo "[info] arquivos:"
ls -l "$HOME/rasp/logs/validacao/"
