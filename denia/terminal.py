import sys
import shutil
import readline
import os


class Colors:
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    WHITE = "\033[97m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    RESET = "\033[0m"
    CLEAR = "\033[2J\033[H"
    BULLET = "•"


class DeniaTerminal:
    def __init__(self):
        self.width = shutil.get_terminal_size().columns
        self._setup_readline()

    def _setup_readline(self):
        histfile = os.path.expanduser("~/.denia_history")
        try:
            readline.read_history_file(histfile)
        except FileNotFoundError:
            pass
        readline.set_history_length(500)

    def save_history(self):
        histfile = os.path.expanduser("~/.denia_history")
        try:
            readline.write_history_file(histfile)
        except Exception:
            pass

    def header(self):
        print(f"{Colors.CLEAR}", end="")

        cols = self.width
        title = " DenIA - Asistente de IA Profesional "
        subtitle = " Aprendizaje continuo  |  Razonamiento  |  Herramientas "

        print(f"{Colors.CYAN}{Colors.BOLD}")
        print(f"╔{'═' * (cols - 2)}╗")
        left = (cols - len(title)) // 2
        print(f"║{' ' * left}{title}{' ' * (cols - left - len(title) - 2)}║")
        left2 = (cols - len(subtitle)) // 2
        print(f"║{' ' * left2}{Colors.DIM}{subtitle}{Colors.BOLD}{' ' * (cols - left2 - len(subtitle) - 2)}║")
        print(f"╚{'═' * (cols - 2)}╝")
        print(f"{Colors.RESET}")

    def show_help(self):
        print(f"\n{Colors.YELLOW}{Colors.BOLD}COMANDOS DISPONIBLES:{Colors.RESET}")
        cmds = [
            ("!ayuda", "Muestra esta ayuda"),
            ("!herramientas", "Lista herramientas del sistema"),
            ("!aprender <tema>", "Aprende de Wikipedia"),
            ("!crawl <url>", "Explora y aprende de una web"),
            ("!auto", "Modo aprendizaje autónomo"),
            ("!stats", "Estadísticas de conocimiento"),
            ("!razonar <tarea>", "Activa agente con razonamiento"),
            ("!bash <comando>", "Ejecuta comando en terminal"),
            ("!python <código>", "Ejecuta código Python"),
            ("!buscar <query>", "Busca en la memoria"),
            ("!guardar <texto>", "Guarda conocimiento nuevo"),
            ("!temas", "Lista los temas aprendidos"),
            ("!exportar <archivo>", "Exporta conocimiento a JSON"),
            ("!limpiar", "Limpia la pantalla"),
            ("salir / quit / q", "Termina la sesión"),
        ]
        for cmd, desc in cmds:
            print(f"  {Colors.GREEN}{cmd:<25}{Colors.RESET} {Colors.DIM}{desc}{Colors.RESET}")
        print()

    def user_prompt(self):
        return f"{Colors.BLUE}{Colors.BOLD}\u2192{Colors.RESET} "

    def thinking(self, msg=""):
        label = f" {msg}" if msg else ""
        print(f"{Colors.YELLOW}{Colors.DIM}[Procesando{label}...]{Colors.RESET}")

    def bot_prefix(self):
        return f"{Colors.CYAN}{Colors.BOLD}DenIA:{Colors.RESET} "

    def bot_response(self, text):
        print(f"{Colors.CYAN}{Colors.BOLD}DenIA:{Colors.RESET} {text}")

    def error(self, msg):
        print(f"{Colors.RED}{Colors.BOLD}Error:{Colors.RESET} {msg}")

    def info(self, msg):
        print(f"{Colors.GREEN}{Colors.DIM}\u25b6{Colors.RESET} {msg}")

    def success(self, msg):
        print(f"{Colors.GREEN}{Colors.BOLD}\u2713{Colors.RESET} {msg}")

    def tool_result(self, output):
        for line in output.split("\n"):
            print(f"  {Colors.MAGENTA}{Colors.DIM}|{Colors.RESET} {line}")

    def divider(self):
        line = "\u2500" * self.width
        print(f"{Colors.DIM}{line}{Colors.RESET}")

    def show_stats(self, kb):
        stats = kb.stats()
        sources = kb.get_sources()
        topics = kb.get_topics()

        print(f"\n{Colors.CYAN}{Colors.BOLD}ESTADÍSTICAS:{Colors.RESET}")
        print(f"  {Colors.BULLET} Documentos: {Colors.BOLD}{stats['total_docs']}{Colors.RESET}")
        print(f"  {Colors.BULLET} Caracteres: {Colors.BOLD}{stats['total_chars']:,}{Colors.RESET}")
        print(f"  {Colors.BULLET} Temas únicos: {Colors.BOLD}{stats['topics']}{Colors.RESET}")
        print(f"  {Colors.BULLET} Fuentes únicas: {Colors.BOLD}{stats['sources']}{Colors.RESET}")
        if topics:
            print(f"  {Colors.BULLET} Temas: {Colors.DIM}{', '.join(topics[:10])}{Colors.RESET}")
            if len(topics) > 10:
                print(f"           {Colors.DIM}y {len(topics)-10} más...{Colors.RESET}")
        print()
