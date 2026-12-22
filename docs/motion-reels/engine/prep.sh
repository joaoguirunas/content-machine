#!/bin/bash
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) . "$(dirname "$0")/../../../.claude/hooks/lib/windows.sh" ;; esac
# Preparo (lento, rodar em segundo plano): áudio + tempo das palavras (whisper) + quadros do avatar.
# uso: prep.sh <video.mp4> <pasta-de-trabalho>
set -e
VID="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; WORK="$2"; mkdir -p "$WORK/src"; cd "$WORK"
cp "$VID" src.mp4; SHARED=/tmp/reel-shared; [ -d "$SHARED/node_modules/puppeteer-core" ] || { mkdir -p "$SHARED"; ( cd "$SHARED"; [ -f package.json ] || npm init -y >/dev/null; npm i puppeteer-core >/dev/null 2>&1 ); }
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) [ -d node_modules/puppeteer-core ] || cp -R "$SHARED/node_modules" . ;; *) ln -sfn "$SHARED/node_modules" node_modules ;; esac
ffmpeg -hide_banner -loglevel error -y -i src.mp4 -vn -ac 1 -ar 16000 a.wav
( bash "$(dirname "$0")/lock.sh" whisper 1 -- whisper a.wav --language pt --model medium --word_timestamps True --condition_on_previous_text False --output_format json --output_dir . > wm.log 2>&1 ) &
( bash "$(dirname "$0")/lock.sh" frames 2 -- ffmpeg -hide_banner -loglevel error -y -i src.mp4 -vf fps=25 -q:v 4 src/%05d.jpg ) &
wait; echo "prep ok: $(ls src | wc -l) quadros, $(ls a.json)"
