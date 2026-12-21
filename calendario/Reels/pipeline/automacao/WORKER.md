# Automação mLabs (coluna 6): WORKER — autor (@seu_perfil)

> **EM ESPERA (26/11/2026):** o autor está criando a conta do mLabs com as integrações. Só comece quando o parent disser "liberado" (depois do aviso do autor). Fila: os 81 Reels em `Reels/6 - Automação/`. Plano: `automacao/PLANO.md`.

Só rode quando o parent disser **"liberado"** e o mLabs estiver pronto e integrado (MCP do mLabs). Antes disso: não configure, não responda comentário nem DM, não mude nada.
Nunca peça, imprima ou grave chave de API ou senha. Não compartilhe e-mail do usuário. Não abra Chrome visível nem rode `open`. A pasta `modelo-base` é proibida (é outro projeto).

## Um job = uma palavra (id DD-PALAVRA)

1. **Entrada.** O parent diz o id. Ler `PLANO.md` (linha da palavra), o roteiro (seção "Fluxo de mensagem") e o material. Se o material não existe ou a VERA não deu PASS nele, parar e avisar o parent.
2. **Conferir o post.** Confirmar com o parent se o Reel já está no ar e qual é o id/link do post (o gatilho precisa dele). Sem post, só preparar o rascunho do texto.
3. **Teste de colisão, de novo.** (a) A palavra ou variante é pedaço de palavra comum? (b) Procurar a palavra nos outros roteiros e materiais (`grep -ril`). (c) Com o conector, listar gatilhos ativos e ver se alguma palavra já está em uso. Escopo sempre restrito ao post. Registrar "colisão em AAAA-MM-DD: resultado".
4. **Conferir pendências.** Links `{{...}}` trocados (se sobrou algum, não ativar); decisão do gate (usar ou dispensar) vinda do parent; política atual do mLabs/Meta conferida e datada.
5. **Criar em RASCUNHO.** Pelo conector, com os textos copiados dos arquivos (sem reescrever): gatilho, palavras, 4 respostas públicas, mensagens 1-3, follow-up ~23 h só para quem não respondeu, D+3 só para quem interagiu, parada em 7 dias. Nunca ativar nesta etapa.
6. **Testar** só com conta de teste do usuário, se o usuário autorizar. Anotar o que chegou, em que ordem e o que falhou.
7. **Mostrar ao usuário** (via parent, em até 5 linhas): palavra, post, o que foi criado, o que falta. Perguntar: "Posso ativar?".
8. **Ativar** só depois do "sim" explícito do usuário para aquela palavra. Conferir que ficou ativo e só neste post.
9. **Registrar** em `Reels/pipeline/automacao/registro.md` (uma linha por job): data · id · estado (rascunho/testado/ativo/desativado) · colisão · gate usado/dispensado · quem autorizou (usuário, data) · pendências. Sem chaves, sem e-mail, sem dados de seguidores.
10. **Avisar o parent** que o job terminou e qual o estado. O parent (ou o agente do painel) marca o card.

## Se algo der errado
Desativar a automação do job só se o usuário mandar; caso contrário, avisar o parent e parar. Se aparecer disparo estranho (palavra comum pegando comentário alheio), pedir ao parent para o usuário decidir desativar.

## Como entra no painel como coluna 6 (proposta ao parent, sem tocar no painel)

> 26/11 (noite): nos Reels a coluna é `6 - Automação` (Finalizado saiu). O card chega sozinho quando o `site.json` responde, e sai sozinho para `7 - Agendamento` quando `automacao.json` (ou `job-automacao.json`) fica com estado/status `"ativo"`. Contrato vigente: `Reels/pipeline/FILA.md`.
1. O card chega à coluna 6 e o agente do painel (único que edita `Reels/content-machine/`) deixa na pasta `Reels/6 - Automação/DD-PALAVRA/` o pedido "automatizar DD-PALAVRA".
2. Esta sessão lê o pedido, executa o job acima e grava só em `Reels/pipeline/automacao/` (registro.md e, se quiser, `DD-PALAVRA.md` com o rascunho).
3. O painel lê a última linha de `registro.md` daquela palavra para mostrar o estado (rascunho / testado / ativo) no card; o "Configurado no mLabs" continua sendo marcado só quando o usuário confirmar a ativação.
4. O gancho antigo `automacao.py` (devolve False, "MANYCHAT_OK") fica como está até o conector existir; depois pode chamar esta sessão em vez de tentar configurar sozinho.
5. Nada é ativado sem o "sim" do usuário; a esteira nunca posta nem responde por conta própria.
