param(
    [Parameter(Mandatory = $true)][string]$root,
    [Parameter(Mandatory = $true)][string]$plano
)

function Finalizar {
    Read-Host "Pressione Enter para fechar"
    exit
}

if (-not (Test-Path -LiteralPath $root)) {
    Write-Host "O diretório '$root' não existe." -ForegroundColor Red
    Finalizar
}

if (-not (Test-Path -LiteralPath $plano)) {
    Write-Host "O arquivo de plano '$plano' não existe." -ForegroundColor Red
    Finalizar
}

Set-Location -LiteralPath $root

$dados = Get-Content -LiteralPath $plano -Raw -Encoding UTF8 | ConvertFrom-Json
$branches = @($dados.branches)

if ($branches.Count -eq 0) {
    Write-Host "Nenhuma branch para remover." -ForegroundColor Yellow
    Finalizar
}

Write-Host "Repositório: $root" -ForegroundColor Cyan
Write-Host "Branch de análise (protegida): $($dados.base)" -ForegroundColor Cyan
Write-Host "Autor: $($dados.autor)" -ForegroundColor Cyan
Write-Host "Branches candidatas: $($branches.Count)" -ForegroundColor Cyan

$removidas = 0
$mantidas = 0
$falhas = 0

foreach ($branch in $branches) {
    $nome = $branch.nome
    $onde = @()
    if ($branch.local) { $onde += "local" }
    if ($branch.remota) { $onde += "origin" }
    $textoOnde = $onde -join " + "

    if ($branch.mergeada) {
        $situacao = "mergeada em $($dados.base)"
        $corSituacao = "Green"
    } else {
        $situacao = "NÃO mergeada em $($dados.base)"
        $corSituacao = "Yellow"
    }

    Write-Host ""
    Write-Host "Branch: $nome" -ForegroundColor Cyan
    Write-Host "  Existe em: $textoOnde"
    Write-Host "  Situação: $situacao" -ForegroundColor $corSituacao

    $resposta = Read-Host "Deseja realmente remover a branch '$nome' ($textoOnde)? (s/n)"
    if ($resposta -notmatch "^[Ss]$") {
        Write-Host "Branch '$nome' mantida." -ForegroundColor Yellow
        $mantidas++
        continue
    }

    $falhou = $false

    if ($branch.local) {
        git branch -D $nome
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Branch local '$nome' removida." -ForegroundColor Green
        } else {
            Write-Host "Falha ao remover a branch local '$nome'." -ForegroundColor Red
            $falhou = $true
        }
    }

    if ($branch.remota) {
        git push origin --delete $nome
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Branch remota '$nome' removida de 'origin'." -ForegroundColor Green
        } else {
            Write-Host "Falha ao remover a branch remota '$nome'." -ForegroundColor Red
            $falhou = $true
        }
    }

    if ($falhou) { $falhas++ } else { $removidas++ }
}

Remove-Item -LiteralPath $plano -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Limpeza finalizada: $removidas removida(s), $mantidas mantida(s), $falhas com falha." -ForegroundColor Green
Finalizar