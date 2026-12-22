#!/bin/bash
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) . "$(dirname "$0")/../../../.claude/hooks/lib/windows.sh" ;; esac
# Edição de Reel por código — pipeline completo.
# uso: build.sh <video-heygen-ou-gravado.mp4> <textos.json> <saida.mp4> [pasta-de-trabalho]
# opcional: TEMPLATE=<cenas.html> GEN=<gen.py> (por reel, ver reels/<reel>/)
# pré-requisitos: node, ffmpeg, whisper (openai-whisper), python3 + numpy, Google Chrome ou Chromium (CHROME_PATH)
set -e
ENG="$(cd "$(dirname "$0")" && pwd)"
VID="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; TX="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"; OUT="$3"; WORK="${4:-/tmp/reel-work}"
mkdir -p "$(dirname "$OUT")"; OUT="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"   # absoluto: o script muda de pasta
mkdir -p "$WORK"; cd "$WORK"
cp "$VID" src.mp4
export TEXTOS="$TX" DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 src.mp4)"
[ -d node_modules/puppeteer-core ] || { npm init -y >/dev/null; npm i puppeteer-core; }
echo "1/6 áudio + palavras com tempo (whisper medium)"
ffmpeg -hide_banner -loglevel error -y -i src.mp4 -vn -ac 1 -ar 16000 a.wav
whisper a.wav --language pt --model medium --word_timestamps True --condition_on_previous_text False --output_format json --output_dir . >/dev/null 2>&1
echo "2/6 quadros do avatar"; rm -rf src; mkdir -p src; ffmpeg -hide_banner -loglevel error -i src.mp4 -vf fps=25 -q:v 4 src/%05d.jpg
echo "3/6 cenas + legendas"; export DS_DIR="$(cd "$ENG/../../../brand/default" && pwd)"
cp "${TEMPLATE:-$ENG/template-reel.html}" tpl4.html; python3 "${GEN:-$ENG/gen.py}"
cp "$ENG/render.js" render.js; node render.js events
echo "4/6 efeitos sonoros"; python3 "$ENG/sfx.py"
echo "5/6 render dos quadros (4 em paralelo)"; rm -rf fr; mkdir -p fr; N=$(python3 -c "import os;print(round(float(os.environ['DUR'])*25))")
PIDS=""; for i in 0 1 2 3; do node render.js run $i 4 & PIDS="$PIDS $!"; done
# um worker às vezes trava ao fechar o Chrome: ao completar todos os quadros, encerra os workers
until [ "$(ls fr | wc -l | tr -d ' ')" -ge "$N" ]; do sleep 3; done; sleep 8; for p in $PIDS; do kill $p 2>/dev/null || true; done; wait 2>/dev/null || true
echo "6/6 montagem + áudio (-14 LUFS)"
ffmpeg -hide_banner -loglevel error -y -framerate 25 -i fr/f_%05d.jpg -i src.mp4 -i sfx.wav -filter_complex "[1:a]aresample=44100[n];[2:a]volume=1.0[s];[n][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.0:LRA=11[a]" -map 0:v -map "[a]" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -r 25 -c:a aac -b:a 256k -movflags +faststart -shortest "$OUT"
# cópia leve (~27 MB) para enviar pelo chat/celular (limite 30 MB)
ffmpeg -hide_banner -loglevel error -y -i "$OUT" -c:v libx264 -preset slow -b:v 2300k -maxrate 3000k -bufsize 6000k -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "${OUT%.mp4}-leve.mp4"
echo "pronto: $OUT"
