#!/bin/bash
# Põe a capa.png nos primeiros instantes do final.mp4 (TikTok e Shorts não aceitam capa separada).
# uso: capa_no_video.sh <pasta-do-card> [segundos=0.8]
set -e
P="$1"; D="${2:-0.8}"
[ -f "$P/final.mp4" ] && [ -f "$P/capa.png" ] || { echo "faltam final.mp4 e capa.png em $P"; exit 1; }
ffmpeg -hide_banner -loglevel error -y -i "$P/final.mp4" -i "$P/capa.png" -filter_complex \
  "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[c];[0:v][c]overlay=enable='lt(t,$D)'[v]" \
  -map "[v]" -map 0:a? -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a copy -movflags +faststart "$P/10.1 - Vídeo TikTok (capa).mp4"
echo "pronto: $P/10.1 - Vídeo TikTok (capa).mp4"
