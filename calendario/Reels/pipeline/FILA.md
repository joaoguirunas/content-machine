> **20/12/2026 (VIGENTE, ordem do autor): kanban de Reels com 12 colunas, sem Agendamento.** Esta seção vale sobre qualquer texto mais abaixo que cite 5 - Produção de conteúdo, 6/7 - Automação, 7.5 - Aprovação, 7.6, 7.7, Agendamento ou 8/9 - Publicado (histórico).
>
> | # | pasta | id em `producao.js` | quem avança | saída / arquivo |
> |---|---|---|---|---|
> | 1 | `1 - Roteiro` | `roteiro` | autor aprova (precisa de `## Legenda`) | `roteiro.md` |
> | 2 | `2 - Áudio` | `audio` | job + autor aprova ao arrastar | `audio-autor` |
> | 3 | `3 - Vídeo` | `video` | job (HeyGen) | `heygen` |
> | 4 | `4 - Edição` | `edicao` | job | `final` |
> | 5 | `5 - Capa` | `capa` | job; capa pronta -> Aprovação | `capa.png` |
> | 6 | `6 - Aprovação` | `aprovacao` | **só o autor** (arrastar para Conteúdo Site ou Aprovar; ou Devolver com nota) | `aprovacao-final.json` |
> | 7 | `7 - Conteúdo Site` | `conteudo` | job; URL responde -> Automação | `site.json` |
> | 8 | `8 - Automação` | `automacao` | job; fluxo **ativo** (publicado e testado) + aprovado -> Reel de Teste | `automacao.json` |
> | 9 | `9 - Reel de Teste` | `teste_ig` | painel grava o pedido; a sessão do mLabs posta SÓ no Instagram (trialReels) | `job-teste-ig.json`, `teste-ig.json` |
> | 10 | `10 - Reprovados` | `reprovado` | veredicto morto (skip > 75) automático, ou autor arrasta | — |
> | 11 | `11 - Promovidos` | `promovido` | **só o autor**, botão Promover (`POST /promover`): TikTok, Instagram (feed) e YouTube Shorts | `promocao.json`, `job-agendamento.json` |
> | 12 | `12 - Publicados` | `publicado` | `publicado.json` (rotina diária) | `publicado.json` |
> | aux | `0 - Arquivados` | `arquivado` | só à mão (fora do processo; 13ª pasta auxiliar) | — |
>
> Regras: a aprovação do autor (vídeo final + capa) vem ANTES de site e automação; a automação precisa estar ativa antes do teste; o painel nunca posta (grava jobs/arquivos, quem posta é a sessão do mLabs com o OK registrado). Carrosséis e LinkedIn não mudaram (seguem com Agendamento). Migração de 20/12/2026 por `mv`: `2 - Gravação de áudio`->`2 - Áudio`, `6 - Produção de conteúdo`->`7 - Conteúdo Site`, `7 - Automação`->`8 - Automação`, `7.5 - Aprovação`->`6 - Aprovação`, `8 - Agendamento`->`11 - Promovidos`, `9 - Publicado`->`12 - Publicados`.

> **20/12/2026 (decisão do autor):** depois da aprovação o Reel passa por **7.6 - Teste Instagram** (id `teste_ig`) e **7.7 - Promovido** (id `promovido`) antes de **8 - Agendamento**. Aprovar (7.5 -> 7.6) posta o Reel SÓ no Instagram, como teste do gancho; só o vencedor, quando o autor clicar Promover (7.6 -> 7.7, só registra `promocao.json`), segue para TikTok e Shorts (8 - Agendamento). Arrastar de Aprovação direto para Agendamento é recusado (409). Contrato: `pipeline/TESTE-INSTAGRAM.md`. Pastas novas: `Reels/7.6 - Teste Instagram/` e `Reels/7.7 - Promovido/`; nenhuma pasta nem card existente foi movido.

> **12/12/2026:** entrou a coluna **7.5 - Aprovação** (id `aprovacao`, só Reels) entre Automação e Agendamento. Automação pronta + card completo -> Aprovação sozinho; o autor arrasta de Aprovação para Agendamento = aprova e dispara `job-agendamento.json` (contrato: `pipeline/AGENDAMENTO-AUTOMATICO.md`).

> **27/11/2026:** entrou a etapa **5 - Capa** depois da Edição (job `job-capa.json`, saída `capa.png`, manual `capa/WORKER.md`). Reels agora: 1 Roteiro · 2 Gravação de áudio · 3 Vídeo · 4 Edição · 5 Capa · 6 Produção de conteúdo · 7 Automação · 8 Agendamento · 9 Publicado. Onde este arquivo citar os números antigos, vale esta ordem.

# Fila da esteira de Reels (contrato para os workers)

O painel é o **Content Machine** (`Reels/content-machine/servidor.py`, porta 8766), cópia do modelo do modelo-base adaptada ao autor em 26/11/2026. Ele não gera nada e não guarda chave de API.
Quem gera é um **worker**: uma sessão do Claude por etapa (as "sessões bifurcadas"), usando os conectores MCP (ElevenLabs para áudio, HeyGen para vídeo, mLabs para automação e agendamento).
Painel e workers conversam só por arquivos.

