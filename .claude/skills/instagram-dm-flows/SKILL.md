---
name: instagram-dm-flows
description: "Fluxo de DM por palavra-chave no mLabs e triagem de comentários. Use ao criar fluxo ou responder comentários."
version: "2.0.0"
---

# DM por palavra-chave (mLabs)

A DM é resposta a quem comentou a palavra. Nunca DM fria.

## Fluxo padrão: UMA mensagem, dois botões
- Gatilho: comentário com a palavra, só neste post.
- Resposta pública: 4 variações curtas.
- Mensagem: entrega em uma frase, com os botões **"Abrir o material"** (URL do `site.json`) e **"Quero ir além"** (URL da sua oferta).
- Sem follow-up automático e sem segunda mensagem, a menos que o dono peça.

## Passos
1. Palavra única, sem acento. Teste de colisão nos fluxos ativos (`list_flows`).
2. `create_flow` (ou `create_custom_flow`) como **rascunho**.
3. `get_flow` para conferir texto, botões e links (abrir cada URL).
4. **Ativar só com o "sim" do dono.** Testar com um comentário real antes do Reel de Teste.
5. Gravar `automacao.json` na pasta do card (`flow_id`, `canais`, `estado`).

## Triagem de comentários
O dono cola os comentários. Classifique (palavra-chave, lead, contribuição, dúvida, apoio, ruído), proponha respostas curtas e nada é postado sem o "sim". Dúvida repetida vira sugestão de pauta.
