# Content Machine

Painel e esteira de produção de conteúdo (Reels, Carrosséis e LinkedIn) para quem cria com Claude Code. Código aberto (Apache-2.0), feito para mentorados: você copia a estrutura, troca os exemplos pelo seu conteúdo e roda tudo no seu computador.

O repositório traz só o **método e as ferramentas**. Estratégias, pautas, métricas, roteiros reais, marca e identificadores de quem criou o projeto ficam fora (o que existe aqui são exemplos fictícios).

## O que você ganha

- **Painel kanban** (Python, sem dependências externas): colunas de produção, calendário, processo por etapa e dashboard.
- **Esteira de Reels em 12 colunas**: Roteiro, Áudio, Vídeo, Edição, Capa, Conteúdo Site, Automação, Aprovação, Reel de Teste, Reprovados, Promovidos e Publicados. Carrosséis e LinkedIn têm esteiras próprias.
- **Contrato por etapa** (`calendario/Reels/pipeline/`): o painel grava um job; uma sessão do Claude (o "worker") executa a etapa pelos conectores MCP da sua conta e devolve o arquivo.
- **Agentes, skills e hooks do Claude Code** (`.claude/`): squads de Instagram, LinkedIn, TikTok e YouTube, mais o `team-os` para orquestrar sessões em paralelo.
- **Motor de edição por código** (`docs/motion-reels/engine/`), motor de carrossel e de capa.
- **Workers** para abrir uma sessão por etapa (`calendario/Reels/pipeline/SESSOES.md`).
- **Uma aprovação só, com tudo pronto**: vídeo, capa, legenda, página e DM chegam juntos na tela do card. Ao aprovar, o painel reserva o próximo horário livre da sua grade (`teste_gancho.horas`). O painel não posta: quem posta é a sessão ligada ao agendador, com o seu OK.
- **Regra de teste de gancho** configurável (`docs/REGRA-TESTE.md`).
- **Smart-memory** (`docs/smart-memory/`): base de conhecimento em Markdown que as sessões leem e alimentam.

## Requisitos

- macOS e **Python 3.9 ou mais novo**. O painel não instala nada. Linux é experimental.
- **Windows: experimental** (Windows 10/11 nativo, sem WSL; Git for Windows é requisito). Ainda não foi testado em Windows. Passo a passo e o que foi testado: seção Windows de `docs/INSTALACAO.md`.
- Passo a passo completo (Node, ffmpeg, Whisper, numpy, Chrome e conectores): `docs/INSTALACAO.md`.
- [Claude Code](https://claude.com/claude-code) para rodar os workers e os agentes (opcional se você só quer ver o painel).
- Conectores MCP da sua conta para o que for usar: voz (ex.: ElevenLabs), avatar (ex.: HeyGen), imagem e agendador (ex.: mLabs). **Nenhuma chave de API fica neste repositório**; as ferramentas entram pelos conectores da sua conta.
- `ffmpeg` se for gerar miniaturas e editar vídeo.

## Como rodar o painel

```bash
git clone <URL-DESTE-REPOSITORIO> content-machine
cd content-machine
cp config.example.json config.json      # preencha marca, handle, voz, avatar e canais
python3 calendario/Reels/content-machine/servidor.py
```

Abra `http://127.0.0.1:8767` (a porta vem de `painel.porta` no `config.json`; para trocar na hora: `KANBAN_PORTA=8799 python3 ...`).

Sem `config.json` o painel usa o `config.example.json` e sobe com 3 cards fictícios. O exemplo vem com `painel.somente_leitura: true`: o painel só mostra, não move pasta nem grava job. Para usar de verdade, ponha `false` no seu `config.json`.

Ao rodar `/team-os` no Claude Code, o painel sobe e abre sozinho.

## Estrutura

| Caminho | O que é |
|---|---|
| `calendario/Reels/content-machine/` | Painel (`servidor.py`, `index.html`, `previa.html`, abas) e dados de exemplo (`conteudo.js`, `producao.js`). |
| `calendario/Reels/pipeline/` | Contrato da fila (`FILA.md`) e um `WORKER.md` por etapa (LinkedIn em `calendario/LinkedIn/pipeline/`). |
| `calendario/{Reels,Carrosséis,LinkedIn}/<N - Coluna>/` | Uma pasta por coluna; cada card é uma pasta dentro dela. Os 3 cards de exemplo já vêm criados. |
| `docs/exemplo/` | Roteiros fictícios dos cards de exemplo. |
| `docs/motion-reels/` | Motor de edição por código e briefs de processo. |
| `docs/smart-memory/` | Esqueleto da base de conhecimento. |
| `brand/default/` | Marca neutra (tokens, símbolo). Troque pela sua. |
| `.claude/` | Agentes, skills, hooks e `team-os`. |
| `scripts/windows/` | Ajustes, conferência de ambiente e teste rápido para Windows (experimental). |
| `config.example.json` | Modelo de configuração (copie para `config.json`). |

## Seu conteúdo fica fora do Git

- Mídia (vídeo, áudio, imagem) nunca entra no repositório: o `.gitignore` bloqueia. Guarde numa pasta sincronizada (Dropbox, Drive) ao lado do projeto.
- `config.json`, `.env*` e `.mcp.json` também são ignorados.
- Seus roteiros, pautas e métricas reais: trabalhe em uma cópia **privada** do projeto. Este repositório público recebe só o que é método.

## Como esta base é atualizada

O mantenedor trabalha em uma instância privada e publica aqui só o que passa por uma lista de permissão e por uma varredura automática de vazamento (identificadores, caminhos, e-mails, chaves e mídia). A ideia é que o conteúdo real nunca apareça aqui; se encontrar algo que não deveria estar público, abra uma issue sem repetir o dado.

## Contribuir

Issues e pull requests são bem-vindos. Antes de abrir um PR, confira que você não incluiu dado pessoal, chave, caminho absoluto ou mídia.

## Licença

Apache-2.0 (veja `LICENSE` e `NOTICE`).