## Duas esteiras, duas árvores de pastas

O kanban tem **duas esteiras empilhadas**: Reels em cima e Carrosséis embaixo. O processo de cada uma é diferente, e cada coluna é uma pasta com o mesmo nome da coluna. Os nomes saem de `producao.js` (`colunas` para os Reels, `esteiras.carrosseis.colunas` para os carrosséis).

```
Reels/                                   Carrosséis/                  (ao lado de Reels/, na raiz do projeto)
  1 - Roteiro/                             1 - Roteiro/
  2 - Gravação de áudio/                   2 - Criação de imagens/
  3 - Vídeo/                               3 - Produção/
  4 - Edição/                              4 - Finalização/
  5 - Produção de conteúdo/                5 - Finalizado/
  6 - Automação/                           6 - Automação/
  7 - Agendamento/                         7 - Agendamento/
  8 - Publicado/                           8 - Publicado/
                                           _referencias/  (não é coluna; o painel não mexe)
     └ DD-PALAVRA/                            └ DD-C-PALAVRA/
```

Numeração em vigor desde 26/11/2026 (decisão do usuário: automação ANTES do agendamento, porque o mLabs liga o fluxo por palavra-chave a "todos os posts" antes da publicação). Fluxo depois de Finalizado: **Produção de conteúdo (só Reels) → Automação → Agendamento → Publicado**. Reels: as pastas não mudaram. Carrosséis: na subida o painel renomeia `6 - Agendado` → `7 - Agendado` e `7 - Publicado` → `8 - Publicado` (nome temporário no meio, sem sobrescrever nem apagar) e cria `6 - Automação`. Ainda em 26/11 a etapa "Agendado" passou a se chamar **"Agendamento"** (só o nome; o id continua `agendado` e o arquivo continua `agendamento.json`): na subida o painel renomeia `Reels/8 - Agendado` → `Reels/8 - Agendamento` e `Carrosséis/7 - Agendado` → `Carrosséis/7 - Agendamento`, com o que estiver dentro.

**Reels sem Finalizado (26/11, noite; decisão do usuário):** depois da Edição o Reel vai direto para **5 - Produção de conteúdo** e daí anda sozinho até Agendamento; Publicado vem do `publicado.json` (uma rotina diária grava). Na subida o painel renomeia (nome temporário no meio, sem sobrescrever nem apagar) `6 - Produção de conteúdo` → `5 - Produção de conteúdo`, `7 - Automação` → `6 - Automação`, `8 - Agendado`/`8 - Agendamento` → `7 - Agendamento`, `9 - Publicado` → `8 - Publicado`; as pastas de post que estiverem em `5 - Finalizado` vão para `5 - Produção de conteúdo` (card `finalizado` → `conteudo`) e a pasta `5 - Finalizado` fica no disco, fora da esteira. Os ids internos não mudaram (`conteudo`, `automacao`, `agendado`, `publicado`). Carrosséis sem mudança.


- **Reels**: `Reels/<N - Coluna>/DD-PALAVRA/`, com `roteiro.md`, `job-<etapa>.json`, `audio-autor.mp3`, `heygen.mp4`, `final.mp4`, `historico/`.
- **Carrosséis**: `Carrosséis/<N - Coluna>/DD-C-PALAVRA/` (ex.: `22-C-PLANILHA`), com `roteiro.md`, jobs, `imagem-NN.png`, `slide-NN.png`, `carrossel-folha.jpg`, `alt-text.txt`, `historico/`.
- As pastas antigas `Carrosséis/Em Produção`, `Produzidos` e `Publicados` são do esquema anterior e não fazem parte do painel. `Reels/painel-kanban` é um atalho para `Reels/content-machine`.

### Chaves de etapa (internas) e nomes dos jobs

| esteira | coluna (pasta) | chave em `producao.js` | job na pasta do post |
|---|---|---|---|
| Reel | 2 - Áudio | `audio` | `job-audio.json` |
| Reel | 3 - Vídeo | `video` | `job-video.json` |
| Reel | 4 - Edição | `edicao` | `job-edicao.json` |
| Carrossel | 2 - Criação de imagens | `imagens` | `job-video.json` (`entrada.formato: "carrossel"`) |
| Carrossel | 3 - Produção | `edicao` | `job-edicao.json` (`entrada.formato: "carrossel"`) |
| Carrossel | 4 - Finalização | `finalizacao` | `job-finalizacao.json` (`entrada.formato: "carrossel"`) |
| Reel | 7 - Conteúdo Site | `conteudo` | `job-conteudo.json` (saída `site.json`) |
| Reel (8) e Carrossel (6) | Automação | `automacao` | `job-automacao.json` (saída `automacao.json`) |
| Reel | 9 - Reel de Teste | `teste_ig` | `job-teste-ig.json` (saída `teste-ig.json`) |
| Reel | 10 - Reprovados | `reprovado` | — |
| Reel | 11 - Promovidos | `promovido` | `job-agendamento.json` (IG feed, TikTok, Shorts; lê `promocao.json`) |
| Carrossel (só ele) | 7 - Agendamento | `agendado` | — (lê `agendamento.json`) |
| Reel (12) e Carrossel (8) | Publicados | `publicado` | — (lê `publicado.json`) |

