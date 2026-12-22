"""Gera opções de capa 1080x1920 (capa-A..E.png) em cada card, com as cores de brand/default. Nunca troca um capa.png que já existe.
Uso: python3 gerar_opcoes.py opcoes.json [id ...]
opcoes.json: {"12-EXEMPLO": {"texto": "3 atalhos que poupam tempo", "destaque": "poupam tempo", "kicker": "Exemplo",
               "foto": "foto.jpg (opcional, na pasta do card)", "padrao": "B"}}"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import glob, json, os, shutil, subprocess, sys, tempfile, urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REELS = AQUI.parents[1]
ESTILOS = {"A": "visual", "B": "tipo-escuro", "C": "tipo-destaque", "D": "tipo-claro", "E": "conceitual"}


def chrome():
    c = [os.environ.get("CHROME_PATH"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
         "/Applications/Chromium.app/Contents/MacOS/Chromium"] + [shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser")]
    if os.name == "nt":
        c += [shutil.which("chrome")] + [os.path.join(os.environ[v], "Google", "Chrome", "Application", "chrome.exe")
                                         for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if os.environ.get(v)]
    achado = next((p for p in c if p and os.path.exists(p)), None)
    if not achado:
        sys.exit("Chrome não encontrado (defina CHROME_PATH)")
    return achado


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    dados, so, exe = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2:], chrome()
    for rid, d in dados.items():
        if so and rid not in so:
            continue
        pasta = next((Path(p) for p in glob.glob(str(REELS / "[0-9]*- *" / rid)) if os.path.isdir(p)), None)
        if not pasta:
            print("sem pasta", rid)
            continue
        feitas = []
        for letra, estilo in ESTILOS.items():
            foto = pasta / d["foto"] if d.get("foto") else None
            if estilo == "visual" and not (foto and foto.exists()):
                continue
            q = {"estilo": estilo, "t": d["texto"], "em": d.get("destaque", ""), "kicker": d.get("kicker", ""),
                 "foto": foto.as_uri() if foto and foto.exists() else ""}
            saida = pasta / f"capa-{letra}.png"
            tmp = pasta / f"capa-{letra}.part.png"
            # Windows: perfil próprio, senão o Chrome já aberto recebe o pedido e não grava nada
            perfil = ["--user-data-dir=" + tempfile.mkdtemp(prefix="cm-capa-chrome-")] if os.name == "nt" else []
            subprocess.run([exe, *perfil, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--hide-scrollbars",
                            "--force-device-scale-factor=3", "--window-size=360,640", "--virtual-time-budget=3000",
                            f"--screenshot={tmp}", (AQUI / "kv" / "render.html").as_uri() + "?" + urllib.parse.urlencode(q)],
                           capture_output=True, timeout=90)
            if tmp.exists() and tmp.stat().st_size > 5000:
                os.replace(tmp, saida)
                feitas.append(saida)
                print("ok", rid, letra, estilo)
            else:
                print("falhou", rid, letra)
        padrao = pasta / f"capa-{d.get('padrao')}.png"
        if d.get("padrao") and padrao.exists() and not (pasta / "capa.png").exists():   # capa já escolhida fica
            shutil.copyfile(padrao, pasta / "capa.png")
            print("capa.png =", d["padrao"])


if __name__ == "__main__":
    main()
