#!/bin/bash
# Semáforo simples (macOS não tem flock): limita quantos jobs PESADOS rodam ao mesmo tempo, entre todos os agentes.
# uso: lock.sh <nome> <max-simultâneos> -- <comando...>   (roda o comando com prioridade baixa)
NAME="$1"; MAX="$2"; shift 3
DIR="/tmp/reel-locks/$NAME"; mkdir -p "$DIR"
slot=""
while [ -z "$slot" ]; do
  for i in $(seq 1 "$MAX"); do
    s="$DIR/slot$i"
    if [ -d "$s" ] && [ -f "$s/pid" ] && ! kill -0 "$(cat "$s/pid")" 2>/dev/null; then rm -rf "$s"; fi   # dono morreu
    if mkdir "$s" 2>/dev/null; then echo $$ > "$s/pid"; slot="$s"; break; fi
  done
  [ -z "$slot" ] && sleep 5
done
trap 'rm -rf "$slot"' EXIT INT TERM
nice -n 10 "$@"
