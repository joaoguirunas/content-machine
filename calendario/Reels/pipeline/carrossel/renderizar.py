#!/usr/bin/env python3
"""Motor de carrossel: lê <pasta>/carrossel.json e grava os slides 1080x1350.

  python3 renderizar.py DD-C-PALAVRA                     o mesmo, achando a pasta pelo id (Carrosséis/ ou Reels/)
  python3 renderizar.py <pasta-do-post>                  renderiza e publica na pasta (a saída anterior vai para historico/)
  python3 renderizar.py <pasta-do-post> --validar        só confere o carrossel.json, sem renderizar
  python3 renderizar.py <pasta-do-post> --ignorar-auditoria   grava mesmo com problema na auditoria (só para depurar)

Saída na pasta do post:
  slide-01.png … slide-NN.png   1080x1350, PNG
  carrossel-folha.jpg           folha de contato (todos os slides lado a lado)
  miniaturas/slide-NN.jpg       360x450, para o painel e para conferir a leitura em miniatura
  alt-text.txt                  texto alternativo de cada slide
  carrossel-auditoria.json      medidas do DOM por slide (margens, zona, lime, grade, rosto)
  carrossel-log.txt             o que aconteceu

Formato do carrossel.json: ver CONTRATO.md (mesma pasta deste arquivo).
Técnica: HTML/CSS capturado no Chrome headless (perfil temporário, sem janela), igual ao motor de edição.
"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

if os.name == "nt":
    import cm_windows as fcntl
else:
    import fcntl

AQUI = Path(__file__).resolve().parent
MOTOR = AQUI / "motor"
LOCK_DIR = Path(tempfile.gettempdir() if os.name == "nt" else "/tmp") / "reel-locks"          # mesma pasta de travas do motor de edição: um render pesado por vez
W, H = 1080, 1350
TIPOS = {"capa", "capa_video", "gancho", "conversa", "ponto", "lista", "antes_depois", "numero", "cena", "recap", "cta"}
COM_IMAGEM = {"capa", "cena"}
SAIDAS_FIXAS = ["carrossel-folha.jpg", "carrossel-log.txt", "alt-text.txt", "carrossel-auditoria.json"]
MEM_MIN_GB = 1.0
FPS_VIDEO = 30
CAPA_PADRAO = {"clipe": "capa-clipe.mp4"}
DUR_MIN, DUR_MAX = 3.6, 4.0          # slide-01.mp4: clipe a velocidade natural + último quadro preso 0,6–1,0 s
SEGURAR_MIN, SEGURAR_MAX = 0.6, 1.0
CLIPE_MIN = DUR_MIN - SEGURAR_MAX    # 2,6 s de clipe no mínimo
CLIPE_MAX = DUR_MAX - SEGURAR_MIN    # usa no máximo 3,4 s do clipe


class ErroCarrossel(Exception):
    pass


LOG = []


def log(msg):
    linha = f"[{dt.datetime.now():%H:%M:%S}] {msg}"
    LOG.append(linha)
    print(linha, flush=True)


def maquina():
    """Memória disponível (GB) e núcleos. macOS: vm_stat; outros: /proc/meminfo."""
    nucleos = os.cpu_count() or 1
    livre = None
    if os.name == "nt":
        return fcntl.memoria_livre_gb(), nucleos
    try:
        out = subprocess.run(["vm_stat"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        pg = int(re.search(r"page size of (\d+)", out).group(1))
        tot = 0
        for k in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
            m = re.search(k + r":\s+(\d+)", out)
            if m:
                tot += int(m.group(1))
        livre = tot * pg / 1e9
    except Exception:
        try:
            for linha in open("/proc/meminfo", encoding="utf-8"):
                if linha.startswith("MemAvailable"):
                    livre = int(linha.split()[1]) / 1e6
        except Exception:
            pass
    return livre, nucleos


class Trava:
    """Um render pesado por vez na máquina (mesma trava dos Reels: /tmp/reel-locks/render-pesado.lock)."""

    def __init__(self, nome="render-pesado"):
        LOCK_DIR.mkdir(parents=True, exist_ok=True)
        self.f = open(LOCK_DIR / f"{nome}.lock", "a+" if os.name == "nt" else "w", encoding="utf-8")

    def __enter__(self):
        try:
            fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log("outro render pesado está rodando; esperando a vez…")
            fcntl.flock(self.f, fcntl.LOCK_EX)
        self.f.write(str(os.getpid()))
        self.f.flush()
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


# ---------------------------------------------------------------- validação
def sem_marca(t):
    return re.sub(r"\*", "", t or "")


def enriquecer(dados, pasta):
    """Completa o carrossel.json em memória (o arquivo não é tocado):
    - 'rosto' de cada slide com imagem, quando o slide não declara e o cenas.json declara para o mesmo arquivo;
    - 'conta' (o @ do perfil), do carrossel.json ou do job-edicao.json (entrada.conta)."""
    pasta = Path(pasta)
    try:
        cenas = json.loads((pasta / "cenas.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cenas = {}
    rostos = {im.get("arquivo"): im.get("rosto") for im in (cenas.get("imagens") or []) if isinstance(im, dict) and im.get("rosto")}
    for sl in dados.get("slides", []):
        if sl.get("imagem") and not sl.get("rosto") and rostos.get(sl["imagem"]):
            sl["rosto"] = rostos[sl["imagem"]]
    if not dados.get("conta"):
        try:
            job = json.loads((pasta / "job-edicao.json").read_text(encoding="utf-8"))
            conta = ((job.get("entrada") or {}).get("conta") or "").strip()
        except Exception:  # noqa: BLE001
            conta = ""
        if conta:
            dados["conta"] = conta if conta.startswith("@") else "@" + conta
    return dados


def cta_redundante(s, palavra):
    """'Comenta *PALAVRA*' no texto de um CTA de palavra repete o botão: o motor não desenha e não conta o destaque."""
    t = sem_marca(s.get("texto") or "").strip().lower()
    return bool(palavra) and t in (f"comenta {palavra.lower()}", f"comente {palavra.lower()}")


def textos_do_slide(s):
    out = []
    for k in ("titulo", "texto", "apoio", "citacao", "kicker", "numero"):
        if s.get(k):
            out.append(s[k])
    out += [x for x in s.get("itens", []) if isinstance(x, str)]
    for k in ("antes", "depois"):
        if isinstance(s.get(k), dict) and s[k].get("texto"):
            out.append(s[k]["texto"])
    out += [m.get("texto", "") for m in s.get("mensagens", []) if isinstance(m, dict)]
    return out


def validar_cenas(cenas, dados):
    """Confere o cenas.json (etapa 3) contra o carrossel.json: nomes, slides e a regra de cor."""
    erros, avisos = [], []
    imgs = cenas.get("imagens")
    if not isinstance(imgs, list) or not imgs:
        return ["cenas.json sem a lista 'imagens'"], avisos
    if not (cenas.get("prompt_padrao") or "").strip():
        avisos.append("cenas.json sem 'prompt_padrao' (a restrição 'sem luz azul forte na foto' tem de estar em cada prompt)")
    pedidas = {s.get("imagem"): i for i, s in enumerate(dados.get("slides", []), 1) if s.get("imagem")}
    for k, im in enumerate(imgs, 1):
        arq = im.get("arquivo", "")
        if not re.fullmatch(r"imagem-\d{2}\.png", arq):
            erros.append(f"cenas.json item {k}: 'arquivo' '{arq}' fora do padrão imagem-NN.png")
        foto_real = bool((im.get("origem") or "").strip()) and not (im.get("prompt") or "").strip()   # foto real do autor: nada foi gerado
        if not foto_real and not (im.get("prompt") or "").strip():
            erros.append(f"cenas.json item {k}: falta 'prompt' (ou 'origem', se for foto real)")
        texto = ((im.get("prompt") or "") + " " + (cenas.get("prompt_padrao") or "")).lower()
        # o azul é o destaque da marca do autor (#2D8FE5): luz azul forte na foto vira um 2º destaque que a auditoria não mede (regra de 26/11/2026)
        if not foto_real and not re.search(r"\bno (strong |bright |saturated |electric |vivid )?(blue|cyan)|\bsem (luz )?azul", texto):
            avisos.append(f"cenas.json item {k}: o prompt não proíbe luz azul forte na foto (ex.: 'NO strong blue light')")
        if arq in pedidas and im.get("slide") not in (None, pedidas[arq]):
            erros.append(f"cenas.json item {k}: {arq} diz slide {im.get('slide')}, mas o carrossel.json usa no slide {pedidas[arq]}")
        if arq and arq not in pedidas:
            avisos.append(f"cenas.json item {k}: {arq} não é usada por nenhum slide")
    faltam = sorted(set(pedidas) - {im.get("arquivo") for im in imgs})
    if faltam:
        erros.append("carrossel.json usa imagem que o cenas.json não pede: " + ", ".join(faltam))
    return erros, avisos


def tem_acento(p):
    return unicodedata.normalize("NFD", p) != p


def validar(dados, pasta):
    erros, avisos = [], []
    slides = dados.get("slides")
    if not isinstance(slides, list) or not slides:
        return ["carrossel.json sem a lista 'slides'"], avisos
    n = len(slides)
    if not 7 <= n <= 10:
        erros.append(f"o carrossel tem {n} slides; o padrão é de 7 a 10")
    if slides[0].get("tipo") not in ("capa", "capa_video"):
        erros.append("o slide 1 precisa ser do tipo 'capa' ou 'capa_video'")
    else:
        palavras = len(sem_marca(slides[0].get("titulo", "")).split())
        if palavras > 6:
            if slides[0].get("capa_viral"):
                avisos.append(f"a capa tem {palavras} palavras (liberada: capa idêntica ao viral)")
            else:
                erros.append(f"a capa tem {palavras} palavras; no máximo 6")
    if slides[-1].get("tipo") != "cta":
        erros.append("o último slide precisa ser do tipo 'cta'")
    ctas = [i + 1 for i, s in enumerate(slides) if s.get("tipo") == "cta"]
    if len(ctas) > 1:
        erros.append(f"mais de um CTA (slides {ctas}); o carrossel tem um único CTA, no último slide")
    if not any(s.get("tipo") == "recap" for s in slides):
        avisos.append("sem slide 'recap' (o slide bom para dar print)")
    cta = slides[-1] if slides[-1].get("tipo") == "cta" else {}
    usa_palavra = bool(cta.get("palavra")) or cta.get("variante") == "palavra"
    palavra = ((cta.get("palavra") or dados.get("palavra_cta") or "") if usa_palavra else "").strip()
    if usa_palavra and not palavra:
        erros.append("CTA de palavra sem 'palavra' (ou 'palavra_cta' no topo)")
    elif not usa_palavra and not (cta.get("texto") or cta.get("titulo")):
        avisos.append("CTA 'salva' sem 'texto'; sai o padrão 'Salva pra fazer esta semana'")
    if palavra and (tem_acento(palavra) or not re.fullmatch(r"[A-Za-z0-9]+", palavra)):
        erros.append(f"palavra do CTA '{palavra}' com acento, espaço ou símbolo; use só letras sem acento")
    for i, s in enumerate(slides, 1):
        tipo = s.get("tipo")
        if tipo not in TIPOS:
            erros.append(f"slide {i}: tipo '{tipo}' desconhecido (válidos: {', '.join(sorted(TIPOS))})")
            continue
        if not (s.get("alt") or "").strip():
            erros.append(f"slide {i}: falta 'alt' (texto alternativo)")
        textos = textos_do_slide(s)
        if tipo == "cta" and usa_palavra and cta_redundante(s, palavra):
            textos = [t for t in textos if t != s.get("texto")]
        marcas = sum(t.count("*") // 2 for t in textos)
        if tipo == "cta" and usa_palavra and marcas:
            erros.append(f"slide {i}: o CTA de palavra já usa o lime no botão; tire o *destaque* do texto")
        elif marcas > 1:
            erros.append(f"slide {i}: {marcas} palavras em lime; no máximo 1 por slide")
        if tipo in COM_IMAGEM and s.get("imagem"):
            arq = pasta / s["imagem"]
            if not arq.exists():
                erros.append(f"slide {i}: imagem não encontrada ({s['imagem']}); a etapa de vídeo ainda não entregou")
            else:
                try:
                    from PIL import Image
                    with Image.open(arq) as im:
                        w, h = im.size
                    if w < W or h < H * 0.9:
                        avisos.append(f"slide {i}: imagem {w}x{h} menor que 1080x1350; pode sair macia")
                except Exception as e:  # noqa: BLE001
                    erros.append(f"slide {i}: imagem ilegível ({s['imagem']}): {e}")
            if not s.get("rosto"):
                avisos.append(f"slide {i}: imagem sem 'rosto' declarado; a auditoria não confere texto sobre o rosto")
        if tipo == "capa_video":
            if i != 1:
                erros.append(f"slide {i}: 'capa_video' só vale no slide 1")
            clipe = pasta / s.get("clipe", CAPA_PADRAO["clipe"])
            if not clipe.exists():
                erros.append(f"slide {i}: clipe da capa não encontrado ({clipe.name}); a etapa 2 ainda não entregou")
            else:
                try:
                    w, h, d, _ = probe(clipe)
                    if w < W or h < H:
                        erros.append(f"slide {i}: clipe {w}x{h} menor que 1080x1350")
                    plano = plano_capa(s, d)
                    sc = dict(s, **plano)
                    L_, sai_, entra_, pronto_ = tempos_capa(sc)
                    if sai_ < 0.6:
                        erros.append(f"slide {i}: o título não cabe no clipe de {plano['_clipe_s']:.1f} s (ele sai e entra de novo); encurte o título")
                except ErroCarrossel as e:
                    erros.append(f"slide {i}: {e}")
                except Exception as e:  # noqa: BLE001
                    erros.append(f"slide {i}: clipe ilegível ({clipe.name}): {e}")
            if not s.get("rosto"):
                avisos.append(f"slide {i}: clipe sem 'rosto' declarado; a auditoria não confere texto sobre o rosto")
            if len(sem_marca(s.get("titulo", "")).split()) > 6 and not s.get("capa_viral"):
                erros.append(f"a capa tem mais de 6 palavras")
        if tipo == "capa" and not s.get("imagem"):
            avisos.append("capa sem imagem: sai só tipografia")
        if tipo in ("lista", "recap") and not s.get("itens"):
            erros.append(f"slide {i}: '{tipo}' sem 'itens'")
        if tipo in ("gancho", "conversa", "ponto", "lista", "recap", "antes_depois", "numero") and not (s.get("titulo") or s.get("numero")):
            erros.append(f"slide {i}: falta 'titulo'")
        if tipo == "cena" and not (s.get("citacao") or s.get("titulo")):
            erros.append(f"slide {i}: 'cena' sem 'citacao'")
    return erros, avisos


# ---------------------------------------------------------------- vídeo da capa
def probe(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                        "-of", "json", str(arq)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = json.loads(r.stdout or "{}")
    st = (j.get("streams") or [{}])[0]
    num, den = (st.get("r_frame_rate") or "0/1").split("/")
    return int(st["width"]), int(st["height"]), float(j["format"]["duration"]), float(num) / float(den or 1)


def plano_capa(c, d):
    """Clipe a velocidade natural (sem câmera lenta) + último quadro preso de 0,6 a 1,0 s. Total de 3,6 a 4,0 s.
    Devolve {'_clipe_s', '_segurar', 'duracao'}."""
    if d < CLIPE_MIN - 0.02:
        raise ErroCarrossel(f"clipe de {d:.1f} s curto demais (mínimo {CLIPE_MIN:.1f} s: até {SEGURAR_MAX:.1f} s de quadro preso fecham {DUR_MIN:.1f} s)")
    usa = min(d, CLIPE_MAX)
    seg = float(c["segurar"]) if c.get("segurar") is not None else max(SEGURAR_MIN, DUR_MIN - usa)
    if not SEGURAR_MIN - 1e-6 <= seg <= SEGURAR_MAX + 1e-6:
        raise ErroCarrossel(f"'segurar' {seg:.2f} s fora de {SEGURAR_MIN}–{SEGURAR_MAX} s")
    L = usa + seg
    if L > DUR_MAX + 1e-6:
        usa = DUR_MAX - seg
        L = DUR_MAX
    return {"_clipe_s": round(usa, 3), "_segurar": round(seg, 3), "duracao": round(L, 3)}


def tempos_capa(c):
    """Mesmo cálculo do motor (window.tempos). O vídeo abre com o título inteiro; o título sai, entra de novo palavra por
    palavra e fica resolvido ANTES de o clipe acabar; o último quadro fica preso com o título inteiro."""
    L = float(c["duracao"])
    fim_clipe = float(c.get("_clipe_s", L))
    n = len(sem_marca(c.get("titulo", "")).split())
    dur_entrada = 0.75 + (n - 1) * 0.11 + 0.5
    sai = float(c["saida_em"]) if c.get("saida_em") is not None else min(1.2, fim_clipe - 0.05 - dur_entrada)
    entra = sai + 0.75
    pronto = entra + (n - 1) * 0.11 + 0.5
    return L, sai, entra, pronto


def janelas_paradas(c):
    """Trechos com o título inteiro parado: do começo até sair, e de 'pronto' até o fim."""
    L, sai, entra, pronto = tempos_capa(c)
    return [(0.0, sai - 0.05), (pronto + 0.05, L - 0.15)]


def t_forte(c):
    """Instante usado na auditoria da capa: o 1º quadro (título inteiro, é o que o grid mostra)."""
    return float(c.get("quadro_forte", 0.0))


def escolher_quadro_forte(c, mp4, destino):
    """slide-01.png = o quadro mais nítido no rosto entre os trechos com o título inteiro parado
    (ou o 'quadro_forte' do carrossel.json). Nitidez = variância das bordas no retângulo do rosto."""
    from PIL import Image, ImageFilter, ImageStat
    if c.get("quadro_forte") is not None:
        cands = [float(c["quadro_forte"])]
    else:
        cands = []
        for a, b in janelas_paradas(c):
            if b > a:
                cands += [round(a + k * (b - a) / 3, 3) for k in range(4)]
    melhor = None
    tmpd = Path(tempfile.mkdtemp(prefix="cm-quadro-"))
    try:
        for t in cands:
            f = tmpd / f"q{t:.3f}.png"
            r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", str(f)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0 or not f.exists():
                raise ErroCarrossel("não consegui tirar o quadro da miniatura: " + r.stderr.strip()[-300:])
            with Image.open(f) as im:
                x, y, w, h = c.get("rosto") or [0, 0, W, H // 2]
                nit = ImageStat.Stat(im.convert("L").crop((x, y, x + w, y + h)).filter(ImageFilter.FIND_EDGES)).var[0]
            if melhor is None or nit > melhor[0]:
                melhor = (nit, t, f)
        shutil.copyfile(melhor[2], destino)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    return melhor[1]


GRADACAO = {   # eq do ffmpeg, no espírito do CSS das fotos
    "noite": "eq=contrast=1.06:saturation=0.82:brightness=-0.012:gamma=0.98",
    "manha": "eq=contrast=1.04:saturation=0.86:brightness=-0.006",
    "neutra": "eq=contrast=1.03:saturation=0.9",
}


def compor_capa_video(c, pasta, quadros, saida_tmp):
    """Clipe 9:16 a velocidade natural → recorte central 4:5 + gradação + último quadro preso (0,6–1,0 s) + camada do título.
    Se o app repetir o vídeo, há um corte seco do último para o primeiro quadro (decisão da operação).
    Grava slide-01.mp4 (H.264, 30 fps, AAC mudo) e slide-01.png (quadro forte)."""
    clipe = pasta / c.get("clipe", CAPA_PADRAO["clipe"])
    L, usa, seg = float(c["duracao"]), float(c["_clipe_s"]), float(c["_segurar"])
    cadeia = [f"trim=start=0:duration={usa}", "setpts=PTS-STARTPTS", f"fps={FPS_VIDEO}"]
    dy = int(c.get("recorte_y", 0))       # px (no 1080 de largura) para descer (+) ou subir (−) o recorte
    cadeia += [f"scale=w='if(gt(a,{W}/{H}),-2,{W})':h='if(gt(a,{W}/{H}),{H},-2)':flags=lanczos",
               f"crop={W}:{H}:(iw-{W})/2:max(0\,min(ih-{H}\,(ih-{H})/2+{dy}))",
               GRADACAO.get(c.get("gradacao", "noite"), GRADACAO["noite"]), "setsar=1",
               f"tpad=stop_mode=clone:stop_duration={seg + 0.2:.3f}"]
    fc = (f"[0:v]{','.join(cadeia)}[base];"
          f"[1:v]format=rgba[top];[base][top]overlay=format=auto:shortest=1,format=yuv420p[v]")
    mp4 = saida_tmp / "slide-01.mp4"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(clipe),
           "-framerate", str(FPS_VIDEO), "-i", str(quadros / "q%04d.png"),
           "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
           "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
           "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-r", str(FPS_VIDEO), "-g", str(FPS_VIDEO), "-keyint_min", str(FPS_VIDEO), "-sc_threshold", "0",
           "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", f"{L:.3f}", "-movflags", "+faststart", str(mp4)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise ErroCarrossel("ffmpeg da capa falhou: " + r.stderr.strip()[-400:])
    tf = escolher_quadro_forte(c, mp4, saida_tmp / "slide-01.png")
    vw, vh, vd, vf = probe(mp4)
    log(f"capa em vídeo: {vw}x{vh}, {vd:.2f} s ({usa:.2f} s de clipe a velocidade natural + {seg:.2f} s de último quadro preso), "
        f"{vf:.0f} fps, {mp4.stat().st_size / 1e6:.1f} MB; quadro da miniatura em {tf:.2f} s; se o app repetir, corte seco no fim")
    return tf


# ---------------------------------------------------------------- render
def montar_pagina(dados, pasta, tmp):
    plano = json.loads(json.dumps(dados))
    plano["palavra_cta"] = (dados.get("palavra_cta") or "").upper()
    for s in plano["slides"]:
        if s.get("tipo") in COM_IMAGEM and s.get("imagem"):
            s["_src"] = (pasta / s["imagem"]).resolve().as_uri()
    (tmp / "plano.js").write_text("window.PLANO = " + json.dumps(plano, ensure_ascii=False) + ";\n", encoding="utf-8")
    css = (MOTOR / "carrossel.css").resolve().as_uri()
    js = (MOTOR / "carrossel.js").resolve().as_uri()
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Carrossel</title>
<link rel="stylesheet" href="{css}"></head><body>
<script src="plano.js"></script><script src="{js}"></script></body></html>"""
    pagina = tmp / "pagina.html"
    pagina.write_text(html, encoding="utf-8")
    return pagina


