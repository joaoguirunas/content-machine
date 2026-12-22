---
name: instagram-publishing
description: "Publicação orgânica da squad Instagram via mLabs. Use ao publicar, testar ou agendar peça aprovada."
version: "3.0.0"
---

# Instagram pelo mLabs

## Regra de dupla confirmação
Nunca publicar ou agendar sem, para ESTA peça, versão e canal: (1) PASS do instagram-strategist no `validation.md` e (2) "sim" do dono nesta sessão. Peça alterada pede novo PASS. Timeout nunca vira publicação.

## Fluxo
1. `list_channels`: escolha o canal pelo nome que o dono confirmou.
2. Mídia: `prepare_media_upload`, envio, `get_media_upload` até ficar pronta.
3. `create_post` como rascunho, legenda idêntica à aprovada. Capa vai como imagem própria.
4. `get_post` e confira canal, legenda, mídia e horário.
5. Com o "sim": agendar com `update_post`.
6. Registrar `agendamento.json` e, depois que sair, `publicado.json`.

## Reel de teste
Só Instagram, com `trialReels: [{"channelSourceKey": "instagram_reels", "enabled": true, "strategy": "SS_PERFORMANCE"}]`. Cadência e promoção (vai para o feed todo Reel acima de `teste_gancho.linha_corte_views`): `docs/REGRA-TESTE.md`. Se o mLabs recusar o teste, pergunte antes de postar normal.

## Limites
Não impulsionar, não criar anúncio, não apagar post. Mídia de IA leva o rótulo de IA. Sem conector mLabs: montar o pacote (arquivo, capa, legenda, horário) para o dono publicar à mão.

## Legenda e DM
A legenda promete só o que a DM entrega. Palavra-chave só com o fluxo do mLabs ativo (`/instagram-dm-flows`: palavra, 1 mensagem com os botões "Abrir o material" e "Quero ir além").
