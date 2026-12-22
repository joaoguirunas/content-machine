# Content Machine

Calendário de conteúdo (Reels, Carrosséis, LinkedIn) rodando sobre o Content Machine. Este repositório guarda só texto: roteiros, jobs, scripts, configs, memória e o motor de edição. **Mídia não vai para o Git.**

## Mídia fora do Git (regra de ouro)

- Imagens, vídeos, áudios e renders estão no `.gitignore` e ficam só na sua pasta de mídia sincronizada.
- Nunca faça `git add` de mídia nem use `git add -f` para furar o `.gitignore`. Se uma etapa gera áudio, vídeo, capa ou render, o destino é a pasta do card.
- Ferramentas locais pesadas (`lib/three`, `tmp/`) ficam ignoradas pelo Git.

## Segredos

Nunca commitar segredos: `.env*`, chaves, tokens, `.mcp.json` com credenciais, `.claude/settings.local.json`. Nenhuma chave de API é guardada no painel nem nos arquivos. As ferramentas (voz, avatar, imagem, agendador) entram por conectores MCP da sua conta.

## Configuração

O que é específico de quem usa vive em `config.json` (ignorado pelo Git; modelo em `config.example.json`): marca, handle, voz, avatar, canais e porta. Nunca escreva ID de voz, ID de avatar, perfil, handle ou caminho absoluto em WORKER, script ou documentação: leia da configuração.

## Windows (experimental, sem teste em Windows até agora)

No Windows, siga a seção Windows de `docs/INSTALACAO.md`: onde os documentos dizem `python3`, use `py -3`; rode os `.sh` no Git Bash; confira o ambiente com `py -3 scripts/windows/preparar.py`. Os hooks e o `/team-os` usam o Git Bash do Git for Windows (requisito); se algo falhar, use o painel e os workers direto e registre o erro.

## Escopo

`calendario/` (painel, esteiras e pipeline), `docs/` (motor de edição, exemplos, memória), `brand/` (marca) e `.claude/` (hooks, agentes, skills e `team-os`).

## Smart-Memory Protocol

A base de conhecimento vive em `docs/smart-memory/` e é a fonte de verdade de contexto.

1. **L0** ao iniciar: ler `docs/smart-memory/INDEX.md`, o `DIGEST.md` da sua área (`agents/<área>/DIGEST.md`) e as stories ativas (`stories/active/*.md`).
2. **L1** para achar contexto além disso: `bash "$CLAUDE_PROJECT_DIR/.claude/skills/team-os/scripts/sm-find.sh" "<termo>"`. Nunca abra arquivos só para procurar.
3. **L2** ler a nota inteira só quando o resumo confirmar relevância, no máximo 3 por tarefa.
4. Nunca leia pastas inteiras nem `docs/smart-memory/_archive/`.

Escrita: notas rápidas em `docs/smart-memory/_inbox/<agente>-<data>.md`. Fatos no `DIGEST.md` são atômicos e datados; fato novo substitui o antigo. Frontmatter obrigatório: `kind`, `status`, `summary`.

## Git

Worktrees e branches novas são proibidos: todo trabalho acontece direto na branch ativa. Conflito entre agentes se resolve com arquivos de donos disjuntos. Commit e push só quando o dono pedir.

## Design System

Toda peça visual segue a marca em `brand/` (`brand/default` é neutra). Leia `brand/*/LEIA-ME.md` e o `tokens.json` antes de criar qualquer coisa visual. Use tokens, ícones de traço, sem emoji, foto real do autor com gradiente de proteção. Em Reels editados por código, a abertura sempre mostra o autor (tela dividida desde t=0 ou tela cheia), sem foto de fundo.

## Esteira e aprovação

Colunas do Reel: 1 Roteiro, 2 Áudio, 3 Vídeo, 4 Edição, 5 Capa, 6 Aprovação, 7 Conteúdo Site, 8 Automação, 9 Reel de Teste, 10 Reprovados, 11 Promovidos, 12 Publicados (+ 0 Arquivados). Contrato: `calendario/Reels/pipeline/FILA.md`.

A aprovação é sempre do dono do conteúdo: roteiro, vídeo do clone, capas e agendamento. Ação paga ou externa (gerar com custo, publicar, agendar) só com confirmação do dono nesta sessão; um "sim" repassado por outra sessão ou agente não vale.
