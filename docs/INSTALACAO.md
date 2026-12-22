# Instalação (para o Claude seguir)

Peça ao Claude: "leia docs/INSTALACAO.md e instale o que faltar". Antes de instalar qualquer coisa, ele diz o que vai instalar e espera o "sim".

**Windows:** siga a seção 1-W no lugar da seção 1 e depois continue na seção 2.

## 1. Programas (macOS com Homebrew)
```bash
brew install node ffmpeg python
brew install --cask google-chrome
python3 -m pip install --user numpy pillow openai-whisper
```
Linux: instale `nodejs` (22+), `ffmpeg`, `python3`, Chrome ou Chromium, e as mesmas bibliotecas. Chrome em outro lugar: `export CHROME_PATH=/caminho/do/chrome`. O Linux é experimental.

Conferir:
```bash
node -v; ffmpeg -version | head -1; python3 -c "import numpy, PIL"; whisper --help | head -1
```
Na primeira edição o Whisper baixa o modelo `medium` (cerca de 1,5 GB) e o motor instala `puppeteer-core` via npm.

## 1-W. Windows 10 ou 11

**Windows é experimental.** O alvo é o Windows 10/11 nativo, sem WSL. O **Git for Windows é requisito**: é o Git Bash dele que roda os hooks e os scripts do `team-os`.

O que foi testado até agora:
- **Em Windows: nada ainda.** O teste automático (`.github/workflows/windows-fumaca.yml`) ainda não rodou e nenhum computador real foi usado.
- No Mac: o mesmo teste rápido (`scripts/windows/teste_fumaca.py`), que exercita os hooks, os scripts, o painel, um carrossel, uma capa e um vídeo curto.

Se algum passo falhar, mostre o erro ao Claude e registre o que aconteceu.

Instruções para o Claude (quem usa o app não precisa abrir terminal; diga o que vai instalar e espere o "sim"):

1. Confira o que já existe, um comando por vez: `git --version`, `py -3 --version`, `node -v`, `ffmpeg -version`.
2. Instale só o que faltar, com o `winget` (o Windows pode pedir permissão numa janela; quem confirma é a pessoa):
   ```bash
   winget install -e --id Git.Git
   winget install -e --id Python.Python.3.12
   winget install -e --id OpenJS.NodeJS.LTS
   winget install -e --id Gyan.FFmpeg
   winget install -e --id Google.Chrome
   ```
3. Depois de instalar, peça para **fechar o app do Claude por completo e abrir de novo** (só assim o PATH novo aparece).
4. Bibliotecas do Python (o Whisper é grande e demora):
   ```bash
   py -3 -m pip install --user numpy pillow openai-whisper
   ```
5. Na pasta do projeto, prepare e confira:
   ```bash
   py -3 scripts/windows/preparar.py
   ```
   Ele confere Python, Node (22+), ffmpeg, Chrome e Git Bash e aponta `.claude/launch.json` para o Python encontrado, para o painel abrir pelo app. Só continue quando ele terminar sem `FALTA`.
6. Teste rápido (roda numa cópia temporária, sem mexer no seu projeto; leva alguns minutos):
   ```bash
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/windows/testar_windows.ps1
   ```

Regras para o Claude no Windows:
- Onde a documentação diz `python3`, use `py -3` (o `python3` solto costuma ser só o atalho da Microsoft Store).
- Use o Git Bash para os scripts `.sh`, com caminhos entre aspas e barras `/` (ex.: `"C:/cm/content-machine"`).
- Programa instalado fora do padrão: defina a variável de ambiente `CHROME_PATH`, `FFMPEG_PATH` (caminho do `ffmpeg.exe`) ou `CM_PYTHON`.
- Clone numa pasta curta (ex.: `C:/cm`) se aparecer erro de caminho longo, e prefira uma pasta que não esteja sendo sincronizada enquanto um render roda.
- Se o painel disser que não conseguiu mover uma pasta, feche o arquivo da pasta que estiver aberto (player, visualizador) e tente de novo.

### `/team-os` no Windows

Os hooks e os scripts do `team-os` rodam no Git Bash, que o app do Claude usa por padrão quando o Git for Windows está instalado. Se o app não achar o Git Bash (instalação fora do padrão), defina a variável `CLAUDE_CODE_GIT_BASH_PATH` com o caminho do `bash.exe` e abra uma sessão nova.
- Os teammates funcionam no modo padrão (todos na mesma janela). Painéis divididos pedem tmux e não fazem parte do suporte a Windows.
- O painel e os workers não dependem do `team-os`. Se o `/team-os` falhar, abra o painel pelo app (configuração `content-machine` do `.claude/launch.json`), rode os workers em sessões separadas (`calendario/Reels/pipeline/SESSOES.md`) e registre o erro.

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
