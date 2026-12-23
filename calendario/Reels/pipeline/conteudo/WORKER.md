# Sessão de Conteúdo Site (coluna 6)

Publica no SEU site a página do material prometido no vídeo ("comenta PALAVRA"). Começa sozinha quando a capa fica pronta. Precisa estar no ar antes da automação de DM, e as duas vêm antes da Aprovação.

- Fila: `python3 Reels/pipeline/conteudo/conteudojob.py` (veja `--help`).
- O pedido para quem cuida do site segue o modelo `PEDIDO-MODELO.md`.
- O site é seu (repositório próprio, construtor de páginas ou CMS). Configure o nome da sessão em `config.json` → `sessoes.site`.

## Um job
1. Ler o roteiro do card e montar o material (passo a passo real, sem promessa sem fonte).
2. Publicar a página. Publicar é ação pública: só com o "sim" do dono.
3. Conferir: a URL abre em aba anônima, é `https` e responde 200.
4. Gravar na pasta do card o `site.json`:
```json
{"url": "https://seusite.exemplo/material", "titulo": "Título da página", "resumo": "Uma frase.", "data": "2026-01-10"}
```
5. Marcar o job como pronto. Erro: marcar `erro` com mensagem curta e parar.

Depois que o post sair, a sessão que publica grava `publicado.json`:
```json
{"posts": [{"canal": "instagram_reels", "id": "<ID_DO_POST>", "url": "https://..."}], "publicado_em": "2026-01-12 18:00"}
```
