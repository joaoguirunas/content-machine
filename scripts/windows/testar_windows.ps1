# Teste de fumaça do Content Machine no Windows. Adaptado para Windows, não testado em máquina real.
# uso: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/windows/testar_windows.ps1 [--sem-render] [--heic foto.heic] [--audio gravacao.m4a]
# Não instala nada no sistema. Confere o Python e chama teste_fumaca.py, que trabalha numa cópia temporária do projeto.
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$env:PYTHONUTF8 = '1'

$python = $null
$prefixo = @()
$candidatos = @()
if ($env:CM_PYTHON) { $candidatos += , @($env:CM_PYTHON) }
$candidatos += , @('py', '-3')
$candidatos += , @('python')
$candidatos += , @('python3')
foreach ($c in $candidatos) {
    $cmd = Get-Command $c[0] -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    $extra = @()
    if ($c.Count -gt 1) { $extra = @($c[1]) }
    & $cmd.Source @extra -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>$null
    if ($LASTEXITCODE -eq 0) { $python = $cmd.Source; $prefixo = $extra; break }
}
if (-not $python) {
    foreach ($nome in @('node', 'ffmpeg', 'git')) {
        $achou = [bool](Get-Command $nome -ErrorAction SilentlyContinue)
        Write-Host ("programa {0}: {1}" -f $nome, $achou)
    }
    Write-Host '[FALHOU] Python 3.9 ou mais novo não encontrado (veja docs/INSTALACAO.md, seção Windows)'
    exit 1
}
& $python @prefixo (Join-Path $PSScriptRoot 'teste_fumaca.py') @args
exit $LASTEXITCODE
