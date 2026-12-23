#!/usr/bin/env python3
"""Ajudante local da etapa "2 - Áudio" (sem dependências, sem rede paga).

Uso (a partir de qualquer pasta):
  python3 audiojob.py listar [--todos]
  python3 audiojob.py pegar   DD-PALAVRA          # pendente -> fazendo
  python3 audiojob.py texto   DD-PALAVRA          # imprime entrada.texto exato
  python3 audiojob.py baixar  DD-PALAVRA URL      # baixa o mp3 (https) para a saida do job
  python3 audiojob.py validar DD-PALAVRA          # confere saida: existe, >0 bytes, ffprobe >0 s
  python3 audiojob.py pronto  DD-PALAVRA          # só marca pronto se validar passar
  python3 audiojob.py erro    DD-PALAVRA "mensagem curta em pt-BR"
  python3 audiojob.py pasta   DD-PALAVRA          # imprime a pasta atual do Reel
  python3 audiojob.py esperar [--intervalo 20]    # plantão: fica rodando até aparecer um job pendente

Pastas = colunas do kanban. A pasta do Reel fica em Reels/<N - Coluna>/DD-PALAVRA/ e MUDA de coluna
junto com o card. Por isso este script acha a pasta pelo id (Reels/[1-9] - */DD-PALAVRA/) toda vez que
lê ou grava, e nunca guarda o caminho entre passos. `saida` do job é um nome de arquivo dentro dela.
Só trabalha em job cuja etapa bate com a etapa do card em Reels/content-machine/producao.js.

Opções globais: --raiz CAMINHO (raiz do projeto) e --reels PASTA (relativa à raiz; padrão Reels).
Teste sempre com --raiz de uma pasta de teste.
Nada aqui chama ElevenLabs. Nunca imprime credenciais (não lê nenhuma).
"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import argparse, json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

RAIZ_PADRAO = Path(__file__).resolve().parents[3]
ST = ("pendente", "fazendo", "pronto", "erro", "cancelado")
ETAPA = "audio"


def agora():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def pasta_reel(a, rid):
    """Pasta do Reel, procurada pelo id TODA vez (ela muda de coluna junto com o card)."""
    if not rid or "/" in rid or rid.startswith("."):
        print(f"ERRO: id inválido: {rid!r}", file=sys.stderr); sys.exit(2)
    achadas = sorted(p for p in (a.raiz / a.reels).glob("[1-9] - */" + rid) if p.is_dir())
    if len(achadas) != 1:
        print(f"ERRO: esperava 1 pasta {rid} em {a.reels}/[1-9] - */, achei {len(achadas)}", file=sys.stderr); sys.exit(2)
    return achadas[0]


def etapa_do_card(a, rid):
    """Etapa do card em content-machine/producao.js (None se não achar)."""
    try:
        t = (a.raiz / a.reels / "content-machine" / "producao.js").read_text(encoding="utf-8")
        return json.loads(t[t.index("{"):t.rindex("}") + 1]).get("itens", {}).get(rid, {}).get("etapa")
    except Exception:
        return None


def caminho_job(a, rid):
    return pasta_reel(a, rid) / "job-audio.json"


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def gravar(p, job):
    """Escreve o arquivo inteiro de uma vez: .tmp + rename (contrato do FILA.md)."""
    job["atualizado_em"] = agora()
    tmp = Path(str(p) + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, p)


def todos_jobs(a):
    base = a.raiz / a.reels
    return sorted(base.glob("[1-9] - */*/job-audio.json"), key=lambda p: p.parent.name) if base.is_dir() else []


def saida_abs(a, job, rid=None):
    """`saida` é um nome de arquivo dentro da pasta do Reel. A pasta é procurada de novo a cada chamada."""
    nome = job["saida"]
    if not nome or "/" in nome or "\\" in nome or nome.startswith("."):
        print(f"ERRO: `saida` deve ser só um nome de arquivo dentro da pasta do Reel, veio {nome!r}", file=sys.stderr); sys.exit(2)
    return pasta_reel(a, rid or job.get("reel") or a.reel) / nome


def pendentes(a):
    """Jobs pendentes cuja etapa bate com a etapa do card."""
    out = []
    for p in todos_jobs(a):
        try:
            j = ler(p)
        except Exception:
            continue
        if j.get("status") == "pendente" and etapa_do_card(a, p.parent.name) == ETAPA:
            out.append((p, j))
    return out


def cmd_listar(a):
    n = 0
    for p in todos_jobs(a):
        try:
            j = ler(p)
        except Exception as e:
            print(f"{p.parent.name}\tILEGIVEL\t{e}")
            continue
        no_lugar = etapa_do_card(a, p.parent.name) == ETAPA
        if a.todos or (j.get("status") == "pendente" and no_lugar):
            if not no_lugar:
                print(f"{p.parent.name}\t{j.get('status')}\t(card fora da etapa de áudio: não processar)"); n += 1; continue
            print(f"{j.get('reel', p.parent.name)}\t{j.get('status')}\t{j.get('saida')}\t{len(j.get('entrada', {}).get('texto', ''))} car.")
            n += 1
    if n == 0:
        print("(nenhum job)" + ("" if a.todos else " pendente"))
    return 0


def carregar(a, rid):
    p = caminho_job(a, rid)
    if not p.is_file():
        print(f"ERRO: {p} não existe", file=sys.stderr)
        sys.exit(2)
    return p, ler(p)


def cmd_pegar(a):
    p, j = carregar(a, a.reel)
    if j.get("status") != "pendente":
        print(f"RECUSADO: status é '{j.get('status')}', só pego 'pendente'", file=sys.stderr)
        return 3
    if etapa_do_card(a, a.reel) != ETAPA:
        print(f"RECUSADO: o card não está na etapa de áudio em producao.js (está em {etapa_do_card(a, a.reel)!r})", file=sys.stderr)
        return 3
    s = saida_abs(a, j)
    if s.exists():
        print(f"RECUSADO: a saída já existe ({j['saida']}); não sobrescrevo", file=sys.stderr)
        return 3
    j["status"], j["mensagem"] = "fazendo", ""
    gravar(p, j)
    print(f"{a.reel}: fazendo")
    return 0


def cmd_texto(a):
    _, j = carregar(a, a.reel)
    sys.stdout.write(j["entrada"]["texto"])
    return 0


def cmd_baixar(a):
    p, j = carregar(a, a.reel)
    if not a.url.lower().startswith("https://"):
        print("RECUSADO: só https", file=sys.stderr)
        return 3
    s = saida_abs(a, j)
    if s.exists():
        print(f"RECUSADO: {j['saida']} já existe; não sobrescrevo", file=sys.stderr)
        return 3
    tmp = Path(str(s) + ".part")
    req = urllib.request.Request(a.url, headers={"User-Agent": "content-machine-audiojob/1"})
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(65536)
            if not b:
                break
            f.write(b)
    s = saida_abs(a, j)                      # a pasta pode ter mudado de coluna durante o download
    os.replace(Path(str(s) + ".part"), s)
    print(f"baixado: {j['saida']} ({s.stat().st_size} bytes)")
    return cmd_validar(a)


def duracao(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return None, r.stderr.strip()[:200]
    try:
        return float(r.stdout.strip()), ""
    except ValueError:
        return None, "ffprobe sem duração"


def validar(a, j):
    s = saida_abs(a, j)
    if not s.is_file():
        return False, f"arquivo não existe: {j['saida']}"
    if s.stat().st_size == 0:
        return False, "arquivo vazio"
    d, err = duracao(s)
    if d is None:
        return False, f"ffprobe falhou: {err}"
    if d <= 0:
        return False, f"duração {d}"
    return True, f"ok: {j['saida']} {s.stat().st_size} bytes, {d:.1f} s"


def cmd_validar(a):
    _, j = carregar(a, a.reel)
    ok, msg = validar(a, j)
    print(("VALIDO " if ok else "INVALIDO ") + msg)
    return 0 if ok else 4


def cmd_pronto(a):
    p, j = carregar(a, a.reel)
    if j.get("status") != "fazendo":
        print(f"RECUSADO: status é '{j.get('status')}', esperado 'fazendo' (job cancelado não é marcado pronto)", file=sys.stderr)
        return 3
    if etapa_do_card(a, a.reel) != ETAPA:
        print("RECUSADO: o card saiu da etapa de áudio; o painel cancela este job", file=sys.stderr)
        return 3
    ok, msg = validar(a, j)
    if not ok:
        print("RECUSADO: " + msg + " (marque erro, não repita a geração)", file=sys.stderr)
        return 4
    j["status"], j["mensagem"] = "pronto", (a.msg or "")
    gravar(p, j)
    print(f"{a.reel}: pronto ({msg})")
    return 0


def cmd_pasta(a):
    print(pasta_reel(a, a.reel))
    return 0


def cmd_esperar(a):
    """Plantão sem prazo: só termina quando existe job pendente na etapa de áudio. Rode em segundo plano."""
    while True:
        achados = pendentes(a)
        if achados:
            for p, j in achados:
                print(f"{p.parent.name}\tpendente\t{j.get('saida')}")
            return 0
        time.sleep(max(2, a.intervalo))


def cmd_erro(a):
    p, j = carregar(a, a.reel)
    if j.get("status") == "cancelado":
        print("RECUSADO: o job foi cancelado pelo painel; não regravo", file=sys.stderr)
        return 3
    j["status"], j["mensagem"] = "erro", a.msg[:300]
    gravar(p, j)
    print(f"{a.reel}: erro")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz", type=Path, default=RAIZ_PADRAO)
    ap.add_argument("--reels", default="Reels")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("listar"); s.add_argument("--todos", action="store_true"); s.set_defaults(f=cmd_listar)
    s = sp.add_parser("esperar"); s.add_argument("--intervalo", type=float, default=20); s.set_defaults(f=cmd_esperar)
    for nome, f in (("pegar", cmd_pegar), ("texto", cmd_texto), ("validar", cmd_validar), ("pasta", cmd_pasta)):
        s = sp.add_parser(nome); s.add_argument("reel"); s.set_defaults(f=f)
    s = sp.add_parser("baixar"); s.add_argument("reel"); s.add_argument("url"); s.set_defaults(f=cmd_baixar)
    s = sp.add_parser("pronto"); s.add_argument("reel"); s.add_argument("--msg", default=""); s.set_defaults(f=cmd_pronto)
    s = sp.add_parser("erro"); s.add_argument("reel"); s.add_argument("msg"); s.set_defaults(f=cmd_erro)
    a = ap.parse_args()
    a.raiz = a.raiz.resolve()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
