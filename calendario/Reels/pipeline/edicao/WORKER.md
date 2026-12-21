# Worker "4 - Edição" — autor (@seu_perfil): edição por código

A sessão só edita: não gera áudio nem vídeo, não publica, não chama nada pago. Contrato: `Reels/pipeline/FILA.md`.
**Motor do autor:** `docs/motion-reels/` (na raiz do projeto `<PROJETO>`). Leia antes `docs/motion-reels/LEIA-ME.md`, `PROCESSO-EDICAO-COMPLETO.md` e `BRIEF-AGENTE.md` (abertura sempre mostra o autor; sem foto de fundo; azul 1x por tela; Montserrat; sem emoji).
`Reels/pipeline/edicao/editar.py` e `processar_job.py` são o motor do modelo-base (voz + B-roll): **não use para os Reels do autor.**

## Por job
1. Achar job: `ls Reels/4\ -\ Edição/*/job-edicao.json` e escolher um com `"status": "pendente"`. Conferir em `Reels/content-machine/producao.js` que `itens["DD-PALAVRA"].etapa` é `edicao`.
2. Marcar `fazendo` (escrever o job inteiro via `.tmp` + rename, mudando só `status`, `mensagem`, `atualizado_em`):
   `python3 -c "import json,os,sys,time;p=sys.argv[1];j=json.load(open(p));j.update(status=sys.argv[2],mensagem=sys.argv[3],atualizado_em=time.strftime('%Y-%m-%d %H:%M:%S'));json.dump(j,open(p+'.tmp','w'),ensure_ascii=False,indent=2);os.replace(p+'.tmp',p)" "<pasta>/job-edicao.json" fazendo ""`
3. Entradas na pasta do Reel: `heygen.mp4` (avatar 16:9), `audio-autor.mp3`, `roteiro.md`; fatos e "Roteiro de edição" no `entrada.roteiro_completo`. `textos.json` = frases exatas da narração limpa.
4. Editar com o motor (`docs/motion-reels/engine/`), padrão P04 v4: tela dividida desde t=0, legenda palavra a palavra, CTA final "Comenta PALAVRA" com a `entrada.palavra_cta`.
5. Gravar a saída como `final.mp4` na pasta do Reel (9:16, 1080x1920). Conferir ffprobe e quadros (t=0, meio, CTA).
6. Reler o job: se sumiu ou está `cancelado`, pare. Senão marcar `pronto`. O painel leva o card para "5 - Produção de conteúdo".
7. Falhou: marcar `erro` com mensagem curta em pt-BR e parar. Não tentar de novo sozinho.

## Plantão
Conferir a coluna `4 - Edição` a cada poucos minutos (comando em segundo plano que termina quando aparece um `job-edicao.json` pendente). Rode com `bash docs/motion-reels/engine/lock.sh` quando o motor pedir trava (não atrapalhar outras sessões).


## Regra dos 3 ganchos (21/12/2026, regra fixa do autor)
Todo vídeo nasce com **3 variações de gancho**: mesmo corpo, só a abertura muda. As 3 vivem DENTRO do card, em `<card>/variacoes/G1..G3/` (cada uma com `roteiro.md`, áudio, `heygen.mp4`, `final.mp4`, `capa.png`, `legenda.txt` e `variacao.json`), e o painel mostra a letra A, B, C (a pasta continua `Gn`; a letra fica em `variacao.json` no campo `letra`). **Esta etapa (edição) entrega as 3 variações**: monte 3 `final.mp4` (um por `Gn/`), mesma edição do corpo, abertura diferente; o quadro 0 é sempre o autor. O card só avança quando as 3 passaram pela etapa (o servidor espera e registra no log quais faltam). **Economia:** o corpo é gravado/gerado UMA vez; só as aberturas (primeiros ~3 s) são geradas 3 vezes.Card sem `variacoes/` (os antigos) segue sem mudança.

Cada variação tem legenda do post própria em `variacoes/Gn/legenda.txt` (escrita junto com o roteiro da variação; a single mostra a da letra selecionada). A legenda queimada no vídeo é a mesma nas variações: variar só na fase 2, depois do gancho vencedor.
