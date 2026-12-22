"""Marca o status do job-capa.json de um Reel (acha a pasta pelo id). Uso: job_status.py <id> <fazendo|pronto|erro> [mensagem]"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import json, sys, glob, os, time
REELS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rid, st = sys.argv[1], sys.argv[2]; msg = sys.argv[3] if len(sys.argv) > 3 else ""
ps = [d for d in glob.glob(os.path.join(REELS, "[1-9] - *", rid)) if os.path.isdir(d)]
if len(ps) != 1: sys.exit(f"pasta de {rid}: {len(ps)} encontradas")
f = os.path.join(ps[0], "job-capa.json"); j = json.load(open(f, encoding="utf-8"))
if j.get("status") == "cancelado": sys.exit("cancelado")
if st == "pronto" and not os.path.exists(os.path.join(ps[0], "capa.png")): sys.exit("sem capa.png")
j["status"] = st; j["mensagem"] = msg; j["atualizado_em"] = time.strftime("%Y-%m-%d %H:%M:%S")
tmp = f + ".tmp"; json.dump(j, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2); os.replace(tmp, f)
print(rid, st)
