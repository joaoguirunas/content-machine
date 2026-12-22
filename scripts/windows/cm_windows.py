"""Ajustes de Windows do Content Machine. Adaptado para Windows, não testado em máquina real.

Os scripts importam este módulo só quando os.name == "nt"; no Mac e no Linux ele nem é carregado.
Ao ser importado: terminal em UTF-8, ffmpeg/ffprobe/whisper achados (variável de ambiente, PATH, pastas
conhecidas), CM_BASH apontando para o Git Bash e os.replace com nova tentativa quando o arquivo está aberto.
Também imita o pedaço de fcntl usado na trava de render.
"""
import os
import shutil
import sys
import sysconfig
import time


def _pastas_conhecidas():
    local, casa = os.environ.get("LOCALAPPDATA", ""), os.environ.get("USERPROFILE", "")
    pf, dados = os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramData", r"C:\ProgramData")
    return [os.path.join(local, "Microsoft", "WinGet", "Links"), r"C:\ffmpeg\bin", os.path.join(pf, "ffmpeg", "bin"),
            os.path.join(dados, "chocolatey", "bin"), os.path.join(casa, "scoop", "shims")]


def _completar_path():
    atual = os.environ.get("PATH", "").split(os.pathsep)
    antes, depois = [], []
    ff = os.environ.get("FFMPEG_PATH")
    if ff and os.path.isfile(ff):
        antes.append(os.path.dirname(ff))                      # a variável de ambiente vence o PATH
    depois += _pastas_conhecidas()
    depois.append(sysconfig.get_path("scripts"))
    try:
        depois.append(sysconfig.get_path("scripts", "nt_user"))  # whisper instalado com pip --user
    except KeyError:
        pass
    novas = [p for p in depois if p and os.path.isdir(p) and p not in atual]
    os.environ["PATH"] = os.pathsep.join(antes + atual + novas)


def _git_bash():
    """bash do Git for Windows. O "bash" solto pode ser o do WSL (System32), por isso o caminho completo."""
    if os.environ.get("CM_BASH"):
        return
    git = shutil.which("git")
    raizes = [os.path.dirname(os.path.dirname(git))] if git else []
    raizes += [os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Git"),
               os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Git")]
    for r in raizes:
        for p in (os.path.join(r, "bin", "bash.exe"), os.path.join(os.path.dirname(r), "bin", "bash.exe")):
            if os.path.isfile(p):
                os.environ["CM_BASH"] = p
                return


_replace = os.replace


def _replace_com_nova_tentativa(origem, destino, *a, **k):
    """No Windows, trocar um arquivo que outro processo está lendo (antivírus, sincronizador) falha na hora."""
    for i in range(40):
        try:
            return _replace(origem, destino, *a, **k)
        except PermissionError:
            if i == 39:
                raise
            time.sleep(0.05)


# ---------- trava de arquivo (mesma interface de fcntl.flock) ----------
LOCK_EX, LOCK_NB, LOCK_UN = 2, 4, 8


def flock(f, modo):
    import msvcrt
    f.seek(0)
    if modo & LOCK_UN:
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        return
    while True:
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return
        except OSError:
            if modo & LOCK_NB:
                raise BlockingIOError("trava ocupada")
            time.sleep(1)
            f.seek(0)


def memoria_livre_gb():
    """Memória física disponível em GB (None se não der para medir)."""
    import ctypes

    class Estado(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "livre", "tp", "lp", "tv", "lv", "lx")]
    try:
        e = Estado()
        e.dwLength = ctypes.sizeof(e)
        return e.livre / 1e9 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e)) else None
    except (AttributeError, OSError):
        return None


if os.name == "nt":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONUTF8", "1")        # vale para os processos filhos
    _completar_path()
    _git_bash()
    os.replace = _replace_com_nova_tentativa
