#!/usr/bin/env python3
"""Trava de regra: abertura SEMPRE com o autor na tela e sem foto de fundo.
uso: check_opening.py <plan.json> <template.html>   (sai com erro se violar)"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import json,re,sys
plan=json.load(open(sys.argv[1], encoding="utf-8")); tpl=open(sys.argv[2], encoding="utf-8").read(); errs=[]
LAY=plan['LAY']; SC=plan['SC']
if LAY[0][2]>=0.99: errs.append("LAY[0] começa em tela cheia de gráfico (r=1): o reel tem que abrir com o autor (split r=.5 ou full-talker r=0).")
first=SC[0]
if first[3]==1920 and not first[4] and LAY[0][2]>=0.99: errs.append("a 1ª cena é tela cheia de gráfico.")
if re.search(r"assets/(bg|bg-vertical)/|hero\.jpg|url\(['\"]?file://[^)]*\.jpg",tpl): errs.append("o template usa FOTO como fundo de cena (bg/bg-vertical/hero.jpg). Proibido: parece slide. Use gráfico em carbono.")
if errs:
    print("ABERTURA/REGRA VIOLADA:\n - "+"\n - ".join(errs)); sys.exit(1)
print("regra de abertura ok")
