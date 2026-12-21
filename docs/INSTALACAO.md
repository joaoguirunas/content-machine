# Instalação (para o Claude seguir)

Peça ao Claude: "leia docs/INSTALACAO.md e instale o que faltar". Antes de instalar qualquer coisa, ele diz o que vai instalar e espera o "sim".

## 1. Programas (macOS com Homebrew)
```bash
brew install node ffmpeg python
brew install --cask google-chrome
python3 -m pip install --user numpy pillow openai-whisper
```
Linux: instale `nodejs` (18+), `ffmpeg`, `python3`, Chrome ou Chromium, e as mesmas bibliotecas. Chrome em outro lugar: `export CHROME_PATH=/caminho/do/chrome`. O Linux é experimental.

Conferir:
```bash
node -v; ffmpeg -version | head -1; python3 -c "import numpy, PIL"; whisper --help | head -1
```
Na primeira edição o Whisper baixa o modelo `medium` (cerca de 1,5 GB) e o motor instala `puppeteer-core` via npm.

## 2. Configuração
```bash
cp config.example.json config.json
```
Preencha marca, handle, `tts.voice_id`, `avatar.look_id`, canais e `teste_gancho`. `config.json` fica fora do Git. Para mover cards pelo painel, `painel.somente_leitura: false`.

## 3. Conectores (MCP pela sua conta)
No app do Claude: Configurações, Conectores, adicionar e autorizar com o seu login. **Nenhuma chave vai para arquivo do projeto.**

| conector | para quê |
|---|---|
| ElevenLabs | voz (áudio) |
| HeyGen | apresentador em vídeo |
| mLabs | agendar, publicar e criar o fluxo de DM |
| Magnific / Freepik | imagens e clipes |
| Apify | pesquisa de referências e tendências |

Confira pedindo: "liste as minhas vozes", "liste os meus avatares", "liste os meus canais do mLabs".

## 4. Primeiro uso
1. `python3 calendario/Reels/content-machine/servidor.py` e abra `http://localhost:8767` (ou rode `/team-os`, que abre o painel).
2. Troque a marca em `brand/default/` se quiser.
3. Abra os workers: `calendario/Reels/pipeline/SESSOES.md`.
4. Edição: `bash docs/motion-reels/engine/build.sh video.mp4 textos.json saida.mp4`.
