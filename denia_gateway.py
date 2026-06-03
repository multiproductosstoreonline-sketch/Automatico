#!/usr/bin/env python3
"""
DenIA Gateway - Multi-canal (Telegram, WhatsApp, Web, Terminal)
Corre el agente DenIA en múltiples canales simultáneamente.
"""
import os
import sys
import argparse
import signal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from denia.channels import ChannelManager
from denia.channels.telegram import TelegramChannel
from denia.channels.whatsapp import WhatsAppChannel
from denia.providers import list_providers, set_api_key


def main():
    parser = argparse.ArgumentParser(description="DenIA Gateway - Multi-canal")
    parser.add_argument("--provider", "-p", default="copilot", help="Proveedor LLM")
    parser.add_argument("--model", "-m", help="Modelo específico")
    parser.add_argument("--telegram", action="store_true", help="Iniciar canal Telegram")
    parser.add_argument("--whatsapp", action="store_true", help="Iniciar canal WhatsApp")
    parser.add_argument("--all", action="store_true", help="Iniciar todos los canales")
    parser.add_argument("--set-key", nargs=2, metavar=("PROVIDER", "KEY"),
                        help="Configurar API key")
    parser.add_argument("--list-providers", action="store_true", help="Listar proveedores")

    args = parser.parse_args()

    if args.list_providers:
        for k, v in list_providers().items():
            print(f"  {k}: {v}")
        return

    if args.set_key:
        set_api_key(args.set_key[0], args.set_key[1])
        return

    if not any([args.telegram, args.whatsapp, args.all]):
        parser.print_help()
        print("\nEjemplos:")
        print("  denia_gateway --telegram")
        print("  denia_gateway --whatsapp")
        print("  denia_gateway --all")
        return

    manager = ChannelManager(provider=args.provider)

    if args.telegram or args.all:
        manager.register(TelegramChannel())

    if args.whatsapp or args.all:
        manager.register(WhatsAppChannel())

    def shutdown(sig, frame):
        print("\nDeteniendo gateway...")
        manager.stop_all()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print(f"=== DenIA Gateway ===")
    print(f"Proveedor: {args.provider}")
    print(f"Canales: {', '.join(manager.channels.keys())}")
    print("Presiona Ctrl+C para detener\n")

    manager.start_all()

    try:
        signal.pause()
    except:
        pass


if __name__ == "__main__":
    main()
