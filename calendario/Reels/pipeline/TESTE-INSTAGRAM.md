# Reel de Teste, Reprovados e Promovidos (desde 20/12/2026, 12 colunas)

Decisão do autor: o Instagram é o campo de teste do gancho; só o vencedor vai para TikTok, Instagram (feed) e YouTube Shorts. Agendamento não existe mais nos Reels.

## Fluxo
1. **6 - Aprovação:** o autor aprova o vídeo final + capa (arrastar para Conteúdo Site ou "Aprovar"). O painel grava `aprovacao-final.json`. Nada é postado.
2. **7 - Conteúdo Site** (página no ar) -> **8 - Automação** (fluxo de DM da palavra do "comenta X", ativo e testado). O card só entra em Reel de Teste com a aprovação do autor, a automação ATIVA e o card completo (vídeo, capa, legenda, roteiro aprovado, áudio).
3. **9 - Reel de Teste:** o painel grava `job-teste-ig.json` (`canais: ["instagram_reels"]`; o painel não posta). A sessão do mLabs (com o OK registrado) posta SÓ no Instagram, de preferência como reel de teste nativo (`create_post` com `trialReels: [{channelSourceKey: "instagram_reels", enabled: true, strategy: "SS_PERFORMANCE"}]`); se o mLabs recusar, post normal no Instagram.
4. 2 a 4 h depois: ler skip rate, tempo médio assistido e save e gravar em `teste-ig.json` (`skip`, `watch`, `save`, `lido_em`). **Um teste por vez, espaçado: só solta o próximo depois dessa leitura.** Veredicto pelo skip (regra do autor, 21/12/2026): **< 60% distribui e pode promover (no máximo 1 vencedor por dia no feed); 60 a 70% vivo, decide o save rate; > 75% morreu, não promove e não insiste no tema**. A faixa 70 a 75% segue sem regra: decisão do autor.
5. **10 - Reprovados:** veredicto morto leva o card para cá sozinho; o autor também pode reprovar (botão ou arrastar). Voltar para Reel de Teste por arrasto.
6. **11 - Promovidos:** botão **Promover** no card (`POST /promover?id=`), só o autor. Morto é recusado (409); diferente de vencedor pede confirmação (`forcar=1`). Grava `promocao.json` (`canais: instagram_reels, tiktok_business, youtube_shorts`) e `job-agendamento.json`. **O painel não posta**: a sessão do mLabs posta nos 3 canais. O card mostra os 3 canais.
7. **12 - Publicados:** quando a rotina gravar `publicado.json`, o card vai sozinho (ou "Marcar como publicado" com confirmação).

## Arquivos na pasta do Reel
`aprovacao-final.json` · `job-teste-ig.json` (pendente/fazendo/pronto/erro) · `teste-ig.json` (resultado) · `promocao.json` (vira `desfeito` se o card voltar) · `job-agendamento.json` (pedido da promoção) · `publicado.json`.

## Variações de gancho vivem dentro do card (21/12/2026)
Todo vídeo tem 3 variações de gancho (mesmo corpo, só a abertura muda) e as 3 vão para o Reel de Teste, uma por vez e espaçadas (nunca juntas), como letras A, B, C do MESMO card (pasta `<card>/variacoes/Gn/`; ver `FILA.md`, seção "Regra dos 3 ganchos"). Não há card por variação.
- Cada variação postada ganha a tag Publicado em `variacao.json` (`publicado: [{canal, post_id, url, em}]`) e as métricas dela; o veredicto sai do skip, como acima.
- **Reprovados:** o card só vai para lá se TODAS as variações morrerem. O veredicto da original sozinho não move o card enquanto houver variação em teste.
- **Promover:** só uma variação vence: `POST /promover?id=<card>&variacao=<Gn|original>` (botão "Promover esta" na aba Variações de gancho). O job de agendamento usa os arquivos da vencedora.

## Colunas e migração
`servidor.py` (`COLUNAS_PADRAO`, `REMOVIDAS`) define as 12 colunas + `0 - Arquivados` (auxiliar). Migração de 20/12/2026 por `mv`: `2 - Gravação de áudio`->`2 - Áudio`, `6 - Produção de conteúdo`->`7 - Conteúdo Site`, `7 - Automação`->`8 - Automação`, `7.5 - Aprovação`->`6 - Aprovação`, `8 - Agendamento`->`11 - Promovidos` (os 7 cards que estavam lá já tinham cópia em Publicados), `9 - Publicado`->`12 - Publicados`. Cards com id `agendado` num estado antigo vão para Promovidos (`REMOVIDAS`).


## Variações de gancho vivem dentro do card
Ver FILA.md, seção "Regra dos 3 ganchos".
