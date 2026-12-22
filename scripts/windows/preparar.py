#!/usr/bin/env python3
"""Confere os programas e ajusta o projeto no Windows. Adaptado para Windows, não testado em máquina real.

  py -3 scripts/windows/preparar.py              confere e aponta .claude/launch.json para este Python
  py -3 scripts/windows/preparar.py --conferir   só confere, não grava nada

Sai com código 1 se faltar um programa obrigatório.
"""
import json
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
import cm_windows  # noqa: E402,F401  (no Windows completa o PATH)


def achar_chrome():
    nomes = ("chrome", "google-chrome", "chromium", "chromium-browser")
    pastas = [os.environ.get(v, "") for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    c = [os.environ.get("CHROME_PATH")] + [shutil.which(n) for n in nomes]
    c += [os.path.join(p, "Google", "Chrome", "Application", "chrome.exe") for p in pastas if p]
    c += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    return next((p for p in c if p and os.path.isfile(p)), None)


def versao(exe, *args):
    try:
        r = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        return (r.stdout or r.stderr).strip().split("\n")[0]
    except (OSError, subprocess.SubprocessError):
        return ""


def main():
    faltam = []

    def item(nome, ok, detalhe, obrigatorio=True):
        print("%-8s %-10s %s" % ("ok" if ok else ("FALTA" if obrigatorio else "aviso"), nome, detalhe))
        if not ok and obrigatorio:
            faltam.append(nome)

    item("python", sys.version_info >= (3, 9), "%s (%s)" % (sys.version.split()[0], sys.executable))
    node = shutil.which("node")
    v = versao(node, "-v") if node else ""
    try:
        maior = int(v.lstrip("v").split(".")[0])
    except ValueError:
        maior = 0
    item("node", maior >= 22, v or "instale o Node LTS (22 ou mais novo)")
    for nome in ("ffmpeg", "ffprobe"):
        p = shutil.which(nome)
        item(nome, bool(p), p or "instale o ffmpeg")
    item("chrome", bool(achar_chrome()), achar_chrome() or "instale o Google Chrome ou defina CHROME_PATH")
    if os.name == "nt":
        bash = os.environ.get("CM_BASH")
        item("git-bash", bool(bash), bash or "instale o Git for Windows")
    for mod in ("numpy", "PIL"):
        try:
            __import__(mod)
            item(mod, True, "instalado", False)
        except ImportError:
            item(mod, False, "pip install --user numpy pillow (edição e carrossel)", False)
    w = shutil.which("whisper")
    item("whisper", bool(w), w or "pip install --user openai-whisper (edição de vídeo)", False)

    if os.name == "nt" and "--conferir" not in sys.argv:
        p = os.path.join(RAIZ, ".claude", "launch.json")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        for c in d.get("configurations", []):
            if c.get("name") == "content-machine":
                c["runtimeExecutable"] = sys.executable
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("launch.json atualizado: o painel usa " + sys.executable)

    print("falta instalar: " + ", ".join(faltam) if faltam else "programas obrigatórios encontrados")
    return 1 if faltam else 0


if __name__ == "__main__":
    sys.exit(main())
