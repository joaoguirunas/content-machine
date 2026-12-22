---
name: instagram-dm-flows
description: "Fluxo de DM por palavra-chave no mLabs e triagem de comentários. Use ao criar fluxo ou responder comentários."
version: "2.2.0"
---

# DM por palavra-chave (mLabs)

A DM é resposta a quem comentou a palavra. Nunca DM fria.

## Fluxo padrão: palavra, 1 mensagem com 2 botões
1. **Gatilho:** comentário com a palavra, só neste post. Resposta pública com 4 variações curtas.
2. **Mensagem única, entrega direta:** o texto que entrega o material, com 2 botões: **"Abrir o material"** (URL do `site.json`) e **"Quero ir além"**. Não condicionar a entrega a nenhuma ação da pessoa.
3. **Só se tocar em "Quero ir além":** uma segunda mensagem com os links que o dono definiu (até 3 botões).

Sem follow-up automático e sem mensagem que o dono não pediu. No Instagram, o comentário libera só uma mensagem; a segunda depende do toque em "Quero ir além" (abrir link não conta como resposta). No TikTok a DM é só texto: uma mensagem com o link do material, sem botões.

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
