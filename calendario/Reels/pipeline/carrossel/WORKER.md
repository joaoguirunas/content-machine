# Sessões de carrossel

Colunas em `Carrosséis/<N - Coluna>/DD-C-PALAVRA/`: 1 Roteiro, 2 Criação de imagens, 3 Produção, 4 Finalização, 5 Finalizado, 6 Automação, 7 Agendamento, 8 Publicado. Formato dos arquivos: `CONTRATO.md`.

## Criação de imagens (`job-video.json`)
1. Leia `cenas.json`; junte `prompt_padrao` a cada prompt.
2. Simule o custo, diga o total e espere o "sim". Uma geração por imagem, sem repetir.
3. Capa em vídeo é opcional: clipe 9:16 de 3 a 4 s (`capa-clipe.mp4`). Imagens: `imagem-NN.png`, 4:5.
4. Revise: sem texto legível, rosto na faixa certa, mãos sem deformação.

## Produção (`job-edicao.json`)
```bash
python3 "Reels/pipeline/carrossel/processar_job.py" --esperar --etapa edicao
python3 "Reels/pipeline/carrossel/processar_job.py" DD-C-PALAVRA --etapa edicao
```
Depois abra cada `slide-NN.png` e a folha de contato: nada cortado, nada sobre o rosto, um destaque por tela.

## Finalização (`job-finalizacao.json`)
```bash
python3 "Reels/pipeline/carrossel/processar_job.py" DD-C-PALAVRA --etapa finalizacao
```
Confira o `pacote-postagem.txt` e o `conferencia.txt` (sem `FALHA`).

Para testar sem a fila: `python3 Reels/pipeline/carrossel/renderizar.py <pasta-com-carrossel.json>`.
Erro: o job fica `erro`. Não tente de novo sozinho. Nada é publicado por estas sessões.
