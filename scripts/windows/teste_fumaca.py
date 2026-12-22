#!/usr/bin/env python3
"""Teste de fumaça do Content Machine: painel, hooks, carrossel, capa e um vídeo curto.

Roda numa CÓPIA temporária do projeto (pasta com espaços e acentos, sem config.json), com dados fictícios.
Foi escrito para Windows (chamado por testar_windows.ps1) e também roda no Mac e no Linux.

  python teste_fumaca.py [--sem-render] [--heic foto.heic] [--audio gravacao.m4a] [--guardar]

Sai com código 1 se algum item der FALHOU. MANUAL = só dá para ver num computador real.
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
import cm_windows  # noqa: E402,F401  (no Windows completa o PATH e acha o Git Bash)
import preparar  # noqa: E402

WIN = os.name == "nt"
PULAR = (".git", "config.json", "node_modules", "__pycache__", "dados")
resultados = []


def diz(pergunta, status, detalhe):
    resultados.append(status)
    print("[%-6s] %s: %s" % (status, pergunta, detalhe), flush=True)


def passou(pergunta, ok, detalhe):
    diz(pergunta, "PASSOU" if ok else "FALHOU", detalhe)


def rodar(cmd, cwd, limite=900, entrada="", env=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, input=entrada, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=limite, env=dict(os.environ, **(env or {})))
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return -1, "%s: %s" % (type(e).__name__, e)


def fim(texto, n=300):
    return texto.replace("\r", "")[-n:].replace("\n", " | ")


def barra(p):
    return p.replace(os.sep, "/")


def bash():
    return os.environ.get("CM_BASH") if WIN else shutil.which("bash")


def quebrou(saida):
    return "command not found" in saida or "Traceback" in saida


# ---------------------------------------------------------------- testes
def ambiente(copia):
    print("sistema: %s | python %s (%s)" % (sys.platform, sys.version.split()[0], sys.executable))
    for nome, args in (("node", "-v"), ("npm", "-v"), ("ffmpeg", "-version"), ("ffprobe", "-version"), ("git", "--version")):
        p = shutil.which(nome)
        passou("programa " + nome, bool(p), preparar.versao(p, args) if p else "não encontrado")
    c = preparar.achar_chrome()
    passou("programa chrome", bool(c), c or "não encontrado")
    respondem = []
    for cmd in (["python3"], ["python"], ["py", "-3"]):
        cod, _ = rodar(cmd + ["-c", "import sys; sys.exit(0)"], copia, 30)
        respondem.append("%s=%s" % (" ".join(cmd), "sim" if cod == 0 else "não"))
    diz("P2 comandos de Python", "INFO", ", ".join(respondem))
    w = shutil.which("whisper")
    if w:
        cod, saida = rodar([w, "--help"], copia, 120)
        passou("P2 whisper", cod == 0, "responde" if cod == 0 else fim(saida))
    else:
        diz("P2 whisper", "MANUAL", "não instalado: pip install --user openai-whisper")


def hooks(copia):
    b = bash()
    if not b:
        return passou("P1 hooks no Git Bash", False, "bash não encontrado")
    sm = os.path.join(copia, "docs", "smart-memory")
    ls = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
    casos = [
        ("guard-smart-memory-read", {"tool_name": "Read", "tool_input": {"file_path": os.path.join(sm, "_archive", "x.md")}}, 2),
        ("guard-media-in-memory", {"tool_name": "Write", "tool_input": {"file_path": os.path.join(sm, "_inbox", "x.png")}}, 2),
        ("task-quality", {"task_subject": "Revisar o roteiro do reel de exemplo"}, 0),
    ]
    casos += [(n, ls, 0) for n in ("block-worktree", "block-git-push", "guard-push-branch", "guard-message-size", "guard-subagent-model", "check-story-progress",
                                   "check-social-progress", "context-watch", "check-memory-write")]
    env = {"CLAUDE_PROJECT_DIR": copia}
    erros = []
    for nome, payload, esperado in casos:
        # mesma forma de comando que o .claude/settings.json usa
        cod, saida = rodar([b, "-c", '"$CLAUDE_PROJECT_DIR"/.claude/hooks/%s.sh' % nome], copia, 60,
                           json.dumps(dict(payload, cwd=copia)), env)
        if cod != esperado or quebrou(saida):
            erros.append("%s saiu %s (esperado %s) %s" % (nome, cod, esperado, fim(saida, 160)))
    passou("P1 hooks no Git Bash", not erros, "%d casos" % len(casos) if not erros else "; ".join(erros))
    erros = []
    skills = os.path.join(copia, ".claude", "skills")
    alvo = ["--target", barra(copia)]
    scripts = [("team-os", "sm-find.sh", ["painel"]), ("team-os", "weigh-memory.sh", ["--quiet"]), ("team-os", "check-retomada.sh", []),
               ("team-os", "discovery.sh", ["--dry-run"] + alvo), ("team-os", "compact-memory.sh", ["--dry-run"] + alvo),
               ("team-os", "ensure-settings.sh", ["--dry-run"] + alvo), ("team-os", "tdah.sh", ["status"]),
               ("team-os", "export-auto-memory.sh", alvo), ("machine-resources", "check-resources.sh", [])]
    for skill, nome, args in scripts:
        cod, saida = rodar([b, barra(os.path.join(skills, skill, "scripts", nome))] + args, copia, 180, "", env)
        if cod not in (0, 1) or quebrou(saida):
            erros.append("%s saiu %s %s" % (nome, cod, fim(saida, 160)))
    cod, saida = rodar([sys.executable, os.path.join(skills, "team-os", "scripts", "session-cost.py"), "--project", copia], copia, 180)
    if cod != 0 or quebrou(saida):
        erros.append("session-cost.py saiu %s %s" % (cod, fim(saida, 160)))
    passou("P1 scripts do team-os", not erros, "%d scripts" % (len(scripts) + 1) if not erros else "; ".join(erros))
    diz("P1 /team-os dentro do app", "MANUAL", "abrir o app do Claude, rodar /team-os e criar um teammate")


def painel(copia):
    with open(os.path.join(copia, ".claude", "launch.json"), encoding="utf-8") as f:
        conf = json.load(f)["configurations"][0]
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()
    env = dict(os.environ, KANBAN_PORTA=str(porta), KANBAN_SEM_FILA="1", CLAUDE_PROJECT_DIR=copia)
    log = os.path.join(copia, "painel-teste.log")
    codigos, ok = {}, False
    with open(log, "w", encoding="utf-8") as saida:
        try:
            p = subprocess.Popen([conf["runtimeExecutable"]] + conf["runtimeArgs"], cwd=copia, env=env, stdout=saida, stderr=saida)
        except OSError as e:
            return passou("P2 painel pelo launch.json", False, "%s: %s" % (conf["runtimeExecutable"], e))
        try:
            for _ in range(60):
                try:
                    for rota in ("/", "/api"):
                        codigos[rota] = urllib.request.urlopen("http://127.0.0.1:%d%s" % (porta, rota), timeout=10).status
                    break
                except OSError:
                    if p.poll() is not None:
                        break
                    time.sleep(0.5)
            ok = codigos.get("/") == 200 and codigos.get("/api") == 200
            if ok and bash():
                _, txt = rodar([bash(), barra(os.path.join(copia, ".claude", "skills", "team-os", "scripts", "painel.sh"))], copia, 90,
                               "", {"KANBAN_PORTA": str(porta), "CLAUDE_PROJECT_DIR": copia})
                passou("P1 passo do painel no team-os", "PAINEL=http" in txt, fim(txt, 160))
        finally:
            p.terminate()
            p.wait(timeout=30)
    with open(log, encoding="utf-8", errors="replace") as f:
        txt = f.read()
    passou("P2 painel pelo launch.json", ok, "%s %s, respostas %s" % (conf["runtimeExecutable"], conf["runtimeArgs"][0], codigos)
           + ("" if ok else " " + fim(txt)))


def carrossel(copia):
    pasta = os.path.join(copia, "calendario", "Carrosséis", "1 - Roteiro", "13-C-CHECKLIST")
    slides = [{"tipo": "capa", "titulo": "Teste de *acentuação*"},
              {"tipo": "gancho", "titulo": "Ação, coração e pão", "apoio": "Texto de teste."},
              {"tipo": "ponto", "titulo": "Primeiro ponto", "apoio": "Só um exemplo."},
              {"tipo": "lista", "titulo": "Lista", "itens": ["um", "dois", "três"]},
              {"tipo": "ponto", "titulo": "Segundo ponto", "apoio": "Só um exemplo."},
              {"tipo": "recap", "titulo": "Resumo", "itens": ["um", "dois", "três"]},
              {"tipo": "cta", "variante": "salva", "texto": "Salva para *depois*"}]
    for i, s in enumerate(slides, 1):
        s["alt"] = "slide %d de teste" % i
    with open(os.path.join(pasta, "carrossel.json"), "w", encoding="utf-8") as f:
        json.dump({"id": "13-C-CHECKLIST", "formato": "carrossel", "slides": slides}, f, ensure_ascii=False)
    cod, saida = rodar([sys.executable, os.path.join(copia, "calendario", "Reels", "pipeline", "carrossel", "renderizar.py"), pasta], copia)
    n = len([x for x in os.listdir(pasta) if x.startswith("slide-") and x.endswith(".png")])
    passou("P3 carrossel", cod == 0 and n == len(slides), "%d slides" % n + ("" if cod == 0 else " " + fim(saida, 500)))


def capa(copia):
    opcoes = os.path.join(copia, "opcoes-teste.json")
    with open(opcoes, "w", encoding="utf-8") as f:
        json.dump({"12-EXEMPLO": {"texto": "Três atalhos que poupam tempo", "destaque": "poupam tempo",
                                  "kicker": "Exemplo", "padrao": "B"}}, f, ensure_ascii=False)
    cod, saida = rodar([sys.executable, os.path.join(copia, "calendario", "Reels", "pipeline", "capa", "gerar_opcoes.py"), opcoes], copia, 400)
    pasta = os.path.join(copia, "calendario", "Reels", "1 - Roteiro", "12-EXEMPLO")
    ok = os.path.isfile(os.path.join(pasta, "capa.png"))
    passou("P3 capa", cod == 0 and ok, "capa.png gerada" if ok else fim(saida))


def video(copia):
    b = bash()
    if not b:
        return passou("P3 vídeo curto", False, "bash não encontrado")
    w = os.path.join(copia, "trabalho do vídeo")
    os.makedirs(os.path.join(w, "src"))
    passo, n = 1.0, 18                                  # 18 cenas fictícias de 1 s (18 s), sem Whisper
    dur = str(passo * n)
    cod, saida = rodar(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=25:d=" + dur,
                        "-f", "lavfi", "-i", "sine=frequency=220:d=" + dur, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        "-shortest", "src.mp4"], w)
    if cod == 0:
        cod, saida = rodar(["ffmpeg", "-y", "-loglevel", "error", "-i", "src.mp4", "-vf", "fps=25", "-q:v", "4", "src/%05d.jpg"], w)
    if cod != 0:
        return passou("P3 vídeo curto", False, "ffmpeg: " + fim(saida))
    palavras = ["palavra%02d" % i for i in range(1, n + 1)]
    with open(os.path.join(w, "a.json"), "w", encoding="utf-8") as f:
        json.dump({"segments": [{"words": [{"word": p, "start": i * passo, "end": i * passo + passo - 0.05}
                                           for i, p in enumerate(palavras)]}]}, f)
    with open(os.path.join(w, "textos.json"), "w", encoding="utf-8") as f:
        json.dump({"s%02d" % (i + 1): p for i, p in enumerate(palavras)}, f)
    npm = shutil.which("npm")
    if not npm:
        return passou("P3 vídeo curto", False, "npm não encontrado")
    rodar([npm, "init", "-y"], w, 120)
    cod, saida = rodar([npm, "i", "puppeteer-core"], w, 600)
    if cod != 0:
        return passou("P3 vídeo curto", False, "npm i puppeteer-core: " + fim(saida))
    eng = os.path.join(copia, "docs", "motion-reels", "engine")
    mp4 = os.path.join(w, "vídeo final.mp4")
    cod, saida = rodar([b, barra(os.path.join(eng, "finish.sh")), barra(w), barra(mp4), barra(os.path.join(w, "textos.json")),
                        barra(os.path.join(eng, "template-reel.html")), barra(os.path.join(eng, "gen.py")), "2"], copia, 1500)
    d = ""
    if os.path.isfile(mp4):
        _, d = rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4], w, 60)
    passou("P3 vídeo curto", cod == 0 and bool(d), "%s s" % d if cod == 0 and d else "saiu %s %s" % (cod, fim(saida, 600)))


def caminhos_e_zip(tmp):
    rel = []
    for raiz, ds, fs in os.walk(RAIZ):
        ds[:] = [d for d in ds if d not in PULAR]
        rel += [os.path.relpath(os.path.join(raiz, f), RAIZ) for f in fs if f not in PULAR]
    maior = max(rel, key=len)
    base = r"C:\Pasta do perfil (cerca de 30 letras)\Dropbox\Área de Trabalho\content-machine"
    total = len(base) + 1 + len(maior)
    passou("P4 limite de 260 caracteres (estimativa)", total < 250,
           "maior caminho do projeto: %d; numa pasta funda do Dropbox: %d" % (len(maior), total))
    z = os.path.join(tmp, "projeto.zip")
    with zipfile.ZipFile(z, "w") as f:
        for r in rel:
            f.write(os.path.join(RAIZ, r), "content-machine/" + barra(r))
    destino = os.path.join(tmp, "do zip")
    with zipfile.ZipFile(z) as f:
        f.extractall(destino)
    claude = os.path.join(destino, "content-machine", ".claude")
    oculto = bool(getattr(os.stat(claude), "st_file_attributes", 0) & 2) if os.path.isdir(claude) else None
    passou("P6 .claude depois de um ZIP", oculto is False, "existe e sem atributo oculto" if oculto is False else "ausente ou oculta")
    diz("P6 ZIP pelo Explorador de Arquivos", "MANUAL", "baixar o ZIP do GitHub, extrair e olhar a pasta")


def midias(tmp, heic, audio):
    diz("P5 aulas A01 e A02 sem terminal", "MANUAL", "fazer os pedidos das aulas no app do Claude")
    if heic:
        jpg = os.path.join(tmp, "foto.jpg")
        cod, saida = rodar(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.abspath(heic), "-frames:v", "1", jpg], tmp, 120)
        if cod == 0:
            _, dim = rodar(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", jpg], tmp, 60)
            diz("P7 HEIC para JPG", "MANUAL", "ffmpeg gerou %s px: compare com a foto (pode sair só um pedaço)" % dim)
        else:
            diz("P7 HEIC para JPG", "FALHOU", fim(saida))
    else:
        diz("P7 HEIC para JPG", "MANUAL", "rode de novo com --heic numa foto real do iPhone")
    if audio:
        cod, saida = rodar(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name:format=duration", "-of", "csv=p=0",
                            os.path.abspath(audio)], tmp, 60)
        passou("P8 áudio gravado", cod == 0, fim(saida))
    pasta = os.path.join(os.path.expanduser("~"), "Documents", "Sound recordings")
    diz("P8 pasta do Gravador de Som", "INFO", "%s existe: %s (com OneDrive pode estar em outro lugar)" % (pasta, os.path.isdir(pasta)))
    diz("P8 ElevenLabs aceita o áudio", "MANUAL", "precisa da conta conectada no app")


def main():
    ap = argparse.ArgumentParser(description="Teste de fumaça do Content Machine")
    ap.add_argument("--sem-render", action="store_true")
    ap.add_argument("--heic")
    ap.add_argument("--audio")
    ap.add_argument("--guardar", action="store_true", help="não apaga a cópia temporária")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="cm teste ação (1) ")
    copia = os.path.join(tmp, "projeto de exemplo")
    try:
        shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(*PULAR))
        if WIN:
            rodar([sys.executable, os.path.join(copia, "scripts", "windows", "preparar.py")], copia, 120)
        print("cópia de teste: " + copia)
        testes = [(ambiente, copia), (hooks, copia), (painel, copia)]
        if not a.sem_render:
            testes += [(carrossel, copia), (capa, copia), (video, copia)]     # um render pesado por vez
        for f, arg in testes + [(caminhos_e_zip, tmp)]:
            try:
                f(arg)
            except Exception as e:  # noqa: BLE001  (um teste que quebra não pode esconder os outros)
                passou(f.__name__, False, "%s: %s" % (type(e).__name__, e))
        midias(tmp, a.heic, a.audio)
    finally:
        if a.guardar:
            print("cópia mantida em " + tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    print("resumo: " + ", ".join("%s=%d" % (s, resultados.count(s)) for s in ("PASSOU", "FALHOU", "MANUAL", "INFO")))
    return 1 if "FALHOU" in resultados else 0


if __name__ == "__main__":
    sys.exit(main())
