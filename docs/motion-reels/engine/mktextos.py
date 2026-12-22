#!/usr/bin/env python3
"""Gera o textos.json (fala EXATA) a partir do whisper da gravação real (a.json do pré-edit).
uso: mktextos.py <a.json> <saida textos.json>   -> depois REVISAR à mão (nomes próprios, 'Claude', termos)."""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import sys,json,re
CORR={r'\bcloud\b':'Claude',r'\bclaudi\b':'Claude',r'\bclaud\b':'Claude',r'\bcode\b':'Code',r'\bdm\b':'DM',r'\bsite fail\b':'site feito'}
d=json.load(open(sys.argv[1], encoding="utf-8")); out={}
for i,s in enumerate(d['segments'],1):
    t=s['text'].strip()
    for k,v in CORR.items(): t=re.sub(k,v,t,flags=re.I)
    out[f's{i:02d}']=t
json.dump(out,open(sys.argv[2],'w', encoding="utf-8"),ensure_ascii=False,indent=1); print(json.dumps(out,ensure_ascii=False,indent=1))