Os nomes dos jobs e dos arquivos **não mudam** entre as esteiras; só o caminho da pasta e o nome da coluna.

### Fluxo do carrossel

Aprovar o roteiro leva a pasta para `2 - Criação de imagens` (job de imagens) → quando o job fica `pronto` e a saída existe, `3 - Produção` (job de edição, que renderiza os slides) → `4 - Finalização` (job de finalização: montar o pacote de postagem e conferir a peça) → `5 - Finalizado`. Depois: `6 - Automação` (mesmo job do Reel, só Instagram) → `7 - Agendamento` → `8 - Publicado` (marcação manual com confirmação, como no Reel). Não há coluna de site no carrossel (o CTA é "salva"). **Provisório até o `carrossel-motor` confirmar os nomes:** o job de imagens só vale como `pronto` com `cenas.json`; o de edição, com `carrossel-folha.jpg` e `alt-text.txt`; o de finalização, com `pacote-postagem.txt`.

Arrastar só vale dentro da própria esteira: um carrossel nunca vai para as colunas do Reel e vice-versa.

- Os ajudantes já fazem isso: `audiojob.py pasta DD-PALAVRA` e `video_worker.py pasta DD-PALAVRA` imprimem a pasta atual.
- Num comando de shell, resolva a pasta no próprio comando, por exemplo `"$(python3 Reels/pipeline/video/video_worker.py pasta 21-ATENDE)/broll-bruto.mp4"`.
- Worker não move, não renomeia e não apaga pasta nenhuma. Mover uma pasta de Reel **muda a etapa do card** (a pasta vence), então só o painel ou o usuário fazem isso.

### Regra de ouro do worker: achar a pasta pelo id, toda vez

> O worker localiza a pasta do post pelo id, **toda vez que for ler ou gravar**. Reels: `Reels/[1-9] - */DD-PALAVRA/`. Carrosséis: `Carrosséis/[1-9] - */DD-C-PALAVRA/`. Nunca guarda o caminho entre passos.

- Deve existir exatamente uma pasta com esse id. Zero ou mais de uma: pare e avise.
- Um id com `-C-` só vale em `Carrosséis/`; um id sem `-C-` só vale em `Reels/`. Pasta no lugar errado: o painel mostra o alerta "pasta na esteira errada", registra no log e **não move sozinho**.

### Quem manda: a pasta (a pasta vence)

A posição de um card é a pasta de coluna em que a pasta do Reel está. `producao.js` guarda essa posição e os carimbos de data, mas quem decide é a pasta.

- **Mover pelo painel:** o painel renomeia a pasta do Reel para a coluna de destino e grava `producao.js`. Se a pasta não mover, o card não muda e o painel mostra o erro.
- **Mover a pasta à mão** (Finder ou outra sessão): a cada conferência (cerca de 3 s) o painel varre as pastas de coluna. Se a pasta de um Reel está numa coluna diferente da de `producao.js`, **o painel atualiza `producao.js` para a coluna onde a pasta está**. A tela mostra a mudança em até uns 6 s, sem recarregar. Cada caso vai para `Reels/content-machine/servidor.log`.
- Valem as mesmas regras de um movimento pelo painel:
  - **para trás:** os jobs das etapas à frente são cancelados (ver "Cancelado e histórico") e, se a etapa de destino for 2, 3 ou 4, sai um job novo depois de uns 6 s;
  - **para frente, para 2, 3 ou 4:** se a pasta já tem o job da etapa de destino, vale ele; se não tem, o painel cria;
  - **para 1 - Roteiro:** a aprovação é desfeita;
  - **para Produção de conteúdo ou Automação:** vale o job que já estiver na pasta; sem ele, o painel cria (`job-conteudo.json` / `job-automacao.json`);
  - **para Agendamento ou Publicado:** só muda o estado (sem job). Publicado marca a data; voltar para antes de Publicado desmarca.
- **Atenção: mover a pasta de `1 - Roteiro` para `2 - Gravação de áudio` é o mesmo que aprovar o roteiro.** Sai um job de áudio e, com worker de plantão, uma geração paga.
- **Pasta com job `fazendo` movida à mão:** o painel aceita a posição nova e marca esse job como `cancelado`, com a mensagem "a pasta foi movida à mão para …". O worker para ao reler o job.
- **Pasta duplicada** (o mesmo id em duas colunas): o painel não adivinha. O card não se move, aparece com o erro "pasta duplicada" e o caso vai para o log, até alguém juntar as duas à mão.
- **Pasta sumida ou apagada:** o card continua onde estava, com o erro "pasta não encontrada". O painel não apaga o card e não recria a pasta. Para consertar, devolva a pasta para dentro de uma das colunas.
- Ao iniciar, o painel cria as pastas de coluna se faltarem e cria a pasta de um post novo (um que nunca teve pasta) em `1 - Roteiro/`.
- **O painel nunca move por conta própria a pasta de um Reel com job `fazendo`.** O avanço automático espera o job terminar.

