# Ajustes para Git Bash (Windows). Adaptado para Windows, não testado em máquina real.
# Carregado com "." pelos hooks e scripts só quando uname é MINGW, MSYS ou CYGWIN.
# Define python3 (CM_PYTHON, python3, python ou py -3; o atalho da Microsoft Store não serve),
# força UTF-8, tira o \r da saída do Python e completa o PATH com ffmpeg e whisper.
export PYTHONUTF8=1
CM_PY=""; CM_PYARG=""
for _c in ${CM_PYTHON:+"$CM_PYTHON"} python3 python py; do
  _p=$(type -P "$_c" 2>/dev/null) || continue
  _a=""; [ "$_c" = "py" ] && _a="-3"
  if "$_p" $_a -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >/dev/null 2>&1; then
    CM_PY="$_p"; CM_PYARG="$_a"; break
  fi
done
unset _c _p _a

python3() {
  [ -n "$CM_PY" ] || { echo "Python 3.9+ não encontrado (veja docs/INSTALACAO.md)" >&2; return 127; }
  "$CM_PY" $CM_PYARG "$@" | tr -d '\r'
  return "${PIPESTATUS[0]}"
}

_cm_add() {  # acrescenta pasta do Windows (ou Git Bash) no fim do PATH, se existir
  [ -n "$1" ] || return 0
  _d=$(cygpath -u "$1" 2>/dev/null) || return 0
  [ -d "$_d" ] && PATH="$PATH:$_d"
  return 0
}
[ -n "${FFMPEG_PATH:-}" ] && PATH="$(dirname "$(cygpath -u "$FFMPEG_PATH")"):$PATH"
_cm_add "${LOCALAPPDATA:+$LOCALAPPDATA/Microsoft/WinGet/Links}"
_cm_add 'C:/ffmpeg/bin'
_cm_add 'C:/ProgramData/chocolatey/bin'
_cm_add "${USERPROFILE:+$USERPROFILE/scoop/shims}"
if [ -n "$CM_PY" ]; then
  _cm_add "$(python3 -c "import sysconfig; print(sysconfig.get_path('scripts'))" 2>/dev/null)"
  _cm_add "$(python3 -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))" 2>/dev/null)"
fi
export PATH
