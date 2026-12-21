#!/usr/bin/env python3
"""Esteira · Automação: extrai o fluxo de mensagem (ManyChat) do roteiro e grava a especificação pronta para configurar.

Uso:   python3 Reels/pipeline/automacao.py DD-PALAVRA      (o painel chama sozinho quando o card entra em Automação)
Lê:    o roteiro (KANBAN_ROTEIRO, ou docs/.../roteiros/reel-DD-PALAVRA.md)
Grava: automacao.md na pasta do Reel (Reels/<N - Coluna>/DD-PALAVRA/, achada pelo id)
Não chama nenhuma API e não configura nada: quem configura o ManyChat é uma pessoa, que depois marca no painel.
"""
import os, re, sys, time

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"\d{2}-[A-Z0-9]+", sys.argv[1]):
        sys.exit("Uso: automacao.py DD-PALAVRA")
    rid = sys.argv[1]; dd, palavra = rid.split("-", 1)
    roteiro = os.environ.get("KANBAN_ROTEIRO") or os.path.join(
        RAIZ, "docs/smart-memory/agents/instagram/estrategia/roteiros", f"reel-{rid}.md")
    if not os.path.isfile(roteiro): sys.exit(f"Roteiro não encontrado: {os.path.relpath(roteiro, RAIZ)}")
    md = open(roteiro, encoding="utf-8").read()
    m = re.search(r"^##[ \t][^\n]*fluxo de mensagem[^\n]*\n(.*?)(?=^##[ \t]|\Z)", md, re.M | re.S | re.I)
    if not m: sys.exit("O roteiro não tem a seção 'Fluxo de mensagem'")
    fluxo = m.group(1).strip()
    links = sorted(set(re.findall(r"\{\{[^}]+\}\}", fluxo)))
    import glob
    achadas = [p for p in glob.glob(os.path.join(RAIZ, "Reels", "[1-9] - *", rid)) if os.path.isdir(p)]
    pasta = os.environ.get("KANBAN_PASTA") or (achadas[0] if len(achadas) == 1 else None)
    if not pasta: sys.exit(f"Esperava 1 pasta {rid} em Reels/[1-9] - */, achei {len(achadas)}")
    os.makedirs(pasta, exist_ok=True)
    out = [f"# Automação ManyChat · Reel {dd}/11 · {palavra}", "",
           f"Gerado em {time.strftime('%Y-%m-%d %H:%M')} a partir de `{os.path.relpath(roteiro, RAIZ)}`.",
           "Comentário com a palavra → mensagem direta → material → convite para o RAIO-X no D+3.", "",
           "## Antes de ativar", "",
           "- [ ] Gatilho só no post deste Reel (nunca global)",
           *[f"- [ ] Trocar {l} pelo link real" for l in links],
           "- [ ] Testar com uma conta que não segue e com uma que já segue",
           "- [ ] Marcar \"Configurado no ManyChat\" no painel", "",
           "## Fluxo (copiado do roteiro)", "", fluxo, ""]
    tmp = os.path.join(pasta, "automacao.md.part")
    open(tmp, "w", encoding="utf-8").write("\n".join(out)); os.replace(tmp, os.path.join(pasta, "automacao.md"))
    print(f"automacao.md gravado ({len(links)} links para trocar)")
    if configurar_manychat(rid, palavra, fluxo, links):
        print("MANYCHAT_OK")      # o painel lê esta linha e marca "Configurado no ManyChat" sozinho

def configurar_manychat(rid, palavra, fluxo, links):
    """Cria o fluxo no ManyChat. Devolve True só se o fluxo foi criado e conferido.
    Enquanto devolver False, a configuração é manual e a pessoa marca "Configurado no ManyChat" no painel."""
    # TODO (ManyChat): criar aqui o fluxo pela integração (MCP/API do ManyChat) a partir de `fluxo`:
    #   gatilho por comentário só neste post, palavras-chave, resposta pública, gate de seguir, mensagens 3–5,
    #   com os {{links}} já trocados (se algum link ainda for {{...}}, não ativar e devolver False).
    #   Só devolver True depois de conferir que o fluxo existe e está ativo.
    return False

if __name__ == "__main__":
    main()
