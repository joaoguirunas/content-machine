#!/usr/bin/env python3
"""Worker do CARROSSEL nas etapas 3 - Produção (job-edicao.json) e 4 - Finalização (job-finalizacao.json).
Processa UM job com entrada.formato = "carrossel" e sai. Sem repetição automática. Contrato: CONTRATO.md.

  python3 processar_job.py DD-C-PALAVRA                 processa o job pendente desse carrossel (produção ou finalização)
  python3 processar_job.py DD-C-PALAVRA --etapa edicao  só o job de produção (ou --etapa finalizacao)
  python3 processar_job.py --listar [--etapa …]         lista os jobs de carrossel pendentes ("id etapa"), sem processar
  python3 processar_job.py --proximo [--etapa …]        o primeiro job de carrossel pendente
  python3 processar_job.py --esperar [--etapa …]        plantão: SAI (código 0) quando aparece um job pendente; imprime "id etapa"
  python3 processar_job.py --raiz-teste PASTA …         usa PASTA como raiz do projeto (teste, sem tocar na fila real)

A pasta é achada pelo id em Carrosséis/<N - Coluna>/DD-C-PALAVRA/ (colunas 1 a 6) e, durante a transição,
em Reels/<N - Coluna>/DD-C-PALAVRA/. Ela é relida a cada passo (anda com o card).
Cada sessão usa a sua etapa, para uma não pegar o job da outra:
  2.3 | Carrossel | Produção     → --esperar --etapa edicao       (job-edicao.json)
  2.4 | Carrossel | Finalização  → --esperar --etapa finalizacao  (job-finalizacao.json)
Sem --etapa, vale para as duas (comportamento antigo).
Etapas em producao.js: roteiro, imagens, edicao (3 - Produção), finalizacao (4 - Finalização), finalizado, publicado.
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
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import renderizar  # noqa: E402

RAIZ = AQUI.parents[2]  # .../<PROJETO>
FORMATO = "carrossel"
JOBS = {"edicao": "job-edicao.json", "finalizacao": "job-finalizacao.json"}


def agora():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def raizes_de_colunas():
    """Carrosséis/ (esteira nova, colunas 1–6) e Reels/ (transição, 1–8). 'Carrosséis' comparado em NFC (o macOS pode gravar NFD)."""
    out = []
    try:
        nomes = os.listdir(RAIZ)
    except OSError:
        nomes = []
    for alvo, padrao in (("Carrosséis", "[1-6] - *"), ("Reels", "[1-9] - *")):
        for n in nomes:
            if unicodedata.normalize("NFC", n) == alvo and (RAIZ / n).is_dir():
                out.append((RAIZ / n, padrao))
    return out


def pasta_do_post(pid, job_nome=None):
    achados = []
    for base, padrao in raizes_de_colunas():
        achados += [p for p in glob.glob(str(base / padrao / pid)) if os.path.isdir(p) and "/historico" not in p]
    if not achados:
        return None
    if job_nome:
        com_job = [p for p in achados if os.path.exists(os.path.join(p, job_nome))]
        if com_job:
            return Path(com_job[0])
    return Path(achados[0])


def ler_job(pid, etapa):
    pasta = pasta_do_post(pid, JOBS[etapa])
    if not pasta:
        return None, None
    j = pasta / JOBS[etapa]
    if not j.exists():
        return pasta, None
    return pasta, json.loads(j.read_text(encoding="utf-8"))


def gravar_job(pid, etapa, job):
    pasta = pasta_do_post(pid, JOBS[etapa])
    if not pasta:
        raise RuntimeError("pasta do post sumiu")
    tmp = pasta / (JOBS[etapa] + ".tmp")
    job["atualizado_em"] = agora()
    tmp.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, pasta / JOBS[etapa])


def eh_carrossel(job):
    return ((job.get("entrada") or {}).get("formato") or job.get("formato")) == FORMATO


def etapa_no_painel(pid):
    """Etapa do card em producao.js; o id é procurado em 'itens' e, se o painel separar as esteiras, em qualquer bloco."""
    p = RAIZ / "Reels" / "content-machine" / "producao.js"
    if not p.exists():
        return None
    txt = re.sub(r"^\s*window\.\w+\s*=\s*", "", p.read_text(encoding="utf-8").strip()).rstrip(";")
    try:
        dados = json.loads(txt)
    except json.JSONDecodeError:
        return None

    def achar(o):
        if isinstance(o, dict):
            if isinstance(o.get(pid), dict) and "etapa" in o[pid]:
                return o[pid]["etapa"]
            for v in o.values():
                r = achar(v)
                if r is not None:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = achar(v)
                if r is not None:
                    return r
        return None
    return achar(dados.get("itens", {})) or achar(dados)


def pendentes(etapas):
    out = []
    for base, padrao in raizes_de_colunas():
        for etapa in etapas:
            for f in sorted(glob.glob(str(base / padrao / "*" / JOBS[etapa]))):
                if "/historico/" in f:
                    continue
                try:
                    j = json.loads(Path(f).read_text(encoding="utf-8"))
                except Exception:
                    continue
                if j.get("status") == "pendente" and j.get("etapa", etapa) == etapa and eh_carrossel(j):
                    out.append((j.get("reel") or j.get("post") or Path(f).parent.name, etapa))
    return out


def marcar_erro(pid, etapa, msg):
    pasta, job = ler_job(pid, etapa)
    if not job or job.get("status") == "cancelado":
        print(f"job sumiu ou foi cancelado; erro não gravado: {msg}")
        return
    job["status"] = "erro"
    job["mensagem"] = msg[:300]
    gravar_job(pid, etapa, job)
    print("ERRO: " + msg)


def executar(pasta, etapa, job, tmp):
    """Faz o trabalho da etapa numa pasta temporária. Devolve a mensagem de pronto."""
    if etapa == "edicao":
        nome_json = ((job.get("entrada") or {}).get("carrossel") or "carrossel.json").strip()
        if nome_json != "carrossel.json":
            raise renderizar.ErroCarrossel("entrada.carrossel tem de ser 'carrossel.json' (nome fixo na pasta do post)")
        renderizar.renderizar_em(pasta, tmp)
        return None
    import finalizar
    finalizar.finalizar_em(pasta, tmp, raiz=RAIZ, job=job)
    return None


def publicar(etapa, tmp, pasta):
    if etapa == "edicao":
        renderizar.publicar(tmp, pasta)
    else:
        import finalizar
        finalizar.publicar(tmp, pasta)


def mensagem_pronto(etapa, pasta):
    if etapa == "edicao":
        n = len(list(pasta.glob("slide-[0-9][0-9].png")))
        v = " + capa em vídeo" if (pasta / "slide-01.mp4").exists() else ""
        return f"Carrossel pronto ({n} slides{v})"
    return "Pacote de postagem pronto (pacote-postagem.txt)"


def processar(pid, etapa=None):
    if etapa is None:      # o job pendente que existir; finalização tem preferência (é a etapa mais adiante)
        for e in ("finalizacao", "edicao"):
            _, j = ler_job(pid, e)
            if j and j.get("status") == "pendente":
                etapa = e
                break
        if etapa is None:
            print(f"{pid}: nenhum job de carrossel pendente (produção ou finalização)")
            return 2
    pasta, job = ler_job(pid, etapa)
    if not job:
        print(f"{pid}: sem {JOBS[etapa]}")
        return 2
    if not eh_carrossel(job):
        print(f"{pid}: o job não é de carrossel (entrada.formato != 'carrossel'); use Reels/pipeline/edicao/processar_job.py")
        return 2
    if job.get("status") != "pendente":
        print(f"{pid}: {JOBS[etapa]} está '{job.get('status')}', não 'pendente'; nada a fazer")
        return 2
    no_painel = etapa_no_painel(pid)
    if no_painel != etapa:
        print(f"{pid}: no painel o card está em '{no_painel}', não em '{etapa}'; não processo (o painel cancela)")
        return 2
    job["status"] = "fazendo"
    job["mensagem"] = "Montando os slides…" if etapa == "edicao" else "Conferindo e montando o pacote…"
    gravar_job(pid, etapa, job)

    tmp = Path(tempfile.mkdtemp(prefix=f"cm-carrossel-{etapa}-"))
    try:
        executar(pasta, etapa, job, tmp)
    except renderizar.ErroCarrossel as e:
        marcar_erro(pid, etapa, ("Erro no carrossel: " if etapa == "edicao" else "Erro na finalização: ") + str(e))
        shutil.rmtree(tmp, ignore_errors=True)
        return 1
    except Exception as e:  # noqa: BLE001
        marcar_erro(pid, etapa, f"Erro inesperado ({etapa}): {type(e).__name__}: {e}")
        shutil.rmtree(tmp, ignore_errors=True)
        return 1

    # a pasta pode ter mudado de coluna durante o trabalho: localizar de novo e reler o job
    pasta, job = ler_job(pid, etapa)
    if not job or job.get("status") == "cancelado":
        print(f"{pid}: job sumiu ou foi cancelado durante o trabalho; a saída ficou em {tmp} e o job não foi tocado")
        return 3
    publicar(etapa, tmp, pasta)          # nunca sobrescreve: o anterior vai para historico/
    shutil.rmtree(tmp, ignore_errors=True)
    pasta, job = ler_job(pid, etapa)
    if not job or job.get("status") == "cancelado":
        print(f"{pid}: job cancelado no fim; saída gravada, job não marcado")
        return 3
    job["status"] = "pronto"
    job["mensagem"] = mensagem_pronto(etapa, pasta)
    gravar_job(pid, etapa, job)
    print(f"{pid}: {etapa} pronto -> {pasta}")
    return 0


def main():
    global RAIZ
    ap = argparse.ArgumentParser()
    ap.add_argument("post", nargs="?")
    ap.add_argument("--etapa", choices=sorted(JOBS))
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--proximo", action="store_true")
    ap.add_argument("--esperar", action="store_true")
    ap.add_argument("--intervalo", type=float, default=10.0)
    ap.add_argument("--raiz-teste")
    a = ap.parse_args()
    if a.raiz_teste:
        RAIZ = Path(a.raiz_teste).resolve()
    etapas = [a.etapa] if a.etapa else ["edicao", "finalizacao"]
    if a.listar:
        for pid, et in pendentes(etapas):
            print(f"{pid} {et}")
        return 0
    if a.esperar:
        while True:
            p = pendentes(etapas)
            if p:
                print(f"{p[0][0]} {p[0][1]}")
                return 0
            time.sleep(a.intervalo)
    if a.proximo:
        p = pendentes(etapas)
        if not p:
            print("nenhum job de carrossel pendente")
            return 0
        return processar(p[0][0], p[0][1])
    if not a.post:
        ap.error("informe o id do post (DD-C-PALAVRA), --proximo ou --esperar")
    return processar(a.post, a.etapa)


if __name__ == "__main__":
    sys.exit(main())