## Formato, publicação e carrossel

Campos de cada post em `conteudo.js` (o servidor só lê):

- **`formato`**: `"Reel"` ou `"Carrossel"`.
- **`publicacao`**: `{"data": "AAAA-MM-DD", "hora": "HH:MM"}`, o dia e a hora em que o usuário posta, na mão. Enquanto for `null`, o painel usa a data da pauta e não mostra hora. A data da pauta (`data`) continua existindo e deixa de ser a data de postagem.
- **`slots_dia`** (no topo do arquivo, opcional): lista de `{"formato", "hora"}` com os horários fixos de cada dia. O calendário mostra "livre" nos slots de um dia que ainda não têm post.
- **`legenda`** (opcional): sobrescreve a legenda tirada da seção "Legenda" do roteiro. O botão "Copiar legenda" usa o texto que o painel entrega na API (campo `legenda`).

O painel só mostra e copia: nada é publicado daqui.

## `reuso/` e `bloqueio`

- **`reuso/`**, dentro da pasta do Reel, guarda **B-rolls guardados para reaproveitar** (por exemplo `broll.mp4`, `broll-2.mp4` e `prompts-usados.md` de um roteiro cancelado). **O worker de vídeo copia de lá, sem gerar nada, quando a pasta existe**: confira `reuso/` antes de qualquer geração paga e, se os dois B-rolls estiverem lá, copie-os para a pasta do Reel com os nomes de `saida` e `saida_2`. O painel nunca mexe em `reuso/`: ele só escreve em `historico/` e nas saídas das etapas.
- **`bloqueio`** (campo do post em `conteudo.js`): o post não pode entrar na produção enquanto o campo existir. O painel recusa aprovar, mover para etapas de produção, gerar de novo e marcar como publicado (HTTP 409), não cria job para ele, e devolve para `1 - Roteiro` uma pasta movida à mão para outra coluna. O cartão mostra "em reescrita" e o detalhe não tem o botão "Aprovar roteiro". Quem remove o campo é quem cuida do planejamento.

## Onde ficam os dados

Arquivos em `Reels/content-machine/`. Conteúdo e produção são ligados pelo id do post (`DD-PALAVRA`):

| arquivo | o que guarda | quem grava |
|---|---|---|
| `conteudo.js` | Planejamento: posts, data, tipo, formato, gancho, palavra, caminho do roteiro, pauta | Só quem planeja (edição à mão ou pela squad). O servidor **nunca** grava aqui. |
| `estrategia.js` | Texto da aba Estratégia (estratégia do @seu_perfil, escrita pela VERA) | Edição à mão. O servidor só entrega o arquivo; worker não usa. |
| `producao.js` | Estado de produção: colunas do kanban (= nomes das pastas), voz e a etapa de cada post (`itens`) | Só o servidor do painel. Worker **não mexe** neste arquivo: worker só mexe no job. |
| `servidor.log` | O que o painel registrou: pasta movida à mão (e a mudança do card), pasta duplicada ou sumida, erro ao mover, versão antiga guardada | Só o servidor. |

Post novo: entra em `conteudo.js`. Sem estado em `producao.js`, ele aparece em **1 - Roteiro** e ganha a pasta `Reels/1 - Roteiro/DD-PALAVRA/`.

`roteiro.md`, em cada pasta de Reel, é só leitura: título, palavra, data, tipo, gancho, narração limpa e legenda, tirados de `conteudo.js` e do roteiro completo em `docs/`. O painel regrava quando a origem muda e não toca em nenhum outro arquivo da pasta. Não edite: o roteiro de verdade é o de `docs/.../roteiros/reel-DD-PALAVRA.md`.

A pasta antiga `Reels/painel-kanban` é um atalho para `Reels/content-machine`. A pasta antiga `Reels/producao/` não existe mais: o que havia nela foi levado para a pasta de cada Reel.

## Como um card anda

