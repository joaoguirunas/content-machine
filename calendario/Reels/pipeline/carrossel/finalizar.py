#!/usr/bin/env python3
"""Etapa 4 - Finalização do carrossel: confere os arquivos da Produção e monta o pacote de postagem.

  python3 finalizar.py DD-C-PALAVRA          acha a pasta (Carrosséis/[1-6] - */ ou Reels/[1-9] - */) e grava na pasta
  python3 finalizar.py <pasta-do-post>       o mesmo, direto numa pasta
  python3 finalizar.py … --raiz-teste PASTA  raiz do projeto de teste

Grava na pasta do post (o anterior vai para historico/finalizacao-AAAAMMDD-HHMMSS/):
  pacote-postagem.txt     ordem de upload, legenda final, hashtags, alt de cada slide, rótulo de IA, data e hora, CTA
  conferencia-folha.jpg   3 quadros da capa em vídeo (início, meio, fim) + todos os slides, com o nome do arquivo
  conferencia.txt         cada conferência feita, com o valor medido
Nada é publicado: o usuário posta na mão, pelo app.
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
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import renderizar  # noqa: E402
from renderizar import ErroCarrossel, W, H, probe, sem_marca  # noqa: E402

SAIDAS = ["pacote-postagem.txt", "conferencia-folha.jpg", "conferencia.txt"]
IMG_MAX_MB = 8          # limite de imagem da API de publicação do Instagram (ver CONTRATO.md); acima disso, comprimir
VID_MAX_MB = 100        # bem abaixo dos limites publicados; um clipe de 4 s fica perto de 8 MB


def ler_conteudo(raiz):
    p = Path(raiz) / "Reels" / "content-machine" / "conteudo.js"
    if not p.exists():
        return {}
    txt = re.sub(r"^\s*window\.\w+\s*=\s*", "", p.read_text(encoding="utf-8").strip()).rstrip(";")
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        return {}


def achar_post(conteudo, pid):
    def busca(o):
        if isinstance(o, dict):
            if o.get("id") == pid:
                return o
            for v in o.values():
                r = busca(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = busca(v)
                if r:
                    return r
        return None
    return busca(conteudo) or {}


def secao(md, titulo):
    m = re.search(r"^##\s+" + re.escape(titulo) + r"\s*$(.*?)(?=^##\s|\Z)", md, re.M | re.S)
    return m.group(1).strip() if m else ""


def legenda_do_roteiro(md):
    s = secao(md, "Legenda do post") or secao(md, "Legenda")
    if not s:
        return "", []
    s = re.sub(r"\*\*1ª linha visível:\*\*\s*", "", s)
    s = s.replace("**", "")
    tags = re.findall(r"(?<!\w)#[\wÀ-ú]+", s)
    linhas = [ln for ln in s.splitlines() if not re.fullmatch(r"\s*(#[\wÀ-ú]+\s*)+", ln)]
    return "\n".join(linhas).strip(), tags


def finalizar_em(pasta, tmp, raiz=None, job=None):
    pasta, tmp = Path(pasta), Path(tmp)
    raiz = Path(raiz or renderizar.AQUI.parents[2])
    log = []
    ok = lambda m: log.append("ok    " + m)          # noqa: E731
    falhas = []

    def falha(m):
        falhas.append(m)
        log.append("FALHA " + m)

    if not (pasta / "carrossel.json").exists():
        raise ErroCarrossel("falta carrossel.json na pasta do post")
    dados = json.loads((pasta / "carrossel.json").read_text(encoding="utf-8"))
    slides = dados["slides"]
    n = len(slides)
    pid = dados.get("id") or pasta.name
    video = slides[0].get("tipo") == "capa_video"

    # --- arquivos e medidas
    from PIL import Image
    for i in range(1, n + 1):
        p = pasta / f"slide-{i:02d}.png"
        if not p.exists():
            falha(f"falta {p.name}")
            continue
        with Image.open(p) as im:
            tam = im.size
        mb = p.stat().st_size / 1e6
        (ok if tam == (W, H) else falha)(f"{p.name}: {tam[0]}x{tam[1]} (esperado {W}x{H}), {mb:.1f} MB")
        if mb > IMG_MAX_MB:
            falha(f"{p.name}: {mb:.1f} MB passa de {IMG_MAX_MB} MB")
    if video:
        v = pasta / "slide-01.mp4"
        if not v.exists():
            falha("falta slide-01.mp4 (capa em vídeo)")
        else:
            w, h, d, fps = probe(v)
            info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,pix_fmt,sample_rate", "-of", "json", str(v)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            st = json.loads(info).get("streams", [])
            vc = next((s for s in st if s.get("codec_type") == "video"), {})
            ac = next((s for s in st if s.get("codec_type") == "audio"), {})
            mb = v.stat().st_size / 1e6
            (ok if (w, h) == (W, H) else falha)(f"slide-01.mp4: {w}x{h}")
            (ok if renderizar.DUR_MIN <= d <= renderizar.DUR_MAX + 0.05 else falha)(f"slide-01.mp4: {d:.2f} s (3,6 a 4,0 s; o Instagram pede pelo menos 3 s)")
            (ok if 23 <= fps <= 60 else falha)(f"slide-01.mp4: {fps:.0f} fps")
            (ok if vc.get("codec_name") == "h264" and vc.get("pix_fmt") == "yuv420p" else falha)(f"slide-01.mp4: vídeo {vc.get('codec_name')} {vc.get('pix_fmt')}")
            (ok if ac.get("codec_name") == "aac" and str(ac.get("sample_rate")) == "48000" else falha)(f"slide-01.mp4: áudio {ac.get('codec_name')} {ac.get('sample_rate')} Hz (faixa muda)")
            (ok if mb <= VID_MAX_MB else falha)(f"slide-01.mp4: {mb:.1f} MB")
            head = open(v, "rb").read(4096)
            (ok if head.find(b"moov") != -1 and (head.find(b"mdat") == -1 or head.find(b"moov") < head.find(b"mdat")) else falha)("slide-01.mp4: moov no início do arquivo (faststart)")
    for f in ("alt-text.txt", "carrossel-folha.jpg"):
        (ok if (pasta / f).exists() else falha)(f"{f} presente")
    for i, s in enumerate(slides, 1):
        (ok if (s.get("alt") or "").strip() else falha)(f"slide {i:02d}: alt preenchido")
    aud_p = pasta / "carrossel-auditoria.json"
    if aud_p.exists():
        aud = json.loads(aud_p.read_text(encoding="utf-8"))
        prob = sum(len(a.get("problemas", [])) for a in aud)
        (ok if prob == 0 else falha)(f"auditoria da Produção: {prob} problema(s)")
    else:
        falha("falta carrossel-auditoria.json (a Produção não terminou?)")

    # --- legenda, data e hora
    post = achar_post(ler_conteudo(raiz), pid)
    md_rel = dados.get("roteiro_fonte") or post.get("roteiro") or ""
    md = (raiz / md_rel).read_text(encoding="utf-8") if md_rel and (raiz / md_rel).exists() else ""
    legenda, tags = legenda_do_roteiro(md)
    (ok if legenda else falha)(f"legenda lida de {md_rel or '(roteiro não indicado)'}")
    pub = post.get("publicacao") or dados.get("publicacao") or {}
    quando = f"{pub.get('data', '?')} às {pub.get('hora', '?')}" if pub else "a definir (sem 'publicacao' em conteudo.js)"
    if not pub:
        log.append("aviso data e hora de publicação não encontradas em conteudo.js")
    cta = slides[-1]
    cta_txt = "salva" if not (cta.get("palavra") or cta.get("variante") == "palavra") else f"palavra {cta.get('palavra') or dados.get('palavra_cta')}"

    if falhas:
        (tmp / "conferencia.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
        raise ErroCarrossel("; ".join(falhas[:4]) + (" …" if len(falhas) > 4 else ""))

    # --- pacote de postagem
    ordem = []
    for i in range(1, n + 1):
        arq = "slide-01.mp4" if (i == 1 and video) else f"slide-{i:02d}.png"
        ordem.append(f"  {i:02d}. {arq}" + ("   (vídeo da capa; a miniatura do grid é o primeiro quadro ou a capa escolhida no app: ver nota)" if i == 1 and video else ""))
    alts = [f"  {i:02d}. {s['alt'].strip()}" for i, s in enumerate(slides, 1)]
    t = [
        f"PACOTE DE POSTAGEM · {pid}",
        f"gerado em {dt.datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"PUBLICAR EM: {quando}",
        "FORMATO: carrossel 4:5 (1080x1350), " + (f"{n} itens: 1 vídeo + {n - 1} fotos" if video else f"{n} fotos"),
        f"CTA: {cta_txt} (CTA único, no último slide; nenhuma palavra de DM)",
        "RÓTULO DE IA: ligar (imagens com atores gerados por IA)",
        "",
        "ORDEM DE UPLOAD (selecionar nesta ordem no app):",
        *ordem,
        "",
        "LEGENDA (copiar sem mudar):",
        legenda,
        "",
        "HASHTAGS:",
        "  " + (" ".join(tags) if tags else "(nenhuma no roteiro)"),
        "",
        "TEXTO ALTERNATIVO (Configurações avançadas > Escrever texto alternativo, um por foto):",
        *alts,
    ]
    if video:
        t += ["",
              "NOTAS DA CAPA EM VÍDEO:",
              "  - O app recorta o carrossel inteiro pela proporção do primeiro item: confira que está em 4:5 (sem barras) antes de seguir.",
              "  - O texto alternativo do item 01 (vídeo) talvez não tenha campo no app; se não tiver, ele já está descrito na legenda.",
              "  - slide-01.png é o quadro forte do vídeo, com o título inteiro: se o app pedir uma capa, use esse quadro.",
              "  - PLANO B: se o app recusar o vídeo como primeiro item (ou a miniatura sair ruim), poste só fotos: slide-01.png no lugar do slide-01.mp4.",
              "  - Primeiro post com vídeo: anotar se o app aceitou o vídeo em 4:5 como 1º item, qual quadro virou miniatura e se o vídeo repete (corte seco no fim é aceito)."]
    (tmp / "pacote-postagem.txt").write_text("\n".join(t) + "\n", encoding="utf-8")

    # --- folha de conferência
    from PIL import ImageDraw
    tw, th, gap, rot = 324, 405, 24, 32
    itens = []
    if video:
        d = probe(pasta / "slide-01.mp4")[2]
        tmpd = Path(tempfile.mkdtemp(prefix="cm-conf-"))
        for nome, tt in (("video inicio", 0.0), ("video meio", d / 2), ("video fim", max(0, d - 0.05))):
            f = tmpd / f"{nome}.png"
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{tt:.3f}", "-i", str(pasta / "slide-01.mp4"), "-frames:v", "1", str(f)])
            itens.append((f"slide-01.mp4 - {nome} ({tt:.1f} s)", f))
    itens += [(f"slide-{i:02d}.png", pasta / f"slide-{i:02d}.png") for i in range(1, n + 1)]
    cols = 4 if len(itens) <= 8 else 6 if len(itens) > 10 else 5
    linhas = -(-len(itens) // cols)
    folha = Image.new("RGB", (cols * tw + (cols + 1) * gap, linhas * (th + rot) + (linhas + 1) * gap), (19, 20, 18))
    dr = ImageDraw.Draw(folha)
    for k, (nome, f) in enumerate(itens):
        x, y = gap + (k % cols) * (tw + gap), gap + (k // cols) * (th + rot + gap)
        with Image.open(f) as im:
            folha.paste(im.convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        dr.text((x, y + th + 8), nome, fill=(167, 172, 165))
    folha.save(tmp / "conferencia-folha.jpg", "JPEG", quality=88)
    if video:
        shutil.rmtree(tmpd, ignore_errors=True)
    log.append(f"ok    pacote-postagem.txt e conferencia-folha.jpg gravados ({len(itens)} quadros na folha)")
    (tmp / "conferencia.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    return True


def publicar(tmp, pasta):
    """Nunca sobrescreve: o pacote anterior vai para historico/finalizacao-AAAAMMDD-HHMMSS/. O pacote vai por último."""
    pasta, tmp = Path(pasta), Path(tmp)
    antigas = [pasta / f for f in SAIDAS if (pasta / f).exists()]
    if antigas:
        dest = pasta / "historico" / f"finalizacao-{dt.datetime.now():%Y%m%d-%H%M%S}"
        dest.mkdir(parents=True, exist_ok=True)
        for a in antigas:
            os.replace(a, dest / a.name)
    for nome in sorted(os.listdir(tmp), key=lambda x: x == "pacote-postagem.txt"):
        parcial = pasta / (nome + ".parcial")
        shutil.copyfile(tmp / nome, parcial)
        os.replace(parcial, pasta / nome)


def main():
    ap = argparse.ArgumentParser(description="Finalização do carrossel: conferência + pacote de postagem")
    ap.add_argument("post", help="pasta do post ou id DD-C-PALAVRA")
    ap.add_argument("--raiz-teste")
    a = ap.parse_args()
    raiz = Path(a.raiz_teste).resolve() if a.raiz_teste else renderizar.AQUI.parents[2]
    pasta = Path(a.post).resolve()
    if not pasta.is_dir():
        import processar_job
        processar_job.RAIZ = raiz
        pasta = processar_job.pasta_do_post(a.post, "job-finalizacao.json")
        if not pasta:
            print(f"ERRO: pasta do carrossel {a.post} não encontrada")
            return 1
    tmp = Path(tempfile.mkdtemp(prefix="cm-finalizacao-"))
    try:
        finalizar_em(pasta, tmp, raiz=raiz)
        publicar(tmp, pasta)
    except ErroCarrossel as e:
        print("ERRO: " + str(e))
        c = tmp / "conferencia.txt"
        if c.exists():
            print(c.read_text(encoding="utf-8"))
        shutil.rmtree(tmp, ignore_errors=True)
        return 1
    shutil.rmtree(tmp, ignore_errors=True)
    print((pasta / "conferencia.txt").read_text(encoding="utf-8"))
    print(f"pronto -> {pasta / 'pacote-postagem.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
