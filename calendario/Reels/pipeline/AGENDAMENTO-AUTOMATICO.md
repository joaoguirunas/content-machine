> **EXTINTO nos Reels em 20/12/2026.** A coluna Agendamento não existe mais no kanban de Reels (12 colunas: ver `FILA.md`). O que a substitui: a aprovação do autor acontece em **6 - Aprovação** (antes de site e automação); o post de teste sai em **9 - Reel de Teste** (`job-teste-ig.json`, só Instagram); e quando o autor clica Promover o card vai para **11 - Promovidos** e o painel grava `job-agendamento.json` (Instagram feed, TikTok e YouTube Shorts) para a sessão do mLabs, que posta. O contrato do `job-agendamento.json` e do `agendamento.json` abaixo continua valendo para essa sessão; ignore as referências a arrastar de Aprovação para Agendamento. Carrosséis e LinkedIn ainda têm Agendamento.

> **Atualização de 20/12/2026:** o "sim" do autor em **7.5 - Aprovação** agora leva o card para **7.6 - Teste Instagram**, não para Agendamento. O painel grava `aprovacao-final.json` e `job-teste-ig.json` (só `instagram_reels`) e a sessão de agendamento posta o teste SÓ no Instagram (reel de teste nativo, `trialReels`; se o mLabs recusar, post normal). TikTok e Shorts só saem depois que o autor promover o Reel acima da linha de corte (`POST /promover`, card em **7.7 - Promovido**) e arrastar o card para **8 - Agendamento**; aí vale este documento (`job-agendamento.json`, os 3 canais ou só TikTok e Shorts). Detalhe e veredicto: `TESTE-INSTAGRAM.md`. Onde abaixo se lê "Aprovação -> Agendamento", leia o fluxo novo.

# Agendamento automático (desde 12/12/2026)

Quando o autor arrasta um Reel de **7.5 - Aprovação** para **8 - Agendamento** (ou clica "Aprovar e agendar" na single), o painel (`content-machine/servidor.py`) valida o card, grava dois arquivos na pasta do Reel e move a pasta. **O painel não chama o mLabs.** Quem agenda é a sessão de agendamento, lendo `job-agendamento.json`.

## Arquivos (pasta `Reels/8 - Agendamento/DD-PALAVRA/`)

`aprovacao-final.json` (a aprovação do autor, vale como o "sim" para agendar):
```json
{"aprovado_por": "autor (painel)", "em": "2026-12-12 21:54:12"}
```

`job-agendamento.json` (o pedido):
```json
{"reel": "13-FILA05", "etapa": "agendamento", "status": "pendente", "mensagem": "",
 "pedido_em": "2026-12-12 21:54:12", "atualizado_em": "...", "aprovado_por": "autor (painel)",
 "canais": ["instagram_reels", "tiktok_business", "youtube_shorts"],
 "data_hora": "2026-12-14T20:00:00-03:00",
 "entrada": {"video": {"instagram_reels": "final.mp4", "tiktok_business": "final.mp4", "youtube_shorts": "final.mp4"}, "capa": "capa.png", "legenda": "<texto completo>", "palavra": "GOLPE",
             "site_url": "https://...", "automacao_estado": "rascunho|testado|ativo", "roteiro": "roteiro.md",
             "instagram": {"reel_de_teste": "SS_PERFORMANCE", "rotulo_ia": true}, "checklist": [{"id", "ok", "motivo"}]},
 "saida": "agendamento.json"}
```
`data_hora` vem de `publicacao` em conteudo.js (null se faltar a hora: pergunte ao autor, não invente).

## O que a sessão de agendamento faz

1. Procurar pastas em `8 - Agendamento/` com `job-agendamento.json` em `status: "pendente"` e `aprovacao-final.json` presente. Sem os dois, não agendar.
2. Marcar `status: "agendando"` (e `atualizado_em`).
3. Executar o **checklist de 7 itens**, cada um verificado por leitura (nunca "acho que está"), nos 3 canais (IG Reels, TikTok Business, YouTube Shorts):
   1. 3 canais criados (ler cada post de volta com get_post);
   2. Instagram como Reel de Teste: `trialReels SS_PERFORMANCE` (ao dar update_post, reenviar `contentAiGenerated` e `trialReels` juntos);
   3. quadro 0 = clone falando, SEM capa (regra de 12/12/2026, ordem do autor: capa no começo é suspeita de flop): TODOS os canais (Instagram, TikTok e Shorts) usam `final.mp4`; `capa.png` só existe como arte de referência e não entra no vídeo. Conferir por ffmpeg (`-vframes 1`) que o quadro 0 do `final.mp4` NÃO é a `capa.png`. O "10.1 - Vídeo TikTok (capa).mp4" não é mais usado;
   4. legenda do roteiro com hashtags, no formato de cada canal (Shorts: "O passo a passo está aqui: <URL do site>" + videoTitles);
   5. rótulo de IA ligado no Instagram (`contentAiGenerated`);
   6. página do `site.json` no ar (HTTP 200) antes de postar;
   7. automação já PUBLICADA (published=true) no IG (comentário + DM) e no TikTok (DM): desde 12/12/2026 (decisão do autor) o fluxo fica publicado ANTES da Aprovação, então aqui não se liga nada, só se confere por leitura (get_custom_flow) que está ativo e que a palavra não colide com outro fluxo ativo; link do material = URL do site. Se estiver despublicado, avisar no `mensagem` em vez de ligar por conta própria.
4. Gravar `agendamento.json` (formato em `servidor.py`: `quando`, `plataforma`, `status: "agendado"`, `canais` com ids e urls, `video`) e marcar `job-agendamento.json` com `status: "agendado"`.
5. Qualquer falha: `status: "erro"` e `mensagem` dizendo o que falhou (o painel mostra no card e na single). Não agendar pela metade sem avisar. Sem gasto de dinheiro e sem publicar fora do agendado.

O painel mostra "Agendando…" (status pendente/agendando), "Agendado" (agendamento.json válido) ou o erro. Quando o `publicado.json` aparecer, o card vai sozinho para Publicado, como antes.

## Devolução

"Devolver" na single manda o card de volta com uma nota: `devolucao.json` (etapa, nota, histórico) e `aprovacao.json` (status "ajuste"). A sessão da etapa de destino lê a nota antes de refazer.