1. Só **1 - Roteiro** precisa de aprovação. Aprovar (botão na aba Planejamento ou na aba Produção, ou arrastar o card) leva o card e a pasta para **2 - Gravação de áudio**.
2. Cerca de 6 s depois (a janela do "Desfazer"), o painel grava `job-audio.json` na pasta do Reel, com `status: "pendente"`.
3. O worker de áudio faz o job e marca `"pronto"`.
4. O painel confere a fila a cada 3 s. Quando o job está `"pronto"` e o arquivo de `saida` existe na pasta, a pasta vai para a coluna seguinte, o card avança e o painel grava ali o job da próxima etapa.
5. A ordem é áudio → vídeo → edição → **5 - Produção de conteúdo** → **6 - Automação** → **7 - Agendamento** → **8 - Publicado**, tudo sozinho (sem clique). Reels não têm mais Finalizado.
6. Se o card **volta** (Desfazer ou arrastar para trás), a pasta volta junto e o painel cancela os jobs das etapas à frente (ver "Cancelado e histórico").
7. Nenhuma etapa está em espera. Reels (avanço automático, conferido a cada 3 s, respeitando a janela do "Desfazer" e nunca com job `fazendo` na pasta):
   - Edição `pronto` + `final.mp4` → **5 - Produção de conteúdo**: o painel grava `job-conteudo.json`; o worker de conteúdo (`conteudo/WORKER.md`) grava `site.json` e marca `pronto`.
   - `site.json` com `url` que **responde** (GET http/https com resposta < 400; sem resposta, o painel confere de novo a cada 60 s) → **6 - Automação**: o painel grava `job-automacao.json` (se `automacao.json` já estiver `ativo`, não grava job novo e o card segue).
   - Automação **ativa** (`automacao.json` com `estado` ou `status` `"ativo"`, ou `job-automacao.json` com `status` `"ativo"`) → **7 - Agendamento**. Rascunho/testado não move: ativar só com o "sim" do usuário.
   - `publicado.json` na pasta (gravado pela rotina diária que confere o que foi publicado) → **8 - Publicado**, com a data de `publicado_em`.
8. Carrosséis (sem mudança): **6 - Automação** e **7 - Agendamento** por arrastar, de Finalizado em diante; job pronto não move.
9. Agendamento: o card mostra data, hora e canais de `agendamento.json`.
10. "Marcar como publicado" (clique + confirmação) continua como reserva: Reels de Produção de conteúdo até Agendamento, carrosséis de Finalizado até Agendamento; só marca a data. `/mover?etapa=publicado` é sempre 409. Voltar para antes de Publicado desmarca a data.

## Arquivo do job

Caminho: `Reels/<N - Coluna>/DD-PALAVRA/job-<etapa>.json`, com `<etapa>` = `audio`, `video`, `edicao`, `conteudo` ou `automacao`. Ache a pasta pelo id (regra de ouro).

```json
{
  "reel": "21-ATENDE",
  "etapa": "audio",
  "status": "pendente",
  "mensagem": "",
  "criado_em": "2026-11-20 02:10:00",
  "atualizado_em": "2026-11-20 02:10:00",
  "saida": "audio-autor.mp3",
  "entrada": { "...": "ver abaixo" },
  "_entrada_ts": 1795150000.0
}
```

- **`saida` é um nome de arquivo dentro da pasta do Reel**, nunca um caminho com coluna: a pasta se move, o nome não. O mesmo vale para `entrada.saida`, `entrada.audio`, `entrada.broll` e `entrada.roteiro`.
- Os nomes são fixos: `audio-autor.mp3` (áudio), `heygen.mp4` (vídeo do avatar), `final.mp4` (edição) e `roteiro.md`. Áudio e vídeo gravam a saída exatamente com esses nomes, porque a edição procura por eles.
- `entrada.roteiro_completo` é a exceção: é o caminho do roteiro completo, relativo à raiz do projeto (`<PROJETO>`), porque ele fica em `docs/` e não se move.
- `_entrada_ts` é do painel: o worker **não mexe** nele.
- O worker escreve o arquivo inteiro de uma vez (gravar em `job-<etapa>.json.tmp` e renomear), mantendo os outros campos.

## Status

| status | quem põe | o painel mostra |
|---|---|---|
| `pendente` | painel | Na fila |
| `fazendo` | worker, ao pegar o job | Gerando… (áudio, vídeo) ou Editando… |
| `pronto` | worker, **depois** de gravar o arquivo de `saida` | Pronto; o card e a pasta avançam |
| `erro` | worker (ou painel, se `pronto` vier sem arquivo) | "Erro no …: `mensagem`" numa linha |
| `cancelado` | só o painel | nada: o job não vale mais |

## Cancelado e histórico

Regra do painel: um job só fica `pendente` se a etapa atual do card for a etapa do job. O painel confere isso ao iniciar, a cada conferência da fila e sempre que um card é movido.

- Card voltou (Desfazer, arrastar para trás) ou saiu da etapa: o job `pendente` vira `cancelado`, ganha `cancelado_em` e `mensagem`, e é **movido** para `historico/job-<etapa>-AAAAMMDD-HHMMSS-cancelado.json`, dentro da pasta do Reel. Nada é apagado.
- Job `fazendo` nessa situação fica no lugar, marcado `cancelado`, com a `mensagem` avisando que o worker já tinha começado.
- Job `pronto`, job `erro` e os arquivos de saída ficam onde estão (e seguem com a pasta).
- `historico/` guarda também os jobs antigos trocados por "Tentar de novo" e "Gerar de novo". Worker **nunca** lê nem processa nada de `historico/`.
- "Gerar de novo" só vale com o card na etapa do job. Para refazer o áudio de um card que já passou, volte o card para **2 - Gravação de áudio**.

## Nova versão de uma saída

O worker **nunca sobrescreve** um arquivo de saída. Quem abre espaço para a versão nova é o painel:

