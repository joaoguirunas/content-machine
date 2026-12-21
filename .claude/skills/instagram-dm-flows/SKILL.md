---
name: instagram-dm-flows
description: "Fluxo de DM por palavra-chave no mLabs e triagem de comentários. Use ao criar fluxo ou responder comentários."
version: "2.1.0"
---

# DM por palavra-chave (mLabs)

A DM é resposta a quem comentou a palavra. Nunca DM fria.

## Fluxo padrão: palavra, "segue primeiro", link
1. **Gatilho:** comentário com a palavra, só neste post. Resposta pública com 4 variações curtas.
2. **Mensagem "segue primeiro":** pede para seguir o perfil antes de receber e tem um botão de resposta rápida ("Já segui, quero"). É um pedido, não uma checagem: o toque sempre libera a entrega, sem laço.
3. **Material:** depois do toque, o link em um botão **"Abrir o material"** (URL do `site.json`). Um segundo botão **"Quero ir além"** é opcional.

Sem follow-up automático e sem mensagem que o dono não pediu. No Instagram, o comentário libera só uma mensagem; a seguinte depende do toque no botão de resposta rápida (abrir link não conta).

## Legenda
A legenda (e a fala) promete **só o que a DM entrega**: mesmo material, sem bônus que o fluxo não manda.

## Passos
1. Palavra única, sem acento. Teste de colisão nos fluxos ativos (`list_flows`).
2. `create_flow` (ou `create_custom_flow`) como **rascunho**.
3. `get_flow` para conferir textos, botões e links (abrir cada URL).
4. **Ativar só com o "sim" do dono.** Testar com um comentário real antes do Reel de Teste.
5. Gravar `automacao.json` na pasta do card (`flow_id`, `canais`, `estado`).

## Triagem de comentários
O dono cola os comentários. Classifique (palavra-chave, lead, contribuição, dúvida, apoio, ruído), proponha respostas curtas e nada é postado sem o "sim". Dúvida repetida vira sugestão de pauta.
