#!/usr/bin/env python3
"""Asistente de configuración interactivo para DenIA"""

import os
import sys
import shutil
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from denia.config_loader import load_config, save_config, CONFIG_DIR
from denia.providers import list_providers, set_api_key as set_provider_key

W = shutil.get_terminal_size().columns

C = type("C", (), {
    "CYAN": "\033[96m", "GREEN": "\033[92m", "YELLOW": "\033[93m",
    "RED": "\033[91m", "BLUE": "\033[94m", "MAGENTA": "\033[95m",
    "BOLD": "\033[1m", "DIM": "\033[2m", "RESET": "\033[0m",
    "CHECK": "\033[92m✓\033[0m", "CROSS": "\033[91m✗\033[0m",
    "ARROW": "\033[94m→\033[0m"
})()

def header(title):
    print(f"\n{C.CYAN}{C.BOLD}╔{'═'*(W-2)}╗{C.RESET}")
    left = (W - len(title)) // 2
    print(f"{C.CYAN}{C.BOLD}║{' '*left}{title}{' '*(W-left-len(title)-2)}║{C.RESET}")
    print(f"{C.CYAN}{C.BOLD}╚{'═'*(W-2)}╝{C.RESET}\n")

def menu(title, options, prompt="Selecciona una opción"):
    print(f"\n{C.YELLOW}{C.BOLD}{title}{C.RESET}")
    print(f"{C.DIM}{'─'*min(W,50)}{C.RESET}")
    for i, (key, label, _) in enumerate(options, 1):
        print(f"  {C.GREEN}{i}{C.RESET}. {label}")
    print()
    while True:
        try:
            choice = input(f"  {C.ARROW} {prompt} (1-{len(options)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(options):
                return options[idx]
            print(f"  {C.RED}Opción inválida. Intenta de 1 a {len(options)}{C.RESET}")
        except (ValueError, IndexError):
            print(f"  {C.RED}Número inválido{C.RESET}")

def ask(question, default=None):
    d = f" [{default}]" if default else ""
    val = input(f"  {C.ARROW} {question}{d}: ").strip()
    return val if val else (default or "")

def yesno(question, default=True):
    opts = "Y/n" if default else "y/N"
    val = input(f"  {C.ARROW} {question} ({opts}): ").strip().lower()
    if not val:
        return default
    return val in ("y", "yes", "s", "si", "sí")

def section(title):
    print(f"\n  {C.BOLD}{C.CYAN}▸ {title}{C.RESET}")
    print(f"  {C.DIM}{'─'*min(W-2,48)}{C.RESET}")

def status(label, ok):
    icon = f"{C.GREEN}✓{C.RESET}" if ok else f"{C.RED}✗{C.RESET}"
    print(f"    {icon} {label}")


def setup_providers(cfg):
    section("PROVEEDORES LLM")
    print(f"  {C.DIM}Elige qué proveedor usar por defecto y configura sus API keys.{C.RESET}\n")

    provs = list_providers()
    names = list(provs.keys())
    labels = [f"{p} — {provs[p]}" for p in names]

    chosen = menu("Proveedor por defecto:", list(zip(names, labels, names)))

    cfg["provider"]["default"] = chosen[2]
    prov_cfg = cfg["provider"].get(chosen[2], {})

    if chosen[2] != "local":
        current_key = prov_cfg.get("api_key", "") or ""
        if current_key:
            status(f"API key configurada para {chosen[2]}", True)
            if yesno("¿Cambiarla?", False):
                key = ask("API key")
                if key:
                    set_provider_key(chosen[2], key)
                    cfg["provider"][chosen[2]]["api_key"] = key
                    cfg["provider"][chosen[2]]["enabled"] = True
        else:
            status(f"API key para {chosen[2]}", False)
            key = ask("API key (deja vacío para saltar)")
            if key:
                set_provider_key(chosen[2], key)
                cfg["provider"][chosen[2]]["api_key"] = key
                cfg["provider"][chosen[2]]["enabled"] = True

        model = ask("Modelo (deja vacío para default)", prov_cfg.get("model", ""))
        if model:
            cfg["provider"][chosen[2]]["model"] = model

    provs_extra = [n for n in names if n != chosen[2] and n != "local"]
    if provs_extra:
        if yesno("¿Configurar otro proveedor?", False):
            for p in provs_extra:
                if yesno(f"¿Configurar {p}?", False):
                    key = ask(f"API key para {p}")
                    if key:
                        set_provider_key(p, key)
                        cfg["provider"][p]["api_key"] = key
                        cfg["provider"][p]["enabled"] = True
                    model = ask("Modelo", cfg["provider"][p].get("model", ""))
                    if model:
                        cfg["provider"][p]["model"] = model

    return cfg


def setup_agent(cfg):
    section("MODO DEL AGENTE")
    modes = [
        ("normal", "🤖 Normal — Pregunta antes de ejecutar acciones"),
        ("plan",   "📋 Plan — Solo planifica, no ejecuta nada"),
        ("auto",   "⚡ Autónomo — Ejecuta directamente sin confirmar"),
    ]
    chosen = menu("Modo de operación:", list(zip([m[0] for m in modes], [m[1] for m in modes], modes)))

    mode_name = chosen[2][0]
    cfg["agent"]["mode"] = mode_name

    print(f"\n  {C.GREEN}Modo: {mode_name}{C.RESET}")

    if yesno("¿Activar auto-reflexión? (DenIA analiza su progreso cada 3 pasos)", True):
        cfg["agent"]["auto_reflection"] = True

    if yesno("¿Activar detección de bucles?", True):
        cfg["agent"]["loop_detection"] = True

    if yesno("¿Activar memoria episódica? (recuerda aciertos y errores)", True):
        cfg["agent"]["episodic_memory"] = True

    max_it = ask("Máximo de iteraciones por tarea", str(cfg["agent"].get("max_iterations", 15)))
    if max_it.isdigit():
        cfg["agent"]["max_iterations"] = int(max_it)

    return cfg


def setup_project(cfg):
    section("PROYECTO: PREOPERATORIO NOVA")
    print(f"  {C.DIM}Vincula DenIA al proyecto de automatización de preoperacionales.{C.RESET}\n")

    path = ask("Ruta del proyecto", "/tmp/preoperatorio-nova")
    if os.path.isdir(path):
        cfg["projects"]["preoperatorio-nova"] = {
            "path": path,
            "description": "Automatización de preoperacionales en ConectarTV",
            "provider": cfg["provider"]["default"],
            "commands": {
                "daily": "node run-davey.js",
                "worker": "node worker.js",
                "scheduler": "node scheduler.js",
                "reactivate": "node reactivate-all.js",
                "users": f'cd {path} && node -e "const{{all}}=require(\'./lib/db\');(async()=>{{const u=await all(\'SELECT id,nombre,email,active,km_actual FROM users\');console.table(u)}})()"'
            },
            "scripts": {
                "run-davey": f"cd {path} && node run-davey.js",
                "run-joscar": f"cd {path} && node run-joscar.js",
                "run-rober": f"cd {path} && node run-rober.js",
                "seed": f"cd {path} && node seed-users.js",
                "logs": f"cat {path}/logs/worker.log"
            }
        }
        status("Proyecto configurado", True)
    else:
        print(f"  {C.YELLOW}La ruta no existe. Se guardará la configuración pero no se validará.{C.RESET}")
        cfg["projects"]["preoperatorio-nova"] = {"path": path}

    return cfg


def setup_ui(cfg):
    section("INTERFAZ")
    if yesno("¿Mostrar las herramientas que DenIA usa en tiempo real?", True):
        cfg["ui"]["show_tool_calls"] = True
    if yesno("¿Mostrar el proceso de pensamiento de DenIA?", True):
        cfg["ui"]["show_thinking"] = True
    if yesno("¿Modo compacto? (menos texto, más directo)", False):
        cfg["ui"]["compact_mode"] = True
    return cfg


def main():
    header("🏗️  DENIA — ASISTENTE DE CONFIGURACIÓN")

    print(f"  {C.DIM}Bienvenido al setup interactivo de DenIA.{C.RESET}")
    print(f"  {C.DIM}Vamos a configurar tu agente paso a paso.{C.RESET}\n")

    cfg = load_config()
    os.makedirs(CONFIG_DIR, exist_ok=True)

    steps = [
        ("Proveedores", setup_providers),
        ("Modo del agente", setup_agent),
        ("Proyecto", setup_project),
        ("Interfaz", setup_ui),
    ]

    for name, func in steps:
        header(f"📌 {name}")
        cfg = func(cfg)

    header("💾 GUARDAR CONFIGURACIÓN")
    path = ask("Ruta para guardar", os.path.join(CONFIG_DIR, "denia.json"))
    save_config(cfg, path)

    print()
    print(f"  {C.GREEN}{C.BOLD}╔{'═'*(W-6)}╗{C.RESET}")
    print(f"  {C.GREEN}{C.BOLD}║  ✅  CONFIGURACIÓN GUARDADA EXITOSAMENTE  ║{C.RESET}")
    print(f"  {C.GREEN}{C.BOLD}╚{'═'*(W-6)}╝{C.RESET}")
    print()
    print(f"  {C.ARROW} Para iniciar DenIA: python3 -m denia.main")
    print(f"  {C.ARROW} Para cambiar modo:  !modo normal|plan|auto")
    print(f"  {C.ARROW} Para cambiar proveedor: !provider groq|openai|...")
    print()

    if yesno("¿Iniciar DenIA ahora?", True):
        from denia.main import main as start_denia
        start_denia()


if __name__ == "__main__":
    main()
