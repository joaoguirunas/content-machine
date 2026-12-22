#!/bin/bash
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) . "$(dirname "$0")/../../../.claude/hooks/lib/windows.sh" ;; esac
# Final: cenas -> eventos -> sons -> render -> montagem (alta + leve).
# uso: finish.sh <pasta-de-trabalho> <saida.mp4> <textos.json> <template.html> <gen.py> [workers=4]
# pré: prep.sh já rodou na pasta de trabalho (a.json, src/, src.mp4)
set -e
if [ -z "$REEL_LOCKED" ]; then export REEL_LOCKED=1; exec bash "$(cd "$(dirname "$0")" && pwd)/lock.sh" render 1 -- bash "$0" "$@"; fi
ENG="$(cd "$(dirname "$0")" && pwd)"; WORK="$1"; OUT="$2"; TX="$3"; TPL="$4"; GEN="$5"; NW="${6:-4}"
cd "$WORK"
export TEXTOS="$TX" DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 src.mp4)" DS_DIR="$(cd "$ENG/../../../brand/default" && pwd)"
cp "$TPL" tpl4.html; python3 "$GEN" | tail -3
python3 "$ENG/check_opening.py" plan.json tpl4.html || { echo "corrija as cenas (ver regra no LEIA-ME) e rode de novo"; exit 1; }
cp "$ENG/render.js" render.js; node render.js events | tail -1; python3 "$ENG/sfx.py"
rm -rf fr; mkdir -p fr; N=$(python3 -c "import os;print(round(float(os.environ['DUR'])*25))")
PIDS=""
for i in $(seq 0 $((NW-1))); do node render.js run $i $NW & PIDS="$PIDS $!"; done
# espera só os workers PRÓPRIOS (nunca pkill global: outros reels podem estar renderizando)
while true; do
  [ "$(ls fr | wc -l | tr -d ' ')" -ge "$N" ] && break
  alive=0; for p in $PIDS; do kill -0 $p 2>/dev/null && alive=1; done
  [ "$alive" -eq 0 ] && break
  sleep 3
done
sleep 5; for p in $PIDS; do kill $p 2>/dev/null || true; done
# se algum quadro faltou (worker morto), completa com 1 worker (render.js pula quadros já prontos)
if [ "$(ls fr | wc -l | tr -d ' ')" -lt "$N" ]; then echo "completando quadros que faltaram..."; node render.js run 0 1; fi
[ "$(ls fr | wc -l | tr -d ' ')" -ge "$N" ] || { echo "ERRO: faltam quadros ($(ls fr | wc -l)/$N)"; exit 1; }
ffmpeg -hide_banner -loglevel error -y -framerate 25 -i fr/f_%05d.jpg -i src.mp4 -i sfx.wav -filter_complex "[1:a]aresample=44100[n];[2:a]volume=1.0[s];[n][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.0:LRA=11[a]" -map 0:v -map "[a]" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -r 25 -c:a aac -b:a 256k -movflags +faststart -shortest "$OUT"
ffmpeg -hide_banner -loglevel error -y -i "$OUT" -c:v libx264 -preset slow -b:v 2300k -maxrate 3000k -bufsize 6000k -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "$WORK/leve.mp4"
echo "pronto: $OUT  |  leve: $WORK/leve.mp4"