- Sempre que o painel cria um job (aprovação, avanço, card que voltou, "Tentar de novo", "Gerar de novo"), ele antes move a saída anterior daquela etapa para `historico/`, com data e hora no nome: `historico/audio-autor-AAAAMMDD-HHMMSS.mp3`, `historico/broll-AAAAMMDD-HHMMSS.mp4` e `historico/broll-2-AAAAMMDD-HHMMSS.mp4` (os dois B-rolls vão juntos), `historico/final-AAAAMMDD-HHMMSS.mp4` (e `historico/final-log-AAAAMMDD-HHMMSS.txt`).
- Por isso o nome da saída é sempre o mesmo (`audio-autor.mp3`, `heygen.mp4`, `final.mp4`). Não existe mais `-v2`, `-v3`. (`broll-2.mp4` não é "versão 2": é o B-roll do meio.)
- Vale igual para áudio, vídeo e edição. Só a saída da etapa do job novo é guardada: as das outras etapas ficam na pasta.
- Se o worker achar o arquivo de `saida` já na pasta ao pegar um job `pendente`, algo saiu do combinado: não gere, marque `erro` ("saída já existe") e pare.

Regras do worker:

- **Antes de pegar um job, confira o card:** abra `Reels/content-machine/producao.js` e veja `itens["DD-PALAVRA"].etapa`. Só processe se ela for igual à `etapa` do job. Se não bater (ou o post não estiver lá), não gere nada e deixe o job como está: o painel cancela. Os ajudantes `audiojob.py` e `video_worker.py` já recusam nesse caso.
- Antes de marcar `pronto`, ache a pasta e leia o job de novo. Se ele sumiu ou está `cancelado`, pare: não regrave o job e não marque `pronto`. Isso vale também quando alguém move a pasta à mão no meio do seu trabalho: a pasta continua achável pelo id, mas o job estará `cancelado`.
- Pegue só jobs `pendente`. Antes de gerar, marque `fazendo` e atualize `atualizado_em`. Isso evita que outra sessão pegue o mesmo job, e avisa o painel para não mover a pasta.
- **Uma geração por job.** Nunca refaça uma geração paga sozinho. Se falhar, marque `erro` com uma `mensagem` curta em pt-BR e pare.
- "Tentar de novo" e "Gerar de novo" no painel criam um job novo `pendente`. O antigo vai para `historico/`.
- Grave a saída na pasta do Reel, com o nome exato de `saida`. Não apague nem sobrescreva arquivos que já existem.
- Nada é publicado em nenhuma etapa.

## Plantão do worker (espera sem prazo)

O worker não tem prazo para desistir. Ele deixa um comando de espera rodando **em segundo plano**; o comando só termina quando aparece um job `pendente` na etapa dele.

- Áudio: `python3 Reels/pipeline/audio/audiojob.py esperar`
- Vídeo: `python3 Reels/pipeline/video/video_worker.py esperar`

Quando o comando termina com uma linha de job, a sessão processa o job e liga o comando de novo. Se o comando morrer por qualquer motivo (erro, sessão reiniciada, máquina dormiu), a sessão liga de novo. Detalhes em `audio/WORKER.md` e `video/WORKER.md`.

## Padrão de produção do autor (em vigor desde 26/11/2026, cópia do modelo modelo-base)

- **Áudio:** voz **clonada do autor** pela ElevenLabs, modelo `eleven_v4` (as tags do roteiro dão o tom; o padrão das pastas antigas é sotaque carioca, calmo, "matter of fact"). O `voice_id` fica em `producao.js` → `voz.voice_id`. **Enquanto estiver vazio, o worker de áudio não gera nada:** marca `erro` ("voice_id do autor não definido") e avisa o parent.
- **Vídeo:** **avatar do autor no HeyGen**, horizontal 16:9 1080p, com a narração do job de áudio (`audio-autor.mp3`). Um arquivo só: `heygen.mp4`. Não há B-roll gerado por IA.
- **Edição:** motor de edição por código do autor (`docs/motion-reels/`, padrão P04 v4 em `LEIA-ME.md` e `PROCESSO-EDICAO-COMPLETO.md`): tela dividida desde t=0, legenda palavra a palavra, CTA "Comenta PALAVRA" no fim. Saída `final.mp4` (9:16, 1080x1920).
- Uma geração paga por arquivo, nunca repetida sozinha.

## Entrada por etapa

### `audio` (ElevenLabs, voz clonada do autor)

| campo | valor |
|---|---|
| `texto` | Narração limpa do roteiro (seção "Narração limpa" do roteiro completo), pronta para enviar. |
| `voice_id` | de `producao.js` (`voz.voice_id`). Vazio = não gerar. |
| `model_id` | `eleven_v4`. Se o conector recusar, `model_id_reserva` (`eleven_v3`), anotado na `mensagem`. |
| `output_format` | `mp3_44100_128` |
| `saida` | `audio-autor.mp3`, sempre. O anterior, se houver, já foi para `historico/`. |

### `video` (HeyGen, avatar do autor)