def folha_de_contato(pngs, destino):
    from PIL import Image
    n = len(pngs)
    cols = 5 if n in (9, 10) else 4
    linhas = -(-n // cols)
    tw, th, gap = 432, 540, 32
    folha = Image.new("RGB", (cols * tw + (cols + 1) * gap, linhas * th + (linhas + 1) * gap), (19, 20, 18))
    for k, p in enumerate(pngs):
        with Image.open(p) as im:
            t = im.convert("RGB").resize((tw, th), Image.LANCZOS)
        folha.paste(t, (gap + (k % cols) * (tw + gap), gap + (k // cols) * (th + gap)))
    folha.save(destino, "JPEG", quality=90)


def renderizar_em(pasta, saida_tmp, ignorar_auditoria=False):
    """Renderiza o carrossel da pasta e grava TODAS as saídas em saida_tmp (nada na pasta do post)."""
    LOG.clear()
    pasta = Path(pasta)
    j = pasta / "carrossel.json"
    if not j.exists():
        raise ErroCarrossel("falta carrossel.json na pasta do post")
    try:
        dados = json.loads(j.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ErroCarrossel(f"carrossel.json inválido: {e}")
    enriquecer(dados, pasta)
    erros, avisos = validar(dados, pasta)
    for a in avisos:
        log("aviso: " + a)
    if erros:
        raise ErroCarrossel("; ".join(erros))
    n = len(dados["slides"])
    cta = dados["slides"][-1]
    log(f"carrossel {dados.get('id', pasta.name)}: {n} slides, CTA " + (f"palavra '{cta.get('palavra') or dados.get('palavra_cta')}'" if cta.get("palavra") or cta.get("variante") == "palavra" else f"salva: '{cta.get('texto') or cta.get('titulo') or 'Salva pra fazer esta semana'}'"))

    livre, nuc = maquina()
    log(f"máquina: {nuc} núcleos, ~{livre:.1f} GB de memória disponível" if livre else f"máquina: {nuc} núcleos")
    if livre is not None and livre < MEM_MIN_GB:
        raise ErroCarrossel(f"memória livre baixa ({livre:.1f} GB); feche programas e tente de novo")

    saida_tmp = Path(saida_tmp)
    saida_tmp.mkdir(parents=True, exist_ok=True)
    trab = Path(tempfile.mkdtemp(prefix="cm-carrossel-"))
    try:
        if dados["slides"][0].get("tipo") == "capa_video":
            c0 = dados["slides"][0]
            c0.update(plano_capa(c0, probe(pasta / c0.get("clipe", CAPA_PADRAO["clipe"]))[2]))
            L_, sai_, entra_, pronto_ = tempos_capa(c0)
            c0["_sai"] = round(sai_, 3)
        pagina = montar_pagina(dados, pasta, trab)
        aud_json = trab / "auditoria.json"
        cfg = trab / "cfg.json"
        conf = {"html": pagina.as_uri(), "pasta": str(saida_tmp), "auditoria_json": str(aud_json)}
        capa = dados["slides"][0]
        video = capa.get("tipo") == "capa_video"
        if video:
            conf["video"] = {"slide": 0, "fps": FPS_VIDEO, "duracao": float(capa["duracao"]),
                             "t_forte": t_forte(capa), "pasta_quadros": str(trab / "quadros"), "auditoria_json": str(trab / "aud-video.json")}
        cfg.write_text(json.dumps(conf), encoding="utf-8")
        with Trava():
            log("render: Chrome headless, perfil temporário")
            r = subprocess.run(["node", str(MOTOR / "render.js"), str(cfg)], capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                raise ErroCarrossel("render falhou: " + (r.stderr or r.stdout).strip()[-500:])
            aud = json.loads(aud_json.read_text(encoding="utf-8"))
            if video:
                av = json.loads((trab / "aud-video.json").read_text(encoding="utf-8"))
                av["tipo"] = "capa_video"
                aud[0] = av            # a auditoria da capa vale no quadro forte, com o título inteiro
                compor_capa_video(capa, pasta, trab / "quadros", saida_tmp)
    finally:
        shutil.rmtree(trab, ignore_errors=True)

    from PIL import Image
    pngs = sorted(saida_tmp.glob("slide-*.png"))
    if len(pngs) != n:
        raise ErroCarrossel(f"o render gravou {len(pngs)} slides, esperado {n}")
    for p in pngs:
        with Image.open(p) as im:
            if im.size != (W, H):
                raise ErroCarrossel(f"{p.name} saiu {im.size[0]}x{im.size[1]}, esperado {W}x{H}")
    mini = saida_tmp / "miniaturas"
    mini.mkdir(exist_ok=True)
    for p in pngs:
        with Image.open(p) as im:
            im.convert("RGB").resize((360, 450), Image.LANCZOS).save(mini / (p.stem + ".jpg"), "JPEG", quality=88)
    folha_de_contato(pngs, saida_tmp / "carrossel-folha.jpg")

    alt = [f"Slide {i:02d}/{n:02d} ({s['tipo']}): {s['alt'].strip()}" for i, s in enumerate(dados["slides"], 1)]
    (saida_tmp / "alt-text.txt").write_text("\n\n".join(alt) + "\n", encoding="utf-8")
    (saida_tmp / "carrossel-auditoria.json").write_text(json.dumps(aud, ensure_ascii=False, indent=1), encoding="utf-8")

    graves = []
    for a in aud:
        lime = len(a["lime"])
        log(f"slide {a['slide']:02d} {a['tipo']:<12} lime={lime}  problemas={len(a['problemas'])}  avisos={len(a['avisos'])}")
        for p in a["problemas"]:
            log(f"   PROBLEMA: {p}")
            graves.append(f"slide {a['slide']}: {p}")
        for p in a["avisos"]:
            log(f"   aviso: {p}")
    if graves and not ignorar_auditoria:
        (saida_tmp / "carrossel-log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
        raise ErroCarrossel("auditoria reprovou: " + "; ".join(graves[:4]) + (" …" if len(graves) > 4 else ""))
    log(f"ok: {n} slides, folha de contato e alt text gravados")
    (saida_tmp / "carrossel-log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    return n


def saidas_existentes(pasta):
    pasta = Path(pasta)
    out = sorted(pasta.glob("slide-[0-9][0-9].png")) + sorted(pasta.glob("slide-[0-9][0-9].mp4"))
    out += [pasta / f for f in SAIDAS_FIXAS if (pasta / f).exists()]
    if (pasta / "miniaturas").is_dir():
        out.append(pasta / "miniaturas")
    return out


def publicar(saida_tmp, pasta):
    """Copia as saídas para a pasta do post. Nunca sobrescreve: o que existia vai para historico/carrossel-AAAAMMDD-HHMMSS/."""
    pasta, saida_tmp = Path(pasta), Path(saida_tmp)
    antigas = saidas_existentes(pasta)
    if antigas:
        dest = pasta / "historico" / f"carrossel-{dt.datetime.now():%Y%m%d-%H%M%S}"
        dest.mkdir(parents=True, exist_ok=True)
        for a in antigas:
            os.replace(a, dest / a.name)
        log(f"saída anterior guardada em historico/{dest.name}/")
    # a folha de contato vai por último: quem vigia a pasta só a vê quando os slides já estão lá
    for item in sorted(saida_tmp.iterdir(), key=lambda x: (x.name == "carrossel-folha.jpg", x.name)):
        alvo = pasta / item.name
        if item.is_dir():
            parcial = pasta / (item.name + ".parcial")
            shutil.rmtree(parcial, ignore_errors=True)
            shutil.copytree(item, parcial)
            os.replace(parcial, alvo)
        else:
            parcial = pasta / (item.name + ".parcial")
            shutil.copyfile(item, parcial)
            os.replace(parcial, alvo)
    # o log final inclui a linha do histórico
    (pasta / "carrossel-log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Motor de carrossel (1080x1350)")
    ap.add_argument("pasta", help="pasta do post, ou o id DD-C-PALAVRA")
    ap.add_argument("--raiz-teste", help="com um id: raiz do projeto de teste")
    ap.add_argument("--validar", action="store_true")
    ap.add_argument("--ignorar-auditoria", action="store_true")
    ap.add_argument("--sem-imagens", action="store_true", help="com --validar: não exige as imagens (antes da etapa 3)")
    a = ap.parse_args()
    pasta = Path(a.pasta).resolve()
    if not pasta.is_dir() and re.fullmatch(r"\d{2}-C-[A-Z0-9]+", a.pasta):
        # aceita o id do card: Carrosséis/[1-5] - */DD-C-PALAVRA/ (ou Reels/[1-9] - */, na transição)
        import processar_job
        if a.raiz_teste:
            processar_job.RAIZ = Path(a.raiz_teste).resolve()
        achada = processar_job.pasta_do_post(a.pasta)
        if not achada:
            print(f"ERRO: pasta do carrossel {a.pasta} não encontrada em Carrosséis/ nem em Reels/")
            return 1
        pasta = achada
    if a.validar:
        dados = enriquecer(json.loads((pasta / "carrossel.json").read_text(encoding="utf-8")), pasta)
        erros, avisos = validar(dados, pasta)
        if a.sem_imagens:   # antes da etapa 3: só o formato, sem exigir os arquivos de imagem
            erros = [e for e in erros if "imagem não encontrada" not in e]
        cj = pasta / "cenas.json"
        if cj.exists():
            e2, a2 = validar_cenas(json.loads(cj.read_text(encoding="utf-8")), dados)
            erros += e2
            avisos += a2
        for x in avisos:
            print("aviso: " + x)
        for x in erros:
            print("ERRO: " + x)
        return 1 if erros else 0
    tmp = Path(tempfile.mkdtemp(prefix="cm-carrossel-saida-"))
    try:
        renderizar_em(pasta, tmp, ignorar_auditoria=a.ignorar_auditoria)
        publicar(tmp, pasta)
    except ErroCarrossel as e:
        print("ERRO: " + str(e))
        log_tmp = tmp / "carrossel-log.txt"
        if log_tmp.exists():
            print(f"(log da tentativa: {log_tmp})")
            return 1
        shutil.rmtree(tmp, ignore_errors=True)
        return 1
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"pronto -> {pasta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
