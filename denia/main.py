#!/usr/bin/env python3
import sys
import os
import argparse
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from denia.knowledge_base import KnowledgeBase
from denia.scraper import WebScraper
from denia.model import Embedder
from denia.generator import Generator
from denia.auto_learner import AutoLearner
from denia.tools import ToolRegistry
from denia.agent import Agent
from denia.terminal import DeniaTerminal, Colors
from denia.providers import LLMProvider, list_providers, set_api_key
from denia.config_loader import load_config, get_project_config, save_config, CONFIG_DIR

os.environ["TOKENIZERS_PARALLELISM"] = "false"


class DenIA:
    def __init__(self, provider="groq", model=None, debug=False):
        self._cfg = load_config()
        agent_cfg = self._cfg.get("agent", {})

        self.debug = debug
        self.agent_mode = agent_cfg.get("mode", "normal")
        self.provider_name = provider or self._cfg.get("provider", {}).get("default", "groq")
        self.model_name = model
        self.term = DeniaTerminal()
        self.term.info("Inicializando DenIA...")

        self.kb = KnowledgeBase()
        self.scraper = WebScraper()
        self.embedder = Embedder()

        self.local_gen = Generator() if self.provider_name == "local" else None

        llm = LLMProvider(self.provider_name, model, local_generator=self.local_gen)
        if not llm.available:
            if self.provider_name == "copilot":
                self.term.warning("GitHub Copilot: No se encontró token de autenticación.")
                ans = input(f"\n  {Colors.ARROW} ¿Quieres iniciar sesión en GitHub ahora? (s/N): ").strip().lower()
                if ans in ("s", "si", "sí", "y", "yes"):
                    self.term.info("Abriendo asistente de login...")
                    from scripts.copilot_login import try_device_login
                    if try_device_login():
                        from denia.providers import PROVIDERS
                        PROVIDERS["copilot"]["api_key"] = os.environ.get("COPILOT_TOKEN", "")
                        llm = LLMProvider("copilot", model, local_generator=self.local_gen)
                        self.provider_name = "copilot"
                        self.term.success("¡Conectado a GitHub Copilot!")
                        return
                else:
                    self.term.info("Puedes configurarlo después con: python3 scripts/copilot_login.py")
                    self.term.info("O usa otro proveedor: groq (gratis), ollama (local)")
            elif self.provider_name != "local":
                self.term.warning(f"API key no configurada para {self.provider_name}.")
            self.term.info("Cambiando a modo local (Qwen2.5-0.5B) — inteligencia básica.")
            self.term.info("Para mejor calidad, conecta Copilot u Ollama.")
            self.local_gen = Generator()
            llm = LLMProvider("local", local_generator=self.local_gen)
            self.provider_name = "local"

        self.tools = ToolRegistry(self.kb)
        self.agent = Agent(self.kb, self.provider_name, model, local_generator=self.local_gen)
        gen = self.local_gen or Generator()
        self.auto = AutoLearner(self.kb, self.scraper, gen)

        self.running = True
        self.conversation_history = []

        self.project = get_project_config("preoperatorio-nova", self._cfg)

    def start_chat(self):
        self.term.header()
        self.term.show_help()
        stats = self.kb.stats()
        self.term.info(
            f"Conocimiento: {stats['total_docs']} docs, {stats['topics']} temas, {stats['sources']} fuentes"
        )
        self.term.info(f"Proveedor: {self.provider_name} | "
                       f"Modelo: {self.model_name or 'default'} | "
                       f"Modo: {self.agent_mode}")

        if self.project:
            pname = self.project.get("description", "preoperatorio-nova")
            self.term.info(f"Proyecto: {pname}")
            cmds = self.project.get("commands", {})
            if cmds:
                print(f"  {Colors.DIM}  Comandos: {', '.join(f'!{k}' for k in cmds)}{Colors.RESET}")

        self.term.divider()

        while self.running:
            try:
                user_input = input(self.term.user_prompt()).strip()
            except (EOFError, KeyboardInterrupt):
                print()
                self.term.info("¡Hasta luego!")
                break

            if not user_input:
                continue

            handled = self._handle_command(user_input)
            if handled:
                continue

            self._handle_chat(user_input)

        self.term.save_history()

    def _handle_command(self, cmd):
        cmd_lower = cmd.lower().strip()

        if cmd_lower in ("salir", "quit", "exit", "q"):
            self.term.info("¡Hasta luego!")
            self.running = False
            return True

        if cmd_lower in ("!limpiar", "clear"):
            self.term.header()
            return True

        if cmd_lower in ("!ayuda", "!help", "!comandos"):
            self.term.show_help()
            print(f"\n{Colors.YELLOW}{Colors.BOLD}COMANDOS ESPECIALES:{Colors.RESET}")
            print(f"  {Colors.GREEN}!provider <nombre>{Colors.RESET}     Cambia de proveedor")
            print(f"  {Colors.GREEN}!modelo <nombre>{Colors.RESET}       Cambia de modelo")
            print(f"  {Colors.GREEN}!apikey <prov> <key>{Colors.RESET}   Configura API key")
            print(f"  {Colors.GREEN}!proveedores{Colors.RESET}           Lista proveedores")
            print(f"  {Colors.GREEN}!modo <modo>{Colors.RESET}           normal | plan | auto")
            if self.project:
                print(f"\n{Colors.YELLOW}{Colors.BOLD}PROYECTO - PREOPERATORIO NOVA:{Colors.RESET}")
                for name in self.project.get("commands", {}):
                    print(f"  {Colors.GREEN}!{name:<20}{Colors.RESET} Ejecuta {name}")
                for name in self.project.get("scripts", {}):
                    print(f"  {Colors.GREEN}!{name:<20}{Colors.RESET} Ejecuta script {name}")
            print(f"\n{Colors.YELLOW}{Colors.BOLD}SETUP:{Colors.RESET}")
            print(f"  {Colors.GREEN}!setup{Colors.RESET}                Asistente de configuración")
            print()
            return True

        # === COMANDOS DE CONFIGURACIÓN ===

        if cmd_lower in ("!setup", "!config"):
            self._run_setup()
            return True

        if cmd_lower.startswith("!modo "):
            mode = cmd_lower[6:].strip()
            if mode in ("normal", "plan", "auto", "autonomo", "autónomo"):
                mode_map = {"autonomo": "auto", "autónomo": "auto"}
                mode = mode_map.get(mode, mode)
                self.agent_mode = mode
                self.agent.agent_mode = mode
                self.term.success(f"Modo cambiado a: {mode}")
            else:
                self.term.error("Modos: normal, plan, auto")
            return True

        if cmd_lower == "!modo":
            self.term.info(f"Modo actual: {self.agent_mode}")
            return True

        # === COMANDOS DEL PROYECTO ===
        if self.project and (cmd_lower.startswith("!")):
            cmd_name = cmd_lower[1:]
            proj_cmds = self.project.get("commands", {})
            proj_scripts = self.project.get("scripts", {})
            proj_path = self.project.get("path", "")

            if cmd_name in proj_cmds:
                script = proj_cmds[cmd_name]
                full_script = f"cd {proj_path} && {script}" if proj_path else script
                self.term.thinking(f"ejecutando {cmd_name}")
                result = self.tools.execute("bash", command=full_script)
                if result.success:
                    self.term.tool_result(result.output)
                else:
                    self.term.error(result.error)
                return True

            if cmd_name in proj_scripts:
                script = proj_scripts[cmd_name]
                full_script = f"cd {proj_path} && {script}" if proj_path else script
                self.term.thinking(f"ejecutando {cmd_name}")
                result = self.tools.execute("bash", command=full_script)
                if result.success:
                    self.term.tool_result(result.output)
                else:
                    self.term.error(result.error)
                return True

        if cmd_lower == "!proveedores" or cmd_lower == "!providers":
            provs = list_providers()
            print(f"\n{Colors.YELLOW}PROVEEDORES:{Colors.RESET}")
            for k, v in provs.items():
                llm = LLMProvider(k)
                status = f"{Colors.GREEN}✓ configurado{Colors.RESET}" if llm.available else f"{Colors.RED}✗ sin API key{Colors.RESET}"
                print(f"  {Colors.GREEN}{k:<15}{Colors.RESET} {v:<25} {status}")
            print()
            return True

        if cmd_lower == "!stats":
            self.term.show_stats(self.kb)
            return True

        if cmd_lower == "!temas":
            topics = self.kb.get_topics()
            if topics:
                print(f"\n{Colors.YELLOW}{Colors.BOLD}TEMAS:{Colors.RESET}")
                for t in sorted(topics):
                    print(f"  {Colors.BULLET} {t}")
            else:
                self.term.info("No hay temas. Usa !aprender <tema>")
            print()
            return True

        if cmd.startswith("!aprender "):
            topic = cmd[10:].strip()
            if not topic:
                self.term.error("Uso: !aprender <tema>")
                return True
            self.term.thinking(f"aprendiendo {topic}")
            self._learn_wikipedia(topic)
            return True

        if cmd.startswith("!crawl "):
            url = cmd[7:].strip()
            if not url:
                self.term.error("Uso: !crawl <url>")
                return True
            self.term.thinking(f"explorando {url}")
            self._crawl_url(url)
            return True

        if cmd_lower == "!auto":
            self.term.thinking("aprendizaje autónomo")
            self.auto.learn_continuously(cycles=1)
            return True

        if cmd.startswith("!razonar "):
            task = cmd[9:].strip()
            if not task:
                self.term.error("Uso: !razonar <tarea>")
                return True
            self.term.thinking("razonando")
            try:
                result = self.agent.run(task)
                print(f"\n{self.term.bot_prefix()}{result}\n")
            except Exception as e:
                self.term.error(f"Error: {e}")
            return True

        if cmd.startswith("!bash "):
            command = cmd[6:].strip()
            if not command:
                self.term.error("Uso: !bash <comando>")
                return True
            self.term.thinking("ejecutando comando")
            result = self.tools.execute("bash", command=command)
            if result.success:
                self.term.tool_result(result.output)
            else:
                self.term.error(result.error)
            return True

        if cmd.startswith("!python "):
            code = cmd[8:].strip()
            if not code:
                self.term.error("Uso: !python <código>")
                return True
            self.term.thinking("ejecutando Python")
            result = self.tools.execute("python", code=code)
            if result.success:
                self.term.tool_result(result.output)
            else:
                self.term.error(result.error)
            return True

        if cmd.startswith("!buscar "):
            query = cmd[8:].strip()
            if not query:
                self.term.error("Uso: !buscar <query>")
                return True
            results = self.kb.search(query, top_k=5)
            if results:
                print()
                for r in results:
                    topic = r.get("metadata", {}).get("topic", "")
                    tag = f" [{topic}]" if topic else ""
                    print(f"  {Colors.GREEN}[{r['distance']:.3f}]{Colors.RESET}{tag} {r['content'][:200]}")
                    src = r.get("metadata", {}).get("source", "")
                    if src:
                        print(f"  {Colors.DIM}    └ {src[:80]}{Colors.RESET}")
                    print()
            else:
                self.term.info("Sin resultados")
            return True

        if cmd.startswith("!guardar "):
            text = cmd[9:].strip()
            if not text:
                self.term.error("Uso: !guardar <texto>")
                return True
            self.tools.execute("knowledge_add", text=text)
            self.term.success("Conocimiento guardado en memoria permanente")
            return True

        if cmd.startswith("!exportar "):
            filepath = cmd[10:].strip()
            if not filepath:
                filepath = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    f"data/exports/knowledge_{__import__('datetime').datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                )
            result = self.kb.export_json(filepath)
            if result:
                self.term.success(f"Exportado a: {result}")
            else:
                self.term.error("No hay conocimiento para exportar")
            return True

        if cmd.startswith("!provider "):
            name = cmd[10:].strip()
            provs = list_providers()
            if name not in provs:
                self.term.error(f"Proveedor no válido. Disponibles: {', '.join(provs.keys())}")
                return True
            self.provider_name = name
            lg = self.local_gen if name == "local" else None
            self.agent = Agent(self.kb, name, local_generator=lg)
            self.term.success(f"Proveedor cambiado a: {provs[name]}")
            return True

        if cmd.startswith("!modelo "):
            model = cmd[8:].strip()
            if model:
                self.model_name = model
                lg = self.local_gen if self.provider_name == "local" else None
                self.agent = Agent(self.kb, self.provider_name, model, local_generator=lg)
                self.term.success(f"Modelo cambiado a: {model}")
            return True

        if cmd.startswith("!apikey "):
            parts = cmd[8:].strip().split(maxsplit=1)
            if len(parts) != 2:
                self.term.error("Uso: !apikey <proveedor> <api_key>")
                return True
            set_api_key(parts[0], parts[1])
            lg = self.local_gen if parts[0] == "local" else None
            self.agent = Agent(self.kb, parts[0], local_generator=lg)
            return True

        return False

    def _run_setup(self):
        from denia.setup import main as setup_main
        old_argv = sys.argv
        sys.argv = ["denia-setup"]
        try:
            setup_main()
        finally:
            sys.argv = old_argv
        self._cfg = load_config()
        self.project = get_project_config("preoperatorio-nova", self._cfg)
        mode = self._cfg.get("agent", {}).get("mode", self.agent_mode)
        self.agent_mode = mode
        self.agent.agent_mode = mode

    def _handle_chat(self, message):
        self.conversation_history.append({"role": "user", "content": message})
        self.term.thinking()

        if self.agent_mode == "plan":
            msg = f"[MODO PLAN] Analiza y planifica, pero NO ejecutes nada. Describe TU PLAN detallado para: {message}"
        elif self.agent_mode == "auto":
            msg = f"[MODO AUTÓNOMO] Ejecuta directamente sin preguntar. No pidas confirmación. Tarea: {message}"
        else:
            msg = message

        try:
            import io, sys as _sys
            old_out = _sys.stdout
            captured = io.StringIO()
            _sys.stdout = captured
            try:
                result = self.agent.chat(msg)
            finally:
                _sys.stdout = old_out
            intermediate = captured.getvalue().strip()
            if intermediate:
                print(f"\n{Colors.DIM}{intermediate}{Colors.RESET}\n")
            print(f"\n{self.term.bot_prefix()}{result}\n")
        except Exception as e:
            self.term.error(f"Error: {e}")
        self.term.divider()

    def _learn_wikipedia(self, topic):
        texts = self.scraper.learn_wikipedia(topic, depth=2)
        if not texts:
            similar = self.scraper._search_wiki(topic)
            if similar:
                self.term.info(f"Buscando: {similar[0]}...")
                texts = self.scraper.learn_wikipedia(similar[0], depth=2)
        if not texts:
            self.term.error(f"No encontré '{topic}' en Wikipedia")
            return
        docs, metas = [], []
        for url, text in texts.items():
            chunks = self._chunk_text(text)
            docs.extend(chunks)
            metas.extend([{"source": url, "topic": topic}] * len(chunks))
        if docs:
            added = self.kb.add_texts(docs, metas)
            self.term.success(f"Aprendí '{topic}': {added} fragmentos de {len(texts)} páginas")
        else:
            self.term.info(f"Ya conocía todo sobre '{topic}'")

    def _crawl_url(self, url):
        self.term.thinking("explorando sitio web")
        texts = self.scraper.crawl(url, max_pages=5, domain_only=True)
        if not texts:
            text = self.scraper.fetch_page_text(url)
            if text:
                texts = {url: text}
        if not texts:
            self.term.error(f"No pude extraer: {url}")
            return
        docs, metas = [], []
        for page_url, page_text in texts.items():
            chunks = self._chunk_text(page_text)
            docs.extend(chunks)
            metas.extend([{"source": page_url}] * len(chunks))
        if docs:
            added = self.kb.add_texts(docs, metas)
            self.term.success(f"Exploré {len(texts)} páginas: {added} fragmentos")
        else:
            self.term.info("No se encontró contenido nuevo")

    def _chunk_text(self, text, max_chars=512):
        import re
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) <= max_chars:
            return [text] if len(text) > 50 else []
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks, current = [], ""
        for s in sentences:
            if len(current) + len(s) < max_chars:
                current += s + " "
            else:
                if current.strip() and len(current.strip()) > 50:
                    chunks.append(current.strip())
                current = s + " "
        if current.strip() and len(current.strip()) > 50:
            chunks.append(current.strip())
        return chunks


