#!/usr/bin/env python3
"""Trava de regra: abertura SEMPRE com o autor na tela e sem foto de fundo.
uso: check_opening.py <plan.json> <template.html>   (sai com erro se violar)"""
import json,re,sys
plan=json.load(open(sys.argv[1])); tpl=open(sys.argv[2]).read(); errs=[]
LAY=plan['LAY']; SC=plan['SC']
if LAY[0][2]>=0.99: errs.append("LAY[0] começa em tela cheia de gráfico (r=1): o reel tem que abrir com o autor (split r=.5 ou full-talker r=0).")
first=SC[0]
if first[3]==1920 and not first[4] and LAY[0][2]>=0.99: errs.append("a 1ª cena é tela cheia de gráfico.")
if re.search(r"assets/(bg|bg-vertical)/|hero\.jpg|url\(['\"]?file://[^)]*\.jpg",tpl): errs.append("o template usa FOTO como fundo de cena (bg/bg-vertical/hero.jpg). Proibido: parece slide. Use gráfico em carbono.")
if errs:
    print("ABERTURA/REGRA VIOLADA:\n - "+"\n - ".join(errs)); sys.exit(1)
print("regra de abertura ok")
