#!/bin/bash
# ========================================
#  DenIA - Asistente de IA Autónomo
#  Gateway multi-canal + Terminal
# ========================================

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

export TF_CPP_MIN_LOG_LEVEL=3
export TOKENIZERS_PARALLELISM=false

MODE="${1:-terminal}"

case "$MODE" in
    terminal|chat)
        python3 denia/main.py "$@"
        ;;
    gateway)
        shift
        python3 denia_gateway.py "$@"
        ;;
    telegram)
        python3 denia_gateway.py --telegram "$@"
        ;;
    whatsapp)
        python3 denia_gateway.py --whatsapp "$@"
        ;;
    web)
        python3 -m uvicorn denia.web.server:app --host 0.0.0.0 --port 8890
        ;;
    *)
        echo "DenIA - Asistente de IA Autónomo"
        echo ""
        echo "Uso: ./iniciar.sh <modo> [opciones]"
        echo ""
        echo "Modos:"
        echo "  terminal    Modo chat interactivo (default)"
        echo "  gateway     Inicia todos los canales"
        echo "  telegram    Solo canal Telegram"
        echo "  whatsapp    Solo canal WhatsApp"
        echo "  web         Servidor web (puerto 8890)"
        echo ""
        echo "Opciones:"
        echo "  --provider <nombre>  Proveedor LLM (copilot, groq, openai, local)"
        echo "  --model <nombre>     Modelo específico"
        echo ""
        echo "Ejemplos:"
        echo "  ./iniciar.sh                        # Chat terminal con Copilot"
        echo "  ./iniciar.sh telegram               # Bot de Telegram"
        echo "  ./iniciar.sh gateway --all           # Todos los canales"
        echo "  ./iniciar.sh terminal --provider local  # Modo local (sin API)"
        ;;
esac
