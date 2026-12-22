#!/usr/bin/env python3
"""Automação: extrai a seção "Fluxo de mensagem" do roteiro e grava a especificação do fluxo para o mLabs.

Uso:   python3 Reels/pipeline/automacao.py DD-PALAVRA      (o painel chama quando o card entra em Automação)
Lê:    o roteiro (KANBAN_ROTEIRO, ou docs/smart-memory/.../roteiros/reel-DD-PALAVRA.md)
Grava: automacao.md na pasta do card
Não chama API nenhuma: a sessão de automação cria o fluxo pelo conector mLabs (/instagram-dm-flows).
"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import glob, os, re, sys, time

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{2}-[A-Z0-9]+", sys.argv[1]):
        sys.exit("Uso: automacao.py DD-PALAVRA")
    rid = sys.argv[1]
    palavra = rid.split("-", 1)[1]
    roteiro = os.environ.get("KANBAN_ROTEIRO") or os.path.join(
        RAIZ, "docs/smart-memory/agents/instagram/estrategia/roteiros", f"reel-{rid}.md")
    if not os.path.isfile(roteiro):
        sys.exit(f"Roteiro não encontrado: {os.path.relpath(roteiro, RAIZ)}")
    md = open(roteiro, encoding="utf-8").read()
    m = re.search(r"^##[ \t][^\n]*fluxo de mensagem[^\n]*\n(.*?)(?=^##[ \t]|\Z)", md, re.M | re.S | re.I)
    if not m:
        sys.exit("O roteiro não tem a seção 'Fluxo de mensagem'")
    fluxo = m.group(1).strip()
    links = sorted(set(re.findall(r"\{\{[^}]+\}\}", fluxo)))
    achadas = [p for p in glob.glob(os.path.join(RAIZ, "Reels", "[0-9]* - *", rid)) if os.path.isdir(p)]
    pasta = os.environ.get("KANBAN_PASTA") or (achadas[0] if len(achadas) == 1 else None)
    if not pasta:
        sys.exit(f"Esperava 1 pasta {rid}, achei {len(achadas)}")
    os.makedirs(pasta, exist_ok=True)
    out = [f"# Automação mLabs · {rid}", "",
           f"Gerado em {time.strftime('%Y-%m-%d %H:%M')} a partir de `{os.path.relpath(roteiro, RAIZ)}`.",
           f"Comentário com {palavra} → 1 mensagem com 2 botões (\"Abrir o material\" e \"Quero ir além\"), entrega direta.", "",
           "## Antes de ativar", "",
           "- [ ] Gatilho só neste post (nunca global)",
           *[f"- [ ] Trocar {l} pelo link real" for l in links],
           "- [ ] A legenda promete só o que a DM entrega",
           "- [ ] Testar com um comentário real",
           "- [ ] Ativar só com o \"sim\" do dono e marcar no painel", "",
           "## Fluxo (copiado do roteiro)", "", fluxo, ""]
    tmp = os.path.join(pasta, "automacao.md.part")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    os.replace(tmp, os.path.join(pasta, "automacao.md"))
    print(f"automacao.md gravado ({len(links)} links para trocar)")


if __name__ == "__main__":
    main()
