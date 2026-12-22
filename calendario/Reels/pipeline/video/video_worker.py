#!/usr/bin/env python3
"""Ajudante local da etapa "3 - Video" (so biblioteca padrao + ffmpeg/ffprobe).

NAO gera video e NAO chama nenhum conector. So faz o trabalho de arquivo:

  listar [--formato reel|carrossel]   jobs job-video.json com status pendente
  proximo [--formato ...]      so o primeiro pendente (sem job: sai com codigo 1)
  prompt  DD-PALAVRA           prompts de imagem e de video do Reel (JSON na saida)
  marcar  DD-PALAVRA STATUS    fazendo | pronto | erro  [--mensagem "..."]
  validar ARQUIVO.mp4          confere vertical, duracao >= 3 s (so leitura)
  finalizar DD-PALAVRA BRUTO   valida o mp4 baixado e grava a saida do job
                               (corta para 3 s se vier maior, sem audio)
  pasta   DD-PALAVRA           imprime a pasta atual do Reel
  esperar [--intervalo 20] [--formato ...]  plantao: fica rodando ate aparecer job pendente

Pastas = colunas do kanban. A pasta do Reel fica em Reels/<N - Coluna>/DD-PALAVRA/
e MUDA de coluna junto com o card. Por isso este script acha a pasta pelo id
(Reels/[1-9] - */DD-PALAVRA/) toda vez que le ou grava, e nunca guarda o caminho
entre passos. `saida` do job e um nome de arquivo dentro dela (ex.: broll.mp4).
So trabalha em job cuja etapa bate com a etapa do card em
Reels/content-machine/producao.js.
Carrossel (id DD-C-PALAVRA): pasta em Carrosséis/[1-5] - */ (ao lado de Reels/; na
transicao tambem em Reels/[1-9] - */) e etapa "imagens" (Reel: "video").

Opcoes globais: --raiz CAMINHO (raiz do projeto; padrao: tres pastas acima
deste arquivo) e --reels CAMINHO (pasta com as colunas; padrao: <raiz>/Reels).
Os testes usam essas opcoes para nao tocar na pasta real.

Regras do FILA.md respeitadas: so pega job pendente; escreve o job inteiro
via .tmp + rename; mantem os outros campos (inclusive _entrada_ts); nunca
sobrescreve arquivo existente; pronto so se o arquivo de saida existir.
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
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

DURACAO_S = 3.0
TOL = 0.05  # tolerancia de duracao em segundos
ID_RE = re.compile(r"^\d{2}-(?:C-)?[A-Z0-9]+$")  # Reel: DD-PALAVRA; carrossel: DD-C-PALAVRA


def agora():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def die(msg, code=1):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(code)


def pastas(args):
    raiz = Path(args.raiz) if args.raiz else Path(__file__).resolve().parents[3]
    reels = Path(args.reels) if args.reels else raiz / "Reels"
    return raiz, reels


def eh_carrossel(rid):
    return "-C-" in rid


def arvores(reels, rid):
    """Onde a pasta do post pode estar. Reel: Reels/[1-9] - */. Carrossel: Carrosseis/[1-5] - */
    (ao lado de Reels/) e, durante a transicao, tambem Reels/[1-9] - */."""
    achadas = []
    if eh_carrossel(rid):
        achadas += sorted((reels.parent / "Carrosséis").glob("[1-5] - */" + rid))
    achadas += sorted(reels.glob("[1-9] - */" + rid))
    return [p for p in achadas if p.is_dir()]


def pasta_reel(reels, rid):
    """Pasta do post, procurada pelo id TODA vez (ela muda de coluna junto com o card)."""
    achadas = arvores(reels, rid)
    if len(achadas) != 1:
        onde = "Carrosséis/[1-5] - */ e Reels/[1-9] - */" if eh_carrossel(rid) else "Reels/[1-9] - */"
        die(f"esperava 1 pasta {rid} em {onde}, achei {len(achadas)}")
    return achadas[0]


def etapa_ok(reels, rid):
    """True se o card esta na etapa deste worker: Reel = video; carrossel = imagens
    (na transicao, o carrossel ainda pode estar como video)."""
    e = etapa_do_card(reels, rid)
    return e in ("imagens", "video") if eh_carrossel(rid) else e == "video"


def etapa_do_card(reels, rid):
    """Etapa do card em content-machine/producao.js (None se nao achar)."""
    try:
        t = (reels / "content-machine" / "producao.js").read_text(encoding="utf-8")
        return json.loads(t[t.index("{"):t.rindex("}") + 1]).get("itens", {}).get(rid, {}).get("etapa")
    except Exception:
        return None


def formato_do_job(rid, job):
    """'carrossel' se o id e DD-C-PALAVRA ou entrada.formato diz carrossel; senao 'reel'."""
    f = (job.get("entrada") or {}).get("formato")
    return "carrossel" if eh_carrossel(rid) or f == "carrossel" else "reel"


def pendentes(reels, formato=None):
    """Jobs de video pendentes cuja etapa bate com a etapa do card.
    `formato` ('reel' ou 'carrossel') filtra; None = todos.
    Reels em Reels/[1-9] - */; carrosseis em Carrosséis/[1-5] - */ (e, na transicao, em Reels/)."""
    achados = []
    vistos = set()
    caminhos = sorted((reels.parent / "Carrosséis").glob("[1-5] - */*/job-video.json")) \
        + sorted(reels.glob("[1-9] - */*/job-video.json"))
    for jp in sorted(caminhos, key=lambda p: p.parent.name):
        rid = jp.parent.name
        if rid in vistos or not ID_RE.match(rid):
            continue
        # Reel dentro da arvore de carrosseis nao e do meu fluxo
        if not eh_carrossel(rid) and "Carrosséis" in jp.parts:
            continue
        try:
            j = ler_job(jp)
        except Exception as e:  # job quebrado nao derruba a listagem
            print(f"AVISO: {jp}: {e}", file=sys.stderr)
            continue
        if formato and formato_do_job(rid, j) != formato:
            continue
        if j.get("status") == "pendente" and etapa_ok(reels, rid):
            vistos.add(rid)
            achados.append((rid, j))
    return achados


def checar_id(rid):
    if not ID_RE.match(rid):
        die(f"id invalido: {rid!r} (esperado DD-PALAVRA ou DD-C-PALAVRA, ex.: 21-ATENDE ou 22-C-PLANILHA)")


def ler_job(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def gravar_job(path, job):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def caminho_job(reels, rid):
    return pasta_reel(reels, rid) / "job-video.json"


def resolver(reels, rid, nome):
    """`saida` e um nome de arquivo dentro da pasta do Reel. A pasta e procurada de novo a cada chamada."""
    if not nome or "/" in nome or "\\" in nome or nome.startswith("."):
        die(f"`saida` deve ser so um nome de arquivo dentro da pasta do Reel, veio {nome!r}")
    return pasta_reel(reels, rid) / nome


# ---------- ffprobe ----------
def sondar(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
         "-show_format", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise ValueError(f"ffprobe nao leu o arquivo: {r.stderr.strip()[:200]}")
    d = json.loads(r.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        raise ValueError("arquivo sem faixa de video")
    w, h = int(v["width"]), int(v["height"])
    # rotacao em metadados (celular): troca largura e altura
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    dur = v.get("duration")
    if dur in (None, "N/A"):
        dur = d.get("format", {}).get("duration")
    dur = float(dur) if dur not in (None, "N/A") else 0.0
    tem_audio = any(s.get("codec_type") == "audio" for s in d["streams"])
    return {"largura": w, "altura": h, "duracao": dur, "audio": tem_audio,
            "codec": v.get("codec_name")}


def checar(info):
    """Devolve lista de problemas. Audio nunca e problema."""
    probs = []
    if info["altura"] <= info["largura"]:
        probs.append(f"nao e vertical ({info['largura']}x{info['altura']})")
    else:
        razao = info["largura"] / info["altura"]
        if abs(razao - 9 / 16) > 0.03:
            probs.append(f"proporcao {razao:.3f} longe de 9:16 (0.5625)")
    if info["duracao"] + TOL < DURACAO_S:
        probs.append(f"duracao {info['duracao']:.2f}s menor que {DURACAO_S:.0f}s")
    return probs


# ---------- comandos ----------
def cmd_listar(args):
    raiz, prod = pastas(args)
    achados = pendentes(prod, args.formato)
    if args.json:
        print(json.dumps([{"reel": r, "saida": j.get("saida"),
                           "job": str(caminho_job(prod, r))} for r, j in achados],
                         ensure_ascii=False, indent=2))
    else:
        if not achados:
            print("Nenhum job de video pendente.")
        for r, j in achados:
            print(f"{r}\t{j.get('saida')}")
    return 0


def cmd_prompt(args):
    raiz, _ = pastas(args)
    checar_id(args.reel)
    arq = Path(__file__).resolve().parent / f"prompt-{args.reel}.md"
    if not arq.exists():
        die(f"nao existe {arq}")
    t = arq.read_text(encoding="utf-8")

    def bloco(prefixo):
        m = re.search(rf"## {re.escape(prefixo)}[^\n]*\n\s*```\n(.*?)\n```", t, re.S)
        if not m:
            die(f"secao '{prefixo}' nao encontrada em {arq.name}")
        return m.group(1).strip()

    print(json.dumps({"reel": args.reel,
                      "prompt_imagem": bloco("Prompt de imagem"),
                      "prompt_negativo_imagem": bloco("Prompt negativo de imagem"),
                      "prompt_video": bloco("Prompt de v"),
                      "prompt_negativo_video": bloco("Prompt negativo de v")},
                     ensure_ascii=False, indent=2))
    return 0


TRANSICOES = {"pendente": {"fazendo"}, "fazendo": {"pronto", "erro"}}


def cmd_marcar(args):
    raiz, prod = pastas(args)
    checar_id(args.reel)
    jp = caminho_job(prod, args.reel)
    if not jp.exists():
        die(f"job nao encontrado: {jp}")
    job = ler_job(jp)
    atual = job.get("status")
    if args.status not in TRANSICOES.get(atual, set()):
        die(f"transicao nao permitida: {atual} -> {args.status} "
            "(so pendente->fazendo e fazendo->pronto/erro)")
    if args.status in ("fazendo", "pronto") and not etapa_ok(prod, args.reel):
        die("o card nao esta na etapa deste worker (video; carrossel: imagens) em producao.js; nao processo este job (o painel cancela)")
    if args.status == "pronto":
        saida = resolver(prod, args.reel, job["saida"])
        if not saida.exists():
            die(f"nao marco pronto: a saida nao existe ({saida})")
    if args.status == "erro" and not args.mensagem:
        die("erro exige --mensagem curta em pt-BR")
    job["status"] = args.status
    if args.mensagem is not None:
        job["mensagem"] = args.mensagem
    elif args.status == "fazendo":
        job["mensagem"] = ""
    job["atualizado_em"] = agora()
    gravar_job(jp, job)
    print(f"{args.reel}: {atual} -> {args.status}")
    return 0


def cmd_validar(args):
    try:
        info = sondar(args.arquivo)
    except ValueError as e:
        print(f"INVALIDO: {e}")
        return 2
    probs = checar(info)
    print(json.dumps(info, ensure_ascii=False))
    if probs:
        print("INVALIDO: " + "; ".join(probs))
        return 2
    print("OK")
    return 0


def cmd_finalizar(args):
    raiz, prod = pastas(args)
    checar_id(args.reel)
    jp = caminho_job(prod, args.reel)
    if not jp.exists():
        die(f"job nao encontrado: {jp}")
    job = ler_job(jp)
    saida = resolver(prod, args.reel, job["saida"])
    bruto = Path(args.bruto)
    if not bruto.exists() and "/" not in args.bruto:
        bruto = pasta_reel(prod, args.reel) / args.bruto   # so o nome: procura dentro da pasta do Reel
    if not bruto.exists():
        die(f"arquivo bruto nao existe: {bruto}")
    if saida.exists():
        die(f"a saida ja existe e nao sera sobrescrita: {saida}")
    if bruto.resolve() == saida.resolve():
        die("o arquivo bruto precisa ter outro nome que a saida (ex.: broll-bruto.mp4)")
    try:
        info = sondar(bruto)
    except ValueError as e:
        print(f"INVALIDO: {e}")
        return 2
    probs = checar(info)
    if probs:
        print("INVALIDO: " + "; ".join(probs))
        return 2
    tmp = saida.with_name(saida.name + ".tmp.mp4")
    # Sempre re-codifica para 3,0 s exatos, sem audio (a etapa 4 mixa a narracao).
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(bruto), "-t", f"{DURACAO_S}",
           "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not tmp.exists():
        if tmp.exists():
            tmp.unlink()
        print(f"INVALIDO: ffmpeg falhou: {r.stderr.strip()[:300]}")
        return 2
    final = sondar(tmp)
    probs = checar(final)
    if probs or abs(final["duracao"] - DURACAO_S) > 0.15:
        tmp.unlink()
        print("INVALIDO: saida cortada nao passou: "
              + "; ".join(probs or [f"duracao {final['duracao']:.2f}s"]))
        return 2
    saida = resolver(prod, args.reel, job["saida"])    # a pasta pode ter mudado de coluna durante o corte
    os.replace(saida.with_name(saida.name + ".tmp.mp4"), saida)
    print(json.dumps({"saida": str(saida), **final}, ensure_ascii=False))
    print("OK")
    return 0


def cmd_proximo(args):
    """Imprime so o primeiro job pendente (id e saida); sem job, nao imprime nada e sai com 1."""
    raiz, prod = pastas(args)
    achados = pendentes(prod, args.formato)
    if not achados:
        return 1
    r, j = achados[0]
    print(f"{r}\t{j.get('saida')}")
    return 0


def cmd_pasta(args):
    raiz, prod = pastas(args)
    checar_id(args.reel)
    print(pasta_reel(prod, args.reel))
    return 0


def cmd_esperar(args):
    """Plantao sem prazo: so termina quando existe job de video pendente. Rode em segundo plano."""
    raiz, prod = pastas(args)
    while True:
        achados = pendentes(prod, args.formato)
        if achados:
            for r, j in achados:
                print(f"{r}\t{j.get('saida')}")
            return 0
        time.sleep(max(2, args.intervalo))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz")
    ap.add_argument("--reels")
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("listar")
    a.add_argument("--json", action="store_true")
    a.add_argument("--formato", choices=["reel", "carrossel"], help="so jobs desse formato (sem a flag: todos)")
    a.set_defaults(f=cmd_listar)
    a = sp.add_parser("prompt")
    a.add_argument("reel")
    a.set_defaults(f=cmd_prompt)
    a = sp.add_parser("marcar")
    a.add_argument("reel")
    a.add_argument("status", choices=["fazendo", "pronto", "erro"])
    a.add_argument("--mensagem")
    a.set_defaults(f=cmd_marcar)
    a = sp.add_parser("proximo")
    a.add_argument("--formato", choices=["reel", "carrossel"], help="so jobs desse formato (sem a flag: todos)")
    a.set_defaults(f=cmd_proximo)
    a = sp.add_parser("pasta")
    a.add_argument("reel")
    a.set_defaults(f=cmd_pasta)
    a = sp.add_parser("esperar")
    a.add_argument("--intervalo", type=float, default=20)
    a.add_argument("--formato", choices=["reel", "carrossel"], help="so jobs desse formato (sem a flag: todos)")
    a.set_defaults(f=cmd_esperar)
    a = sp.add_parser("validar")
    a.add_argument("arquivo")
    a.set_defaults(f=cmd_validar)
    a = sp.add_parser("finalizar")
    a.add_argument("reel")
    a.add_argument("bruto")
    a.set_defaults(f=cmd_finalizar)
    args = ap.parse_args()
    sys.exit(args.f(args))


if __name__ == "__main__":
    main()
