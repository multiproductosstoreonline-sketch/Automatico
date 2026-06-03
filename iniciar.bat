@echo off
REM DenIA - Asistente de IA Autónomo
REM Iniciador para Windows

set TF_CPP_MIN_LOG_LEVEL=3
set TOKENIZERS_PARALLELISM=false

if "%1"=="" (
    echo.
    echo === DenIA ===
    echo.
    echo Uso: iniciar ^<modo^>
    echo.
    echo Modos:
    echo   terminal    Chat interactivo (default)
    echo   web         Servidor web (puerto 8890)
    echo   telegram    Bot de Telegram
    echo   whatsapp    WhatsApp Web
    echo.
    echo Ejemplos:
    echo   iniciar.bat
    echo   iniciar.bat web
    echo   iniciar.bat telegram
    echo.
    python denia\main.py --provider local
    goto :EOF
)

if "%1"=="terminal" python denia\main.py --provider local
if "%1"=="web" python -m uvicorn denia.web.server:app --host 0.0.0.0 --port 8890
if "%1"=="telegram" python denia_gateway.py --telegram
if "%1"=="whatsapp" python denia_gateway.py --whatsapp