| campo | valor |
|---|---|
| `roteiro`, `roteiro_completo` | como nas outras etapas |
| `audio` | `audio-autor.mp3` (na pasta do Reel): o avatar fala com este áudio |
| `formato` / `resolucao` | `16:9` / `1080p` (o motor de edição recorta para 9:16) |
| `gerador` | `HeyGen · avatar do autor` |
| `saida` | `heygen.mp4`. O job só vale como `pronto` com ele na pasta. |

### `edicao` (vídeo final)

| campo | valor |
|---|---|
| `roteiro`, `roteiro_completo` | o roteiro completo traz "Roteiro de edição" (o antigo `1.1 - B-roll e Tela.txt`) e a legenda |
| `audio` | `audio-autor.mp3` |
| `broll` | `heygen.mp4` (o vídeo do avatar; o nome do campo ficou o do modelo modelo-base) |
| `palavra_cta` | palavra do comentário, para o CTA final "Comenta PALAVRA" |
| `conta` | `@seu_perfil` |
| `saida` | `final.mp4`. Com ele na pasta e o job `pronto`, o card vai para 5 - Produção de conteúdo. |

### Posts antigos (migrados em 26/11/2026)

Os 166 posts feitos antes do Content Machine vieram das pastas datadas (`AAAA_MM_DD L | Reel | Título`) e ganharam id `DD-PALAVRA`. O mapa de/para está em `Reels/content-machine/migracao-2026-11-26.json`. Os arquivos antigos ficaram dentro de cada pasta com os nomes de antes (`8 - Narração FINAL.mp3`, `9 - Vídeo HeyGen.mp4`, `10 - Vídeo Editado.mp4`); o painel os mostra como áudio, vídeo e vídeo final, mas nenhum worker os trata como saída de job. O roteiro completo de cada um foi montado a partir dos `.txt` da pasta em `docs/smart-memory/agents/instagram/estrategia/roteiros/reel-DD-PALAVRA.md`.

## O painel mostra os arquivos

O painel lê a pasta do Reel e mostra o que já existe: no card, uma linha ("áudio · vídeo HeyGen · vídeo final"); no detalhe, o player da narração, os dois B-rolls (Abertura e Meio) e o vídeo final. Os arquivos são servidos por `GET /midia?id=DD-PALAVRA&arq=<nome>`: a pasta é achada pelo id na hora, só vale nome de arquivo solto com extensão de mídia (mp3, m4a, wav, mp4, mov, webm, jpg, png, webp) e nada fora da pasta do Reel. Por isso os nomes fixos importam: arquivo com outro nome não aparece.

## Exemplo de worker (áudio)

1. `audiojob.py esperar` em segundo plano até aparecer um job (ou `audiojob.py listar`).
2. `audiojob.py pegar DD-PALAVRA`: confere a etapa do card e marca `fazendo`.
3. Gerar pelo conector da ElevenLabs com `entrada.texto`, `entrada.voice_id` e `entrada.model_id`.
4. `audiojob.py baixar DD-PALAVRA <url>`: acha a pasta pelo id e salva o mp3 com o nome de `saida`.
5. `audiojob.py pronto DD-PALAVRA`, ou `audiojob.py erro DD-PALAVRA "mensagem"`.

### `conteudo` (5 - Produção de conteúdo, só Reels)

Contrato do worker: `Reels/pipeline/conteudo/WORKER.md` (ferramenta `conteudo/conteudojob.py`).

| campo | valor |
|---|---|
| `roteiro`, `roteiro_completo` | como nas outras etapas |
| `palavra`, `tema`, `conta` | do planejamento |
| `material` | `docs/smart-memory/agents/instagram/estrategia/materiais/material-DD-PALAVRA.md`. **Sem esse arquivo o job já nasce `erro`** ("Falta o material da DM"): sem material não se faz pedido. |
| `pedido_modelo`, `pedido`, `registro` | `conteudo/PEDIDO-MODELO.md`, `conteudo/pedidos/PC-DD-PALAVRA.md`, `conteudo/pedidos.md` |
| `sessao_site` | `<PROJETO>` |
| `saida` | `site.json` na pasta do Reel: `{"url": "https://...", "titulo", "resumo", "data"}` (todos obrigatórios) |

Quando a `url` de `site.json` responde, o card vai sozinho para 6 - Automação (a `url` precisa estar no ar: link quebrado segura o card em 5).

### Arquivos do mLabs na pasta do post (Agendamento, Publicado)

- `agendamento.json`: `{"quando": "2026-11-28T18:00:00-03:00", "plataforma": "mlabs", "id": "<id do agendamento>", "status": "agendado", "canais": ["instagram_reels", "tiktok_business"], "url": "", "criado_em": ""}`. `quando` é obrigatório (ISO 8601 com fuso). `canais` aceita os nomes do mLabs e o painel mostra Instagram / TikTok (no card: "IG + TikTok").
- `publicado.json`: `{"posts": [{"canal": "instagram", "id": "<id do post no ar>", "url": "..."}, {"canal": "tiktok", "id": "...", "url": "..."}], "publicado_em": "..."}` (um post só também vale: `{"canal", "id", "url"}`). O id vem de `list_channel_media` do mLabs depois da publicação.

