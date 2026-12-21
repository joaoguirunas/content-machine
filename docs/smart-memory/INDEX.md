---
kind: index
status: ativo
summary: Índice da base de conhecimento do projeto. Comece por aqui.
---

# Smart-memory

Base de conhecimento em Markdown (formato Obsidian) lida e alimentada pelas sessões. Este repositório traz só o esqueleto; o conteúdo é seu.

## Estrutura

- `agents/<área>/DIGEST.md`: fatos atômicos e datados de cada área (fato novo substitui o antigo).
- `stories/active/`: o que está em andamento.
- `_inbox/`: notas rápidas da sessão, consolidadas depois.
- `_archive/`: conteúdo frio (não leia por padrão).

## Regras de leitura

1. Leia este índice, o `DIGEST.md` da sua área e as stories ativas.
2. Para achar algo além disso, busque pelos resumos: `bash .claude/skills/team-os/scripts/sm-find.sh "<termo>"`.
3. Abra a nota inteira só se o resumo confirmar relevância, no máximo 3 por tarefa.

Frontmatter obrigatório em toda nota: `kind`, `status`, `summary`.
