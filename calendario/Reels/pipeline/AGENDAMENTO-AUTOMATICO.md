# Promoção: pedido de postagem nos canais finais

Nos Reels não existe coluna Agendamento. A aprovação acontece em **8 - Aprovação** (com vídeo, capa, legenda, página e DM prontos) e gera o post de teste em **9 - Reel de Teste** (contrato: `TESTE-INSTAGRAM.md`). Quando o autor clica **Promover**, o card vai para **11 - Promovidos** e o painel grava `job-agendamento.json` com os canais finais (Instagram feed, TikTok e YouTube Shorts). **O painel não chama o mLabs.** Quem posta é a sessão ligada ao agendador, lendo esse arquivo. Carrosséis e LinkedIn ainda têm coluna Agendamento.

## Arquivos (pasta `Reels/11 - Promovidos/DD-PALAVRA/`)

`aprovacao-final.json` (a aprovação do autor):
```json
{"aprovado_por": "autor (painel)", "em": "2026-01-12 10:00:00"}
```

`job-agendamento.json` (o pedido):
```json
{"reel": "12-EXEMPLO", "etapa": "agendamento", "status": "pendente", "mensagem": "",
 "pedido_em": "2026-01-12 10:00:00", "atualizado_em": "...", "aprovado_por": "autor (painel)",
 "canais": ["instagram_reels", "tiktok_business", "youtube_shorts"],
 "data_hora": "2026-01-13T18:00:00-03:00",
 "entrada": {"video": {"instagram_reels": "final.mp4", "tiktok_business": "final.mp4", "youtube_shorts": "final.mp4"}, "capa": "capa.png", "legenda": "<texto completo>", "palavra": "EXEMPLO",
             "site_url": "https://...", "automacao_estado": "rascunho|testado|ativo", "roteiro": "roteiro.md",
             "instagram": {"reel_de_teste": "SS_PERFORMANCE", "rotulo_ia": true}, "checklist": [{"id", "ok", "motivo"}]},
 "saida": "agendamento.json"}
```
`data_hora` vem de `publicacao` em conteudo.js (null se faltar a hora: pergunte ao autor, não invente).

## O que a sessão de agendamento faz

1. Procurar pastas em `11 - Promovidos/` com `job-agendamento.json` em `status: "pendente"` e `aprovacao-final.json` presente. Sem os dois, não agendar.
2. Marcar `status: "agendando"` (e `atualizado_em`).
3. Executar o **checklist de 7 itens**, cada um verificado por leitura (nunca "acho que está"), nos 3 canais (IG Reels, TikTok Business, YouTube Shorts):
   1. 3 canais criados (ler cada post de volta com get_post);
   2. Instagram como Reel de Teste: `trialReels SS_PERFORMANCE` (ao dar update_post, reenviar `contentAiGenerated` e `trialReels` juntos);
   3. quadro 0 = clone falando, SEM capa (a capa no começo atrapalha o gancho): TODOS os canais (Instagram, TikTok e Shorts) usam `final.mp4`; `capa.png` só existe como arte de referência e não entra no vídeo. Conferir por ffmpeg (`-vframes 1`) que o quadro 0 do `final.mp4` NÃO é a `capa.png`.
   4. legenda do roteiro com hashtags, no formato de cada canal (Shorts: "O passo a passo está aqui: <URL do site>" + videoTitles);
   5. rótulo de IA ligado no Instagram (`contentAiGenerated`);
   6. página do `site.json` no ar (HTTP 200) antes de postar;
   7. automação já PUBLICADA (published=true) no IG (comentário + DM) e no TikTok (DM): o fluxo fica publicado ANTES da Aprovação, então aqui não se liga nada, só se confere por leitura (get_custom_flow) que está ativo e que a palavra não colide com outro fluxo ativo; link do material = URL do site. Se estiver despublicado, avisar no `mensagem` em vez de ligar por conta própria.
4. Gravar `agendamento.json` (formato em `servidor.py`: `quando`, `plataforma`, `status: "agendado"`, `canais` com ids e urls, `video`) e marcar `job-agendamento.json` com `status: "agendado"`.
5. Qualquer falha: `status: "erro"` e `mensagem` dizendo o que falhou (o painel mostra no card e na single). Não agendar pela metade sem avisar. Sem gasto de dinheiro e sem publicar fora do agendado.

O painel mostra "Agendando…" (status pendente/agendando), "Agendado" (agendamento.json válido) ou o erro. Quando o `publicado.json` aparecer, o card vai sozinho para Publicado, como antes.

## Devolução

"Devolver" na single manda o card de volta com uma nota: `devolucao.json` (etapa, nota, histórico) e `aprovacao.json` (status "ajuste"). A sessão da etapa de destino lê a nota antes de refazer.
