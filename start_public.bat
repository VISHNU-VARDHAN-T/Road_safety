@echo off
setlocal
cd /d "%~dp0"
if not exist .env (
  copy .env.example .env >nul
  powershell -NoProfile -Command "$p='.env'; $rng=[Security.Cryptography.RandomNumberGenerator]::Create(); $bytes=New-Object byte[] 32; $rng.GetBytes($bytes); $secret=([BitConverter]::ToString($bytes)).Replace('-','').ToLower(); $content=Get-Content -Raw $p; $content=[regex]::Replace($content,'(?m)^JWT_SECRET_KEY=.*$','JWT_SECRET_KEY='+$secret); [IO.File]::WriteAllText($p,$content,(New-Object System.Text.UTF8Encoding($false)))"
  echo Created .env with a generated JWT signing secret. Keep this file private.
)
powershell -NoProfile -Command "$p='.env'; $content=Get-Content -Raw $p; if($content -match '(?m)^JWT_SECRET_KEY=(replace-with-a-long-random-secret-before-sharing|dev-only-change-me-before-public-testing)$'){ $rng=[Security.Cryptography.RandomNumberGenerator]::Create(); $bytes=New-Object byte[] 32; $rng.GetBytes($bytes); $secret=([BitConverter]::ToString($bytes)).Replace('-','').ToLower(); $content=[regex]::Replace($content,'(?m)^JWT_SECRET_KEY=.*$','JWT_SECRET_KEY='+$secret); [IO.File]::WriteAllText($p,$content,(New-Object System.Text.UTF8Encoding($false))) }"
for /f "tokens=1,2 delims==" %%A in ('findstr /b "PUBLIC_PORT=" .env') do set PUBLIC_PORT=%%B
if not defined PUBLIC_PORT set PUBLIC_PORT=8080
docker compose up --build -d
if errorlevel 1 exit /b 1
echo Waiting for the API health endpoint...
powershell -NoProfile -Command "$url='http://127.0.0.1:%PUBLIC_PORT%/api/v1/health'; for($i=0;$i -lt 30;$i++){try { Invoke-RestMethod $url -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep -Seconds 2 }}; exit 1"
if errorlevel 1 (
  echo Application health check failed. Check: docker compose logs backend web
  exit /b 1
)
echo Local app is ready at http://localhost:%PUBLIC_PORT%
where cloudflared >nul 2>nul
if not errorlevel 1 (
  echo Starting Cloudflare Quick Tunnel. Share the HTTPS URL printed below. Ctrl+C stops tunnel.
  cloudflared tunnel --url http://127.0.0.1:%PUBLIC_PORT%
  exit /b %errorlevel%
)
where ngrok >nul 2>nul
if not errorlevel 1 (
  echo Starting ngrok. A configured account/authtoken may be required.
  ngrok http %PUBLIC_PORT%
  exit /b %errorlevel%
)
echo Install cloudflared or ngrok and rerun this script.
echo Cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
echo ngrok: https://ngrok.com/download
exit /b 2
