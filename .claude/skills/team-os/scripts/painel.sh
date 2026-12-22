#!/bin/bash
# Sobe o painel do Content Machine se ainda não estiver no ar. Imprime a URL.
ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../../../.." && pwd)}"
SRV="$ROOT/calendario/Reels/content-machine/servidor.py"
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) . "$ROOT/.claude/hooks/lib/windows.sh" ;; esac
[ -f "$SRV" ] || exit 0
PORTA="${KANBAN_PORTA:-$(python3 -c "import json,os,sys;r=sys.argv[1];p=os.path.join(r,'config.json');p=p if os.path.exists(p) else os.path.join(r,'config.example.json');print(json.load(open(p))['painel']['porta'])" "$ROOT" 2>/dev/null)}"
PORTA="${PORTA:-8767}"
if ! curl -fs -o /dev/null "http://127.0.0.1:$PORTA/"; then
  KANBAN_PORTA="$PORTA" nohup ${CM_PY:-python3} ${CM_PYARG:-} "$SRV" >"${TMPDIR:-/tmp}/content-machine-painel.log" 2>&1 &
  for _ in 1 2 3 4 5 6 7 8 9 10; do sleep 0.5; curl -fs -o /dev/null "http://127.0.0.1:$PORTA/" && break; done
fi
curl -fs -o /dev/null "http://127.0.0.1:$PORTA/" && echo "PAINEL=http://localhost:$PORTA" || echo "PAINEL=erro (veja ${TMPDIR:-/tmp}/content-machine-painel.log)"
