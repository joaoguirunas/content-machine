# Reel de Teste, Reprovados e Promovidos (desde 20/12/2026, 12 colunas)

Decisão do autor: o Instagram é o campo de teste do gancho; todo Reel acima da linha de corte de views vai para TikTok, Instagram (feed) e YouTube Shorts. Agendamento não existe mais nos Reels.

## Fluxo
1. **6 - Aprovação:** o autor aprova o vídeo final + capa (arrastar para Conteúdo Site ou "Aprovar"). O painel grava `aprovacao-final.json`. Nada é postado.
2. **7 - Conteúdo Site** (página no ar) -> **8 - Automação** (fluxo de DM da palavra do "comenta X", ativo e testado). O card só entra em Reel de Teste com a aprovação do autor, a automação ATIVA e o card completo (vídeo, capa, legenda, roteiro aprovado, áudio).
3. **9 - Reel de Teste:** o painel grava `job-teste-ig.json` (`canais: ["instagram_reels"]`; o painel não posta). A sessão do mLabs (com o OK registrado) posta SÓ no Instagram, de preferência como reel de teste nativo (`create_post` com `trialReels: [{channelSourceKey: "instagram_reels", enabled: true, strategy: "SS_PERFORMANCE"}]`); se o mLabs recusar, post normal no Instagram.
4. 2 a 4 h depois: ler views, skip rate, tempo médio assistido e save e gravar em `teste-ig.json` (`views`, `skip`, `watch`, `save`, `lido_em`). **Um teste por vez, espaçado: só solta o próximo depois dessa leitura.** **Promoção:** vai para o feed todo Reel com views acima de `teste_gancho.linha_corte_views` (padrão 1000; abaixo de 500 não é recomendado), sem teto por dia. Skip, tempo assistido e save são só diagnóstico e não movem o card.
5. **10 - Reprovados:** o skip não reprova o card; o autor pode reprovar (botão ou arrastar). Voltar para Reel de Teste por arrasto.
6. **11 - Promovidos:** botão **Promover** no card (`POST /promover?id=`), só o autor. Abaixo da linha de corte pede confirmação (`forcar=1`). Grava `promocao.json` (`canais: instagram_reels, tiktok_business, youtube_shorts`) e `job-agendamento.json`. **O painel não posta**: a sessão do mLabs posta nos 3 canais. O card mostra os 3 canais.
7. **12 - Publicados:** quando a rotina gravar `publicado.json`, o card vai sozinho (ou "Marcar como publicado" com confirmação).

## Arquivos na pasta do Reel
`aprovacao-final.json` · `job-teste-ig.json` (pendente/fazendo/pronto/erro) · `teste-ig.json` (resultado) · `promocao.json` (vira `desfeito` se o card voltar) · `job-agendamento.json` (pedido da promoção) · `publicado.json`.

## Regra do teste de gancho
Configurável em `config.json` (`teste_gancho`). Teste = vídeos diferentes, 1 a 3 por dia, um por vez, espaçado; nunca o mesmo miolo com o gancho trocado. Vai para o feed TODO Reel com views acima da linha de corte (`linha_corte_views`, padrão 1000; abaixo de 500 não é recomendado), sem teto de promovidos por dia. Skip, tempo e save são só diagnóstico e não reprovam o card. Detalhe: `docs/REGRA-TESTE.md`.

## Colunas e migração
`servidor.py` (`COLUNAS_PADRAO`, `REMOVIDAS`) define as 12 colunas + `0 - Arquivados` (auxiliar). Migração de 20/12/2026 por `mv`: `2 - Áudio`->`2 - Áudio`, `6 - Produção de conteúdo`->`7 - Conteúdo Site`, `7 - Automação`->`8 - Automação`, `7.5 - Aprovação`->`6 - Aprovação`, `8 - Agendamento`->`11 - Promovidos` (os 7 cards que estavam lá já tinham cópia em Publicados), `9 - Publicado`->`12 - Publicados`. Cards com id `agendado` num estado antigo vão para Promovidos (`REMOVIDAS`).


