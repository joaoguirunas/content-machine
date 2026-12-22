"""Folha lado a lado das opções de capa: previa-capas.png. Uso: python3 previa_kv.py <pasta-do-card>"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import sys
from pathlib import Path
from PIL import Image

pasta = Path(sys.argv[1])
arqs = sorted(pasta.glob("capa-?.png"))
if not arqs:
    sys.exit("sem capa-?.png na pasta")
folha = Image.new("RGB", (320 * len(arqs) - 20, 533), (30, 30, 30))
for i, a in enumerate(arqs):
    with Image.open(a) as im:
        folha.paste(im.convert("RGB").resize((300, 533)), (i * 320, 0))
folha.save(pasta / "previa-capas.png")
print(pasta / "previa-capas.png")