def main():
    parser = argparse.ArgumentParser(
        description="DenIA - Sistema de IA con agentes autónomos y herramientas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    from denia.config import DEFAULT_PROVIDER
    parser.add_argument("--provider", "-p", type=str, default=DEFAULT_PROVIDER,
                        help="Proveedor LLM (copilot, groq, openai, anthropic, local)")
    parser.add_argument("--model", "-m", type=str, help="Modelo específico")
    parser.add_argument("--preguntar", "-a", type=str, help="Pregunta directa")
    parser.add_argument("--razonar", "-r", type=str, help="Tarea de razonamiento")
    parser.add_argument("--aprender", "-l", type=str, help="Aprende un tema")
    parser.add_argument("--auto", action="store_true", help="Aprendizaje autónomo")
    parser.add_argument("--bash", type=str, help="Ejecuta comando bash")
    parser.add_argument("--python", type=str, help="Ejecuta código Python")
    parser.add_argument("--set-key", nargs=2, metavar=("PROVIDER", "KEY"),
                        help="Configura API key para un proveedor")
    parser.add_argument("--providers", action="store_true", help="Lista proveedores")
    parser.add_argument("--setup", action="store_true", help="Asistente de configuración")
    parser.add_argument("--modo", type=str, help="Modo del agente: normal, plan, auto")
    parser.add_argument("--debug", action="store_true", help="Modo debug")

    args = parser.parse_args()

    if args.setup:
        from denia.setup import main as setup_main
        setup_main()
        return

    if args.set_key:
        set_api_key(args.set_key[0], args.set_key[1])
        return

    if args.providers:
        provs = list_providers()
        print("Proveedores disponibles:")
        for k, v in provs.items():
            llm = LLMProvider(k)
            status = "✓ configurado" if llm.available else "✗ sin API key"
            print(f"  {k:<15} {v:<25} {status}")
        return

    denia = DenIA(provider=args.provider, model=args.model, debug=args.debug)

    if args.bash:
        result = denia.tools.execute("bash", command=args.bash)
        print(result.output if result.success else f"Error: {result.error}")
        return

    if args.python:
        result = denia.tools.execute("python", code=args.python)
        print(result.output if result.success else f"Error: {result.error}")
        return

    if args.razonar:
        result = denia.agent.run(args.razonar)
        print(f"\nDenIA: {result}")
        return

    if args.aprender:
        if args.aprender.startswith("http"):
            denia._crawl_url(args.aprender)
        else:
            denia._learn_wikipedia(args.aprender)

    if args.auto:
        denia.auto.learn_continuously(cycles=1)

    if args.preguntar:
        result = denia.agent.chat(args.preguntar)
        print(f"\nDenIA: {result}")
        return

    if not any([args.aprender, args.preguntar, args.razonar, args.auto, args.bash, args.python]):
        denia.start_chat()


if __name__ == "__main__":
    main()
