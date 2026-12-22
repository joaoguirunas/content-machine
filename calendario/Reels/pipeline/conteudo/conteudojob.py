#!/usr/bin/env python3
"""Ajudante local da etapa "5 - Produção de conteúdo" (sem dependências, sem rede).

Uso (a partir de qualquer pasta):
  python3 conteudojob.py listar [--todos]
  python3 conteudojob.py pegar   DD-PALAVRA          # pendente -> fazendo
  python3 conteudojob.py texto   DD-PALAVRA          # imprime entrada.texto (ou a entrada inteira em JSON)
  python3 conteudojob.py marcar  DD-PALAVRA fazendo|pronto|erro [mensagem]
  python3 conteudojob.py pasta   DD-PALAVRA          # imprime a pasta atual do Reel
  python3 conteudojob.py esperar [--intervalo 20]    # plantão: fica rodando até aparecer um job pendente

`pronto` só vale se o job está 'fazendo' (relido na hora; cancelado é recusado), o card ainda está na
etapa `conteudo` em Reels/content-machine/producao.js e a saída (site.json, na pasta do Reel) existe
com url https, titulo, resumo e data. Nunca mexe em historico/. A pasta do Reel muda de coluna junto
com o card: é achada pelo id (Reels/[1-9] - */DD-PALAVRA/) a cada leitura e gravação.
Opções globais: --raiz CAMINHO e --reels PASTA. Teste sempre com --raiz de uma pasta de teste.
Não lê nem imprime credenciais.
"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import argparse, json, os, sys, time
from pathlib import Path

RAIZ_PADRAO = Path(__file__).resolve().parents[3]
ST = ("pendente", "fazendo", "pronto", "erro", "cancelado")
ETAPA = "conteudo"
JOB = "job-conteudo.json"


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
    return pasta_reel(a, rid) / "job-conteudo.json"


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
    return sorted(base.glob("[1-9] - */*/job-conteudo.json"), key=lambda p: p.parent.name) if base.is_dir() else []


def saida_abs(a, job, rid):
    nome = job.get("saida") or "site.json"
    if "/" in nome or "\\" in nome or nome.startswith("."):
        print(f"ERRO: `saida` deve ser só um nome de arquivo, veio {nome!r}", file=sys.stderr); sys.exit(2)
    return pasta_reel(a, rid) / nome


def pendentes(a):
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
            print(f"{p.parent.name}\tILEGIVEL\t{e}"); continue
        no_lugar = etapa_do_card(a, p.parent.name) == ETAPA
        if a.todos or (j.get("status") == "pendente" and no_lugar):
            extra = "" if no_lugar else "\t(card fora da etapa de conteúdo: não processar)"
            print(f"{j.get('reel', p.parent.name)}\t{j.get('status')}\t{j.get('saida', 'site.json')}{extra}"); n += 1
    if n == 0:
        print("(nenhum job)" + ("" if a.todos else " pendente"))
    return 0


def carregar(a, rid):
    p = pasta_reel(a, rid) / JOB
    if not p.is_file():
        print(f"ERRO: {p} não existe", file=sys.stderr); sys.exit(2)
    return p, ler(p)


def cmd_pegar(a):
    a.status, a.msg = "fazendo", ""
    return cmd_marcar(a)


def cmd_texto(a):
    _, j = carregar(a, a.reel)
    e = j.get("entrada", {})
    sys.stdout.write(e["texto"] if isinstance(e, dict) and "texto" in e else json.dumps(e, ensure_ascii=False, indent=2))
    sys.stdout.write("\n")
    return 0


def validar_saida(a, j, rid):
    s = saida_abs(a, j, rid)
    if not s.is_file():
        return False, f"saída não existe: {s.name}"
    try:
        d = json.loads(s.read_text(encoding="utf-8"))
    except Exception as e:
        return False, f"{s.name} não é JSON válido: {e}"
    falta = [k for k in ("url", "titulo", "resumo", "data") if not str(d.get(k, "")).strip()]
    if falta:
        return False, f"{s.name} sem: {', '.join(falta)}"
    if not str(d["url"]).lower().startswith("https://"):
        return False, "url deve começar com https://"
    return True, f"ok: {s.name} ({d['url']})"


def cmd_marcar(a):
    p, j = carregar(a, a.reel)          # relê o job na hora de gravar
    atual = j.get("status")
    if atual == "cancelado":
        print("RECUSADO: o job foi cancelado pelo painel", file=sys.stderr); return 3
    novo = a.status
    if novo == "fazendo" and atual != "pendente":
        print(f"RECUSADO: status é '{atual}', só pego 'pendente'", file=sys.stderr); return 3
    if novo != "fazendo" and atual != "fazendo":
        print(f"RECUSADO: status é '{atual}', esperado 'fazendo'", file=sys.stderr); return 3
    if novo in ("fazendo", "pronto") and etapa_do_card(a, a.reel) != ETAPA:
        print("RECUSADO: o card não está na etapa de conteúdo", file=sys.stderr); return 3
    if novo == "pronto":
        ok, msg = validar_saida(a, j, a.reel)
        if not ok:
            print("RECUSADO: " + msg, file=sys.stderr); return 4
    if novo == "erro" and not a.msg:
        print("RECUSADO: erro exige mensagem", file=sys.stderr); return 2
    j["status"], j["mensagem"] = novo, (a.msg or "")[:300]
    gravar(p, j)
    print(f"{a.reel}: {novo}")
    return 0


def cmd_pasta(a):
    print(pasta_reel(a, a.reel)); return 0


def cmd_esperar(a):
    """Plantão sem prazo: termina quando existe job pendente na etapa de conteúdo. Rode em segundo plano."""
    while True:
        achados = pendentes(a)
        if achados:
            for p, j in achados:
                print(f"{p.parent.name}\tpendente")
            return 0
        time.sleep(max(2, a.intervalo))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz", type=Path, default=RAIZ_PADRAO)
    ap.add_argument("--reels", default="Reels")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("listar"); s.add_argument("--todos", action="store_true"); s.set_defaults(f=cmd_listar)
    s = sp.add_parser("esperar"); s.add_argument("--intervalo", type=float, default=20); s.set_defaults(f=cmd_esperar)
    for nome, f in (("pegar", cmd_pegar), ("texto", cmd_texto), ("pasta", cmd_pasta)):
        s = sp.add_parser(nome); s.add_argument("reel"); s.set_defaults(f=f)
    s = sp.add_parser("marcar"); s.add_argument("reel"); s.add_argument("status", choices=("fazendo", "pronto", "erro"))
    s.add_argument("msg", nargs="?", default=""); s.set_defaults(f=cmd_marcar)
    a = ap.parse_args()
    a.raiz = a.raiz.resolve()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