### `automacao` (6 - Automação), antes do agendamento

| campo | valor |
|---|---|
| `formato` | `reel` ou `carrossel` |
| `palavra`, `fluxo`, `material` | palavra do comentário, seção "Fluxo de mensagem" do roteiro, material da DM |
| `plataforma`, `canais` | `mlabs`; Reels `["Instagram", "TikTok"]`, carrossel `["Instagram"]` |
| `gatilho` | Instagram: comentário com a palavra, `targetScope: "all"` + `includingTexts` (palavra única; `excludingTexts` contra colisão). TikTok: só DM por palavra-chave (`dm_tiktok_business`); não há gatilho de comentário. |
| `regras` | fluxo em RASCUNHO (`published: false`) antes da publicação; ativar só depois do "sim" explícito do usuário |
| `saida` | `automacao.json`: `{"flow_id", "canais", "estado": "rascunho" | "testado" | "ativo" | "desativado", "palavra"}` |

Com o job `pronto` e `automacao.json` com `flow_id`, o painel copia `flow_id`, `canais` e `estado` para `job-automacao.json` (campo `resultado`) e registra no log. O painel mostra o estado do fluxo no card e no detalhe. `pronto` não move o card; nos Reels, `estado: "ativo"` (ou job `status: "ativo"`) leva o card sozinho para 7 - Agendamento. `Reels/pipeline/automacao.py DD-PALAVRA` continua extraindo o fluxo do roteiro para `automacao.md` (rascunho de texto, acha a pasta em `Reels/[1-9] - */`).

## Legenda: 3 hashtags

Regra (26/11): a seção "## Legenda" do roteiro termina com **exatamente 3 hashtags** estratégicas. A API devolve `hashtags` (contagem na legenda do roteiro). Diferente de 3: aviso no card do Roteiro (`#N`) e no detalhe; **não bloqueia** (o bloqueio continua só para legenda vazia).

## Regra dos 3 ganchos: variações vivem dentro do card (21/12/2026)
Regra fixa do autor: **todo vídeo nasce com 3 variações de gancho** (mesmo corpo, só a abertura muda), produzidas desde o Roteiro, e **as 3 sempre vão para o Reel de Teste**. Não existe um card por variação: as variações ficam em `<card>/variacoes/G1..Gn/` e o painel mostra um player com botões de letra A, B, C (a pasta é `Gn`; a letra vem de `variacao.json` → `letra`). As 3 vão para o teste **uma por vez, espaçadas, nunca juntas** (regra de 21/12).

| etapa | o que entrega |
|---|---|
| Roteiro | 3 aberturas (`Gn/roteiro.md`) sobre o mesmo corpo, **cada uma com a sua legenda do post em `Gn/legenda.txt`, escrita junto com o roteiro da variação** (a single mostra a legenda da letra selecionada ao lado do vídeo); o `roteiro.md` do card guarda o corpo. CTA pede para seguir o perfil antes de enviar o link/material na DM; a legenda queimada é constante entre variações (variar só na fase 2, depois do gancho vencedor) |
| Áudio | corpo gravado uma vez + 3 aberturas: `Gn/audio-autor.mp3` |
| Vídeo | clone do corpo uma vez + 3 aberturas: `Gn/heygen.mp4` |
| Edição | `Gn/final.mp4` (3 vídeos) |
| Capa | `Gn/capa.png` (3 capas) |
| Aprovação | o autor aprova cada variação (`Gn/variacao.json` → `aprovacao`), na aba "Variações de gancho" da tela do card |
| Reel de Teste | as 3 vão ao ar; cada uma recebe a tag Publicado (`publicado: [{canal, post_id, url, em}]`) e as métricas (`skip`, `watch`, `save`, `views`) |

**Avanço:** o card só sai de Áudio, Vídeo, Edição e Capa quando as 3 variações têm o arquivo da etapa (`faltam_variacoes` no `servidor.py`; espera, não vira erro). **Economia:** o corpo é gravado/gerado uma vez; só as aberturas são geradas 3 vezes.

`variacao.json` (por variação): `{"letra","gancho","status","post_id","publicado":[{"canal","post_id","url","em"}],"skip","watch","save","views","nao_seguidores","veredicto","aprovacao":{"status","por","em"},"observacao"}`. Status: roteiro, gravando, pronta para aprovar, aprovada, no ar, reprovada, promovida.

**Reprovados e Promovidos:** o veredicto do card olha as variações. O card só vai para 10 - Reprovados se TODAS morrerem (skip > 75%); enquanto houver uma em teste ou viva, fica em 9 - Reel de Teste. Só a vencedora é promovida: `POST /promover?id=<card>&variacao=<Gn|original>` (grava `promocao.json` com `variacao` e o job de agendamento aponta para os arquivos dela). Aprovar/reprovar variação: `POST /variacao?id=&variacao=Gn&acao=aprovar|reprovar`. Mídia da variação: `/midia?id=&var=Gn&arq=`.

