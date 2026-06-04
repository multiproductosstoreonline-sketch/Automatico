#!/usr/bin/env python3
"""DenIA — Login automático a GitHub Copilot"""
import os
import sys
import json
import subprocess
import webbrowser
import urllib.request
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DENIA_AUTH_PATH = os.path.expanduser("~/.config/denia/auth.json")

def save_token(token, source=""):
    os.makedirs(os.path.dirname(DENIA_AUTH_PATH), exist_ok=True)
    data = {"github-copilot": {"access": token, "type": "oauth", "source": source, "expires": 0}}
    with open(DENIA_AUTH_PATH, "w") as f:
        json.dump(data, f, indent=2)
    os.environ["COPILOT_TOKEN"] = token
    print(f"✅ Token guardado en {DENIA_AUTH_PATH}")

def try_gh_cli():
    print("🔍 Buscando token con GitHub CLI (gh)...")
    try:
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            token = r.stdout.strip()
            save_token(token, "gh-cli")
            return True
    except FileNotFoundError:
        print("   GitHub CLI (gh) no instalado")
    except Exception as e:
        print(f"   Error: {e}")
    return False

def try_existing_files():
    print("🔍 Buscando en ubicaciones conocidas...")
    paths = [
        "~/.local/share/opencode/auth.json",
        "~/.config/opencode/auth.json",
        "~/.opencode/auth.json",
        "~/.vscode/auth.json",
        "~/.config/github-copilot/auth.json",
        "~/.config/github-copilot/hosts.json",
        "~/Library/Application Support/opencode/auth.json",
        "~/AppData/Local/opencode/auth.json",
        ".env",
    ]
    env_token = os.environ.get("COPILOT_TOKEN", "")
    if env_token:
        save_token(env_token, "env-var")
        return True

    if os.path.exists(".env"):
        with open(".env") as f:
            for line in f:
                if line.startswith("COPILOT_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip("\"'")
                    if token:
                        save_token(token, ".env")
                        return True

    for p in paths:
        full = os.path.expanduser(p)
        if os.path.exists(full):
            try:
                with open(full) as f:
                    data = json.load(f)
                gh = data.get("github-copilot", data.get("copilot", {}))
                token = gh.get("access", gh.get("token", ""))
                if token:
                    save_token(token, p)
                    return True
            except:
                pass

    # Windows: buscar en registro o AppData
    if sys.platform == "win32":
        for base in [os.environ.get("LOCALAPPDATA", ""), os.environ.get("APPDATA", "")]:
            for fname in ["GitHub Copilot/hosts.json", "github-copilot/hosts.json"]:
                path = os.path.join(base, fname)
                if os.path.exists(path):
                    try:
                        with open(path) as f:
                            data = json.load(f)
                        token = data.get("token", "")
                        if token:
                            save_token(token, path)
                            return True
                    except:
                        pass
    return False

def try_device_login():
    """Flujo OAuth de dispositivo GitHub"""
    print("\n🌐 Abriendo navegador para iniciar sesión con GitHub...")
    print("   (Si no se abre, copia la URL manualmente)\n")

    client_id = "Iv1.fb2d6e0e05ef0c6e"  # GitHub Copilot client ID
    scope = "read:user,user:email,copilot"

    # Paso 1: Pedir código de dispositivo
    try:
        req = urllib.request.Request(
            "https://github.com/login/device/code",
            data=urllib.parse.urlencode({
                "client_id": client_id,
                "scope": scope,
            }).encode(),
            headers={"Accept": "application/json"},
        )
        resp = json.loads(urllib.request.urlopen(req).read())
        device_code = resp["device_code"]
        user_code = resp["user_code"]
        verification_uri = resp["verification_uri"]
        interval = resp.get("interval", 5)

        print(f"╔══════════════════════════════════════════════╗")
        print(f"║   🔑 Código de verificación: {user_code}  ║")
        print(f"║                                              ║")
        print(f"║   1. Abre: {verification_uri}")
        print(f"║   2. Ingresa el código: {user_code}")
        print(f"║                                              ║")
        print(f"║   Esperando confirmación...                  ║")
        print(f"╚══════════════════════════════════════════════╝\n")

        webbrowser.open(f"{verification_uri}?user_code={user_code}")

        # Paso 2: Esperar confirmación
        import time
        for _ in range(120):  # 10 minutos máximo
            time.sleep(interval)
            try:
                req = urllib.request.Request(
                    "https://github.com/login/oauth/access_token",
                    data=urllib.parse.urlencode({
                        "client_id": client_id,
                        "device_code": device_code,
                        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    }).encode(),
                    headers={"Accept": "application/json"},
                )
                resp = json.loads(urllib.request.urlopen(req).read())
                if "access_token" in resp:
                    token = resp["access_token"]
                    save_token(token, "device-login")
                    print("✅ ¡Autenticación exitosa!")
                    return True
                if resp.get("error") == "authorization_pending":
                    continue
                if resp.get("error") == "slow_down":
                    interval += 5
                    continue
            except:
                continue

        print("❌ Tiempo de espera agotado. Intenta de nuevo.")
    except Exception as e:
        print(f"❌ Error en login: {e}")
    return False

def main():
    print("╔══════════════════════════════════════════════════╗")
    print("║     🔑 DenIA — Login GitHub Copilot             ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    if try_existing_files():
        print("\n✅ DenIA usará GitHub Copilot automáticamente.")
        print("   Ejecuta: python3 -m denia.main\n")
        return

    if try_gh_cli():
        print("\n✅ Token obtenido desde GitHub CLI.\n")
        return

    print("❌ No se encontró token de Copilot.")
    print()
    choice = input("¿Quieres iniciar sesión en GitHub ahora? (s/N): ").strip().lower()
    if choice in ("s", "si", "sí", "y", "yes"):
        try_device_login()
    else:
        print()
        print("Puedes obtener el token manualmente:")
        print("  1. Abre VS Code")
        print("  2. Ctrl+Shift+P → 'Copilot: Sign In'")
        print("  3. Luego busca en ~/.config/github-copilot/hosts.json")
        print("  4. Copia el 'token' y pégalo en tu .env:")
        print("     echo 'COPILOT_TOKEN=gho_tu_token' >> .env")
        print()
        print("O usa: python3 -m denia.setup")

if __name__ == "__main__":
    main()
