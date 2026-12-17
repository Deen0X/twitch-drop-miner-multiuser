# Sincroniza incidencias de Telegram desde produccion a data/reports local.
# Best-effort: si el servidor no responde, avisa y termina con exito.
$key    = "$env:USERPROFILE\.ssh\dnx_deploy_ed25519"
$remote = "dnx@192.168.88.115:/home/dnx/myproyects/twitch-miner-multi-new/data/reports"
$local  = Join-Path (Split-Path -Parent $PSScriptRoot) "data"

New-Item -ItemType Directory -Force -Path $local | Out-Null

if (-not (Test-Path $key)) {
    Write-Host "[reports] No se encontro la clave SSH; se omitió el pull."
    exit 0
}

try {
    & scp -i $key -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o ConnectTimeout=8 -r "$remote" $local 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[reports] No se pudo sincronizar (servidor no disponible)."
    }
} catch {
    Write-Host "[reports] No se pudo sincronizar: $($_.Exception.Message)"
}
exit 0
