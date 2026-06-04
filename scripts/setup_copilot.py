#!/usr/bin/env python3
"""Configura GitHub Copilot para DenIA — busca el token o guía al usuario"""
import os
import json
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def find_copilot_token():
    paths = [
        "~/.local/share/opencode/auth.json",
        "~/.config/opencode/auth.json",
        "~/.opencode/auth.json",
        "~/Library/Application Support/opencode/auth.json",
        "~/.vscode/auth.json",
        "~/.config/github-copilot/auth.json",
        "~/AppData/Local/opencode/auth.json",
    ]
    for p in paths:
        full = os.path.expanduser(p)
        if os.path.exists(full):
            try:
                with open(full) as f:
                    data = json.load(f)
                gh = data.get("github-copilot", {})
                token = gh.get("access", "")
                if token:
                    return token, full
            except:
                pass
    return None, None

def setup_copilot():
    print("╔══════════════════════════════════════════════════╗")
    print("║     🔑 Configurar GitHub Copilot en DenIA       ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    token, path = find_copilot_token()
    if token:
        print(f"✅ Token encontrado en: {path}")
        print(f"   Token: {token[:10]}...{token[-4:]}")
        print()
        print("   DenIA usará GitHub Copilot automáticamente.")
        print("   Ejecuta: DENIA_PROVIDER=copilot python3 -m denia.main")
        return True

    print("❌ No se encontró token de GitHub Copilot.")
    print()
    print("Para usar Copilot en DenIA necesitas:")
    print()
    print("Opción 1 — Instalar OpenCode (recomendado):")
    print("  winget install OpenCode  (Windows)")
    print("  brew install opencode   (Mac)")
    print("  Abre OpenCode, inicia sesión con GitHub")
    print("  OpenCode guarda el token automáticamente")
    print()
    print("Opción 2 — Manual (si ya tienes Copilot en VS Code):")
    print("  Busca el token en:")
    print("    ~/.vscode/auth.json")
    print("    ~/.config/github-copilot/auth.json")
    print("  Copia el campo 'access' de 'github-copilot'")
    print()
    print("Opción 3 — Usar Groq (gratis, sin instalación):")
    print("  1. Ve a https://console.groq.com")
    print("  2. Crea una API key")
    print("  3. Ejecuta:")
    print("     GROQ_API_KEY=gsk_tu_key DENIA_PROVIDER=groq python3 -m denia.main")
    print()
    print("Opción 4 — Ollama (local, con herramientas):")
    print("  curl -fsSL https://ollama.com/install.sh | sh")
    print("  ollama pull llama3.2:3b")
    print("  DENIA_PROVIDER=ollama python3 -m denia.main")

    return False

if __name__ == "__main__":
    setup_copilot()
