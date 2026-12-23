# Aprovação, Reel de Teste, Reprovados e Promovidos

O Instagram é o campo de teste do gancho. Todo Reel acima da linha de corte de views pode seguir para TikTok, Instagram (feed) e YouTube Shorts. Nos Reels não há coluna Agendamento.

## Fluxo
1. **5 - Capa** pronta -> **6 - Conteúdo Site** (página no ar) -> **7 - Automação** (fluxo de DM da palavra do "comenta X", ativo e testado). O card anda sozinho; ativar o fluxo continua pedindo o "sim" do autor.
2. **8 - Aprovação:** chega com tudo pronto. Na tela do card o autor escolhe **Aprovar** (ou arrasta para Reel de Teste) ou **Devolver** com uma nota. Aprovar exige o checklist completo (vídeo, capa, legenda, roteiro aprovado, áudio, página no ar e automação ativa).
3. **Horário:** ao aprovar, o painel reserva o próximo horário livre da grade (`config.json` -> `teste_gancho.horas`, no fuso `fuso_horas`), com pelo menos 20 min de folga e sem outro Reel no mesmo horário. O autor pode trocar por outro horário livre da grade na tela do card.
4. **9 - Reel de Teste:** o painel grava `aprovacao-final.json` e `job-teste-ig.json` (`canais: ["instagram_reels"]`, com a data e a hora). **O painel não posta.** A sessão do mLabs (com o OK registrado) programa SÓ no Instagram, de preferência como reel de teste nativo (`create_post` com `trialReels: [{channelSourceKey: "instagram_reels", enabled: true, strategy: "SS_PERFORMANCE"}]`); se o mLabs recusar, post normal no Instagram.
5. 2 a 4 h depois de sair: ler views, skip rate, tempo médio assistido e save e gravar em `teste-ig.json` (`views`, `skip`, `watch`, `save`, `lido_em`). Skip, tempo e save são só diagnóstico e não movem o card.
6. **10 - Reprovados:** o skip não reprova o card; o autor pode reprovar (botão ou arrastar). Voltar para Reel de Teste por arrasto.
7. **11 - Promovidos:** botão **Promover** no card (`POST /promover?id=`), só o autor. Abaixo da linha de corte pede confirmação (`forcar=1`). Grava `promocao.json` e `job-agendamento.json` (contrato: `AGENDAMENTO-AUTOMATICO.md`). A sessão do mLabs posta nos 3 canais.
8. **12 - Publicados:** quando a rotina gravar `publicado.json`, o card vai sozinho (ou "Marcar como publicado", com confirmação).

## Quando a aprovação deixa de valer
- `aprovacao-final.json` mais antigo que o `final.mp4` não vale: vídeo refeito precisa de aprovação nova.
- Desfazer ou voltar o card retira a aprovação (vai para `historico/`), libera o horário e põe `job-teste-ig.json` em `cancelado`.
- Se a sessão do mLabs já tinha programado o post, a `mensagem` do job avisa: confira e remova lá, porque o painel não mexe no mLabs.

## Eventos
O painel acrescenta uma linha JSON por ação em `calendario/Reels/pipeline/eventos.jsonl` (fora do Git), para uma sessão orquestradora acompanhar. Campos: `em`, `tipo` (`aprovado`, `pronto_para_agendar`, `ajuste` ou `aprovacao_desfeita`), `id`, `programar_para`, `comentario` e `pasta`.

## Arquivos na pasta do Reel
`aprovacao-final.json` (inclui `programar_para`) · `job-teste-ig.json` (pendente/fazendo/agendado/pronto/erro/cancelado) · `teste-ig.json` (resultado) · `promocao.json` (vira `desfeito` se o card voltar) · `job-agendamento.json` (pedido da promoção) · `publicado.json`.

## Regra do teste de gancho
Configurável em `config.json` (`teste_gancho`). Teste = vídeos diferentes, 1 a 3 por dia, um por vez, espaçado; nunca o mesmo miolo com o gancho trocado. Vai para o feed TODO Reel com views acima da linha de corte (`linha_corte_views`, padrão 1000; abaixo de 500 não é recomendado), sem teto de promovidos por dia. Detalhe: `docs/REGRA-TESTE.md`.

## Colunas e migração
`servidor.py` (`COLUNAS_PADRAO`, `REMOVIDAS`) define as 12 colunas + `0 - Arquivados` (auxiliar). Quem já usava a ordem anterior (6 - Aprovação, 7 - Conteúdo Site, 8 - Automação) não precisa fazer nada à mão: na subida, com `somente_leitura: false`, o painel renomeia as pastas para a ordem nova, sem apagar nada.
