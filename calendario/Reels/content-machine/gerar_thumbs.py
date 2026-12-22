#!/usr/bin/env python3
"""Gera miniaturas (JPEG 360 px, quadro de ~1 s) do vídeo final dos posts sem capa -> dados/thumbs/<id>.jpg. Só LÊ as pastas dos posts."""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import os, re, subprocess, unicodedata
import servidor as S

def achar_capa(nomes):
    if "capa.png" in nomes or "slide-01.png" in nomes: return True
    return any(re.fullmatch(p, unicodedata.normalize("NFC", n), re.I) for p in S.LEGADO_MIDIA["capa"] for n in nomes)

def achar_video(pasta, nomes): return S.video_para_thumb(pasta, nomes)

def extrair(video, saida): return S.extrair_quadro(video, saida)

def main():
    os.makedirs(S.THUMBS_DIR, exist_ok=True)
    c = S.ler_conteudo(); S.ler_estado()
    n = dict(feitos=0, pulados=0, com_capa=0, sem_video=0, falhas=0)
    for post in c["posts"]:
        rid = post["id"]; pasta = S.pasta_reel(rid)
        try: nomes = os.listdir(pasta)
        except OSError: nomes = []
        if achar_capa(nomes): n["com_capa"] += 1; continue
        v = achar_video(pasta, nomes)
        if not v: n["sem_video"] += 1; continue
        saida = os.path.join(S.THUMBS_DIR, S.limpo(rid) + ".jpg")
        if os.path.isfile(saida) and os.path.getmtime(saida) >= os.path.getmtime(v): n["pulados"] += 1; continue
        try: ok = extrair(v, saida)
        except (subprocess.TimeoutExpired, OSError): ok = False
        n["feitos" if ok else "falhas"] += 1
        if not ok: print("falhou:", rid)
    print("resumo:", n)

if __name__ == "__main__": main()
