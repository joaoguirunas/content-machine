# Sessão de automação (DM por palavra, mLabs)

Um job por card, coluna 7 - Automação (carrossel: 6). Siga `/instagram-dm-flows`: **palavra no comentário → 1 mensagem com 2 botões ("Abrir o material" e "Quero ir além"), entrega direta**.

1. Leia o roteiro e o `site.json` do card. Sem material no ar, pare e avise.
2. Confira que a legenda promete só o que a DM entrega.
3. Teste de colisão da palavra nos fluxos ativos (`list_flows`); escopo só neste post.
4. Crie o fluxo como **rascunho** (`create_flow`) e confira com `get_flow`.
5. Mostre ao dono e pergunte "Posso ativar?". Ativar só com o "sim" para aquela palavra.
6. Grave `automacao.json` na pasta do card: `{"flow_id": "...", "canais": ["Instagram"], "estado": "rascunho|ativo"}` e marque o job `pronto`.

Nada de chave, e-mail ou dado de seguidor em arquivo. Não responder comentário nem DM por conta própria.
