---
name: tiktok-publishing
description: "Publicação orgânica no TikTok pelo mLabs. Use ao preparar um TikTok aprovado ou ao analisar o desempenho."
version: "2.0.0"
---

# TikTok pelo mLabs

Pré-condições: PASS da tiktok-strategist, som dentro da validade e "sim" do dono.

1. `list_channels`, `prepare_media_upload`, envio, `get_media_upload`.
2. `create_post` como rascunho com a legenda aprovada; `get_post` para conferir; agendar só com o "sim".
3. A capa do TikTok vai dentro do vídeo: `bash calendario/Reels/pipeline/capa-tiktok/capa_no_video.sh <pasta-do-card>`.
4. Marcar o rótulo de conteúdo gerado por IA quando houver avatar, voz clonada ou cena sintética.

Sem conector: montar `pacote.md` (arquivo, legenda, som, capa, rótulo, horário) para subida manual. Nunca usar bot ou automação não oficial.

## Legenda e DM
A legenda promete só o que a DM entrega. Fluxo por palavra pelo mLabs: mensagem "segue primeiro" e depois o link do material (no TikTok a DM é texto; a segunda mensagem depende de a pessoa responder).
