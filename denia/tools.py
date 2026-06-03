import subprocess
import os
import sys
import json
import re
import datetime
import textwrap

from denia.knowledge_base import KnowledgeBase
from denia.scraper import WebScraper


class ToolResult:
    def __init__(self, success, output, error=None):
        self.success = success
        self.output = output
        self.error = error

    def __str__(self):
        if self.success:
            return str(self.output)[:5000]
        return f"[ERROR] {self.error}"

    def to_dict(self):
        return {"success": self.success, "output": self.output, "error": self.error}


class ToolRegistry:
    def __init__(self, knowledge_base=None):
        self.tools = {}
        self.kb = knowledge_base or KnowledgeBase()
        self.scraper = WebScraper()

        self._register("bash", self._bash, "Ejecuta comandos en la terminal",
            parameters={"command": {"type": "string", "description": "Comando a ejecutar", "required": True}})
        self._register("python", self._python, "Ejecuta código Python",
            parameters={"code": {"type": "string", "description": "Código Python a ejecutar", "required": True}})
        self._register("web_fetch", self._web_fetch, "Obtiene contenido de una URL",
            parameters={"url": {"type": "string", "description": "URL a obtener", "required": True}})
        self._register("web_search", self._web_search, "Busca información en la web",
            parameters={"query": {"type": "string", "description": "Término de búsqueda", "required": True}})
        self._register("wikipedia", self._wikipedia, "Busca y aprende de Wikipedia",
            parameters={"topic": {"type": "string", "description": "Tema a buscar en Wikipedia", "required": True}})
        self._register("file_read", self._file_read, "Lee un archivo",
            parameters={"path": {"type": "string", "description": "Ruta del archivo", "required": True}})
        self._register("file_write", self._file_write, "Escribe contenido en un archivo",
            parameters={
                "path": {"type": "string", "description": "Ruta del archivo", "required": True},
                "content": {"type": "string", "description": "Contenido a escribir", "required": True}})
        self._register("file_list", self._file_list, "Lista archivos en un directorio",
            parameters={"path": {"type": "string", "description": "Ruta del directorio (default: .)", "required": False}})
        self._register("file_edit", self._file_edit, "Reemplaza texto en un archivo",
            parameters={
                "path": {"type": "string", "description": "Ruta del archivo", "required": True},
                "old_text": {"type": "string", "description": "Texto a reemplazar", "required": True},
                "new_text": {"type": "string", "description": "Texto nuevo", "required": True}})
        self._register("knowledge_add", self._knowledge_add, "Guarda información en la memoria permanente",
            parameters={
                "text": {"type": "string", "description": "Texto a guardar", "required": True},
                "source": {"type": "string", "description": "Fuente del texto", "required": False},
                "topic": {"type": "string", "description": "Tema asociado", "required": False}})
        self._register("knowledge_search", self._knowledge_search, "Busca en la base de conocimiento de DenIA",
            parameters={"query": {"type": "string", "description": "Consulta de búsqueda", "required": True}})
        self._register("knowledge_stats", self._knowledge_stats, "Muestra estadísticas de la base de conocimiento")
        self._register("datetime", self._datetime, "Obtiene la fecha y hora actual")
        self._register("calculate", self._calculate, "Evalúa una expresión matemática",
            parameters={"expression": {"type": "string", "description": "Expresión matemática (ej: 2+2*3)", "required": True}})
        self._register("think", self._think, "Procesa un pensamiento o razonamiento paso a paso",
            parameters={"thought": {"type": "string", "description": "El pensamiento a procesar", "required": True}})
        self._register("browser", self._browser, "Controla un navegador web: navega, haz clic, escribe, extrae texto, captura pantalla",
            parameters={
                "action": {"type": "string", "description": "Acción: navigate, click, type, extract, screenshot, get_url", "required": True},
                "url": {"type": "string", "description": "URL para navigate", "required": False},
                "selector": {"type": "string", "description": "Selector CSS para click/type/extract", "required": False},
                "text": {"type": "string", "description": "Texto para type", "required": False}})
        self._register("system_info", self._system_info, "Obtiene información del sistema: CPU, RAM, disco, red, SO")
        self._register("process", self._process, "Lista, inicia o detiene procesos del sistema",
            parameters={
                "action": {"type": "string", "description": "Acción: list, start, stop, search", "required": True},
                "name": {"type": "string", "description": "Nombre del proceso para start/stop/search", "required": False}})
        self._register("git", self._git, "Ejecuta operaciones Git: status, add, commit, log, diff, branch",
            parameters={
                "action": {"type": "string", "description": "Acción: status, add, commit, log, diff, branch, pull, push", "required": True},
                "path": {"type": "string", "description": "Ruta del repositorio (default: .)", "required": False},
                "message": {"type": "string", "description": "Mensaje para commit", "required": False},
                "file": {"type": "string", "description": "Archivo para add", "required": False}})
        self._register("clipboard", self._clipboard, "Lee o escribe en el portapapeles del sistema",
            parameters={
                "action": {"type": "string", "description": "Acción: read o write", "required": True},
                "text": {"type": "string", "description": "Texto para write", "required": False}})

    def _register(self, name, fn, description, parameters=None):
        self.tools[name] = {"fn": fn, "description": description, "parameters": parameters or {}}

    def list_tools(self):
        result = {}
        for name, info in self.tools.items():
            result[name] = {
                "description": info["description"],
                "parameters": info["parameters"],
            }
        return result

    def execute(self, tool_name, **kwargs):
        if tool_name not in self.tools:
            return ToolResult(False, "", f"Herramienta '{tool_name}' no existe. Disponibles: {', '.join(self.tools.keys())}")
        try:
            return self.tools[tool_name]["fn"](**kwargs)
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", "El comando excedió el tiempo límite")
        except MemoryError:
            return ToolResult(False, "", "Error de memoria: el comando usó demasiada RAM")
        except Exception as e:
            return ToolResult(False, "", f"Error en {tool_name}: {str(e)}")

    def _bash(self, command, timeout=30):
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (result.stdout + "\n" + result.stderr).strip()
        return ToolResult(result.returncode == 0, output[:8000], result.stderr if result.returncode != 0 else None)

    def _python(self, code, timeout=15):
        import io
        local_vars = {"kb": self.kb}
        stdout_capture = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = stdout_capture
        try:
            exec(code, {"__builtins__": __builtins__}, local_vars)
            sys.stdout = old_stdout
            captured = stdout_capture.getvalue().strip()
            result_var = local_vars.get("_result", local_vars.get("result", None))
            if captured:
                output = captured
            elif result_var is not None:
                output = str(result_var)
            else:
                output = "Código ejecutado correctamente"
            return ToolResult(True, output[:5000])
        except Exception as e:
            sys.stdout = old_stdout
            return ToolResult(False, "", f"Error Python: {str(e)}")

    def _web_fetch(self, url, max_chars=5000):
        html = self.scraper.fetch_html(url)
        if html is None:
            return ToolResult(False, "", f"No se pudo acceder a: {url}")
        text = self.scraper.extract_text(html, max_length=max_chars)
        return ToolResult(True, text)

    def _web_search(self, query, num_results=5):
        results = self.scraper.search_web(query, num_results=num_results)
        if results:
            return ToolResult(True, "\n".join(results[:num_results]))
        return ToolResult(True, "No se encontraron resultados.")

    def _wikipedia(self, topic, depth=0):
        texts = self.scraper.learn_wikipedia(topic, depth=depth)
        if not texts:
            return ToolResult(False, "", f"No se encontró el tema '{topic}' en Wikipedia")

        result_text = ""
        for url, text in list(texts.items())[:3]:
            result_text += f"\n--- {url} ---\n{text[:2000]}\n"

        docs = []
        metas = []
        for url, text in texts.items():
            chunks = self._chunk_text(text)
            docs.extend(chunks)
            metas.extend([{"source": url, "topic": topic}] * len(chunks))

        if docs:
            self.kb.add_texts(docs, metas)

        return ToolResult(True, result_text.strip())

    def _file_read(self, path):
        path = os.path.expanduser(path)
        if not os.path.exists(path):
            return ToolResult(False, "", f"Archivo no encontrado: {path}")
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            return ToolResult(True, content[:8000])
        except UnicodeDecodeError:
            with open(path, "rb") as f:
                content = f.read()
            return ToolResult(True, f"[Archivo binario] {len(content)} bytes")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def _file_write(self, path, content):
        path = os.path.expanduser(path)
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return ToolResult(True, f"✓ Archivo guardado: {path} ({len(content)} bytes)")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def _file_list(self, path="."):
        path = os.path.expanduser(path)
        if not os.path.exists(path):
            return ToolResult(False, "", f"Directorio no encontrado: {path}")
        try:
            entries = os.listdir(path)
            entries.sort()
            lines = []
            for e in entries:
                full = os.path.join(path, e)
                if os.path.isdir(full):
                    lines.append(f"📁 {e}/")
                elif os.path.isfile(full):
                    size = os.path.getsize(full)
                    lines.append(f"📄 {e} ({self._format_size(size)})")
                else:
                    lines.append(f"  {e}")
            return ToolResult(True, "\n".join(lines))
        except Exception as e:
            return ToolResult(False, "", str(e))

    def _file_edit(self, path, old_text, new_text):
        path = os.path.expanduser(path)
        if not os.path.exists(path):
            return ToolResult(False, "", f"Archivo no encontrado: {path}")
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            if old_text not in content:
                return ToolResult(False, "", "Texto a reemplazar no encontrado en el archivo")

            new_content = content.replace(old_text, new_text, 1)
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_content)

            return ToolResult(True, f"✓ Archivo editado: {path}")
        except Exception as e:
            return ToolResult(False, "", str(e))

    def _knowledge_add(self, text, source="manual", topic=None):
        meta = {"source": source, "timestamp": datetime.datetime.now().isoformat()}
        if topic:
            meta["topic"] = topic
        self.kb.add_texts([text], [meta])
        count = self.kb.count()
        return ToolResult(True, f"✓ Conocimiento guardado. Memoria total: {count} fragmentos")

    def _knowledge_search(self, query, top_k=5):
        results = self.kb.search(query, top_k=top_k)
        if not results:
            return ToolResult(True, "Sin resultados en memoria.")
        output = []
        for r in results:
            source = r.get("metadata", {}).get("source", "desconocida")
            topic = r.get("metadata", {}).get("topic", "")
            tag = f" [{topic}]" if topic else ""
            output.append(f"[{r['distance']:.3f}]{tag} {r['content'][:300]}\n   Fuente: {source[:80]}")
        return ToolResult(True, "\n\n".join(output))

    def _knowledge_stats(self):
        stats = self.kb.stats()
        return ToolResult(True, (
            f"📊 Estadísticas de conocimiento:\n"
            f"  Documentos: {stats['total_docs']}\n"
            f"  Caracteres: {stats['total_chars']:,}\n"
            f"  Temas: {stats['topics']}\n"
            f"  Fuentes: {stats['sources']}"
        ))

    def _datetime(self):
        now = datetime.datetime.now()
        return ToolResult(True, now.strftime("%Y-%m-%d %H:%M:%S"))

    def _calculate(self, expression):
        allowed = set("0123456789+-*/.()% ")
        if not all(c in allowed for c in expression):
            return ToolResult(False, "", "Expresión contiene caracteres no permitidos")

        safe = re.sub(r'[^0-9+\-*/.()%\s]', '', expression)
        if not safe.strip():
            return ToolResult(False, "", "Expresión vacía")

        try:
            result = eval(safe, {"__builtins__": {}}, {})
            return ToolResult(True, f"{expression} = {result}")
        except Exception as e:
            return ToolResult(False, "", f"Error matemático: {str(e)}")

    def _think(self, thought):
        lines = textwrap.wrap(thought, width=70)
        formatted = "\n".join(f"  {line}" for line in lines)
        return ToolResult(True, f"Pensamiento:\n{formatted}")

    def _browser(self, action, url=None, selector=None, text=None):
        from playwright.sync_api import sync_playwright

        if not hasattr(self, '_browser_page'):
            p = sync_playwright().start()
            browser = p.chromium.launch(headless=True)
            self._browser_page = browser.new_page()
            self._browser_playwright = p

        page = self._browser_page

        if action == "navigate":
            page.goto(url or "about:blank")
            page.wait_for_load_state("networkidle")
            return ToolResult(True, f"Navegado a {url}")
        elif action == "click":
            page.click(selector)
            return ToolResult(True, f"Click en {selector}")
        elif action == "type":
            page.fill(selector, text or "")
            return ToolResult(True, f"Escrito '{text[:50]}' en {selector}")
        elif action == "extract":
            el = page.query_selector(selector)
            if el:
                return ToolResult(True, el.inner_text()[:5000])
            return ToolResult(False, "", f"Selector no encontrado: {selector}")
        elif action == "screenshot":
            path = f"/tmp/denia_screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            page.screenshot(path=path, full_page=True)
            return ToolResult(True, f"Captura guardada en {path}")
        elif action == "get_url":
            return ToolResult(True, page.url)
        else:
            return ToolResult(False, "", f"Acción desconocida: {action}")

    def _system_info(self):
        info = {}
        try:
            import psutil
            info["cpu"] = f"{psutil.cpu_percent(interval=0.5)}%"
            info["cpu_cores"] = psutil.cpu_count()
            mem = psutil.virtual_memory()
            info["ram"] = f"{mem.used//(1024**3)}GB/{mem.total//(1024**3)}GB ({mem.percent}%)"
            disk = psutil.disk_usage('/')
            info["disco"] = f"{disk.used//(1024**3)}GB/{disk.total//(1024**3)}GB ({disk.percent}%)"
            info["procesos"] = len(psutil.pids())
        except ImportError:
            info["cpu"] = "N/A (instalar psutil)"
            info["ram"] = "N/A"
            info["disco"] = "N/A"

        import platform
        info["so"] = platform.system() + " " + platform.release()
        info["hostname"] = platform.node()
        info["python"] = platform.python_version()

        return ToolResult(True, "\n".join(f"{k}: {v}" for k, v in info.items()))

    def _process(self, action, name=None):
        import psutil
        if action == "list":
            processes = []
            for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    processes.append(f"  {p.info['pid']:>6}  {p.info['cpu_percent'] or 0:>5.1f}%  {p.info['memory_percent'] or 0:>5.1f}%  {p.info['name'][:30]}")
                except:
                    pass
            processes.sort(key=lambda x: x.split('%')[0].strip(), reverse=True)
            return ToolResult(True, "PID    CPU    RAM    NOMBRE\n" + "\n".join(processes[:30]))
        elif action == "search" and name:
            matches = [p for p in psutil.process_iter(['pid', 'name']) if name.lower() in p.info['name'].lower()]
            if matches:
                lines = [f"  {p.info['pid']}  {p.info['name']}" for p in matches]
                return ToolResult(True, "\n".join(lines[:20]))
            return ToolResult(True, f"No se encontraron procesos con '{name}'")
        elif action == "stop" and name:
            for p in psutil.process_iter(['pid', 'name']):
                if p.info['name'] and name.lower() in p.info['name'].lower():
                    p.terminate()
                    return ToolResult(True, f"Proceso {p.info['name']} (PID {p.info['pid']}) terminado")
            return ToolResult(False, "", f"No se encontró proceso: {name}")
        elif action == "start" and name:
            proc = subprocess.Popen(name, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return ToolResult(True, f"Proceso iniciado: {name} (PID {proc.pid})")
        return ToolResult(False, "", f"Acción desconocida: {action}")

    def _git(self, action, path=".", message=None, file=None):
        import subprocess as sp
        if action == "status":
            r = sp.run(["git", "status", "--short"], capture_output=True, text=True, cwd=path)
            return ToolResult(True, r.stdout or "Working tree clean")
        elif action == "add":
            r = sp.run(["git", "add", file or "."], capture_output=True, text=True, cwd=path)
            return ToolResult(r.returncode == 0, r.stdout or "Staged", r.stderr if r.returncode else None)
        elif action == "commit" and message:
            r = sp.run(["git", "commit", "-m", message], capture_output=True, text=True, cwd=path)
            return ToolResult(r.returncode == 0, r.stdout or "Committed", r.stderr if r.returncode else None)
        elif action == "log":
            r = sp.run(["git", "log", "--oneline", "-10"], capture_output=True, text=True, cwd=path)
            return ToolResult(True, r.stdout or "(no commits)")
        elif action == "diff":
            r = sp.run(["git", "diff"], capture_output=True, text=True, cwd=path)
            return ToolResult(True, r.stdout[:5000] or "(no changes)")
        elif action == "branch":
            r = sp.run(["git", "branch", "-a"], capture_output=True, text=True, cwd=path)
            return ToolResult(True, r.stdout)
        elif action == "pull":
            r = sp.run(["git", "pull"], capture_output=True, text=True, cwd=path)
            return ToolResult(r.returncode == 0, r.stdout or "Pulled", r.stderr if r.returncode else None)
        elif action == "push":
            r = sp.run(["git", "push"], capture_output=True, text=True, cwd=path)
            return ToolResult(r.returncode == 0, r.stdout or "Pushed", r.stderr if r.returncode else None)
        return ToolResult(False, "", f"Acción git desconocida: {action}")

    def _clipboard(self, action, text=None):
        if action == "read":
            try:
                import pyperclip
                return ToolResult(True, pyperclip.paste())
            except ImportError:
                r = subprocess.run(["xclip", "-o", "-selection", "clipboard"], capture_output=True, text=True)
                if r.returncode == 0:
                    return ToolResult(True, r.stdout.strip())
                return ToolResult(False, "", "No hay herramienta de portapapeles disponible (instalar pyperclip o xclip)")
        elif action == "write" and text:
            try:
                import pyperclip
                pyperclip.copy(text)
                return ToolResult(True, "Texto copiado al portapapeles")
            except ImportError:
                r = subprocess.run(["xclip", "-selection", "clipboard"], input=text, text=True)
                if r.returncode == 0:
                    return ToolResult(True, "Texto copiado al portapapeles")
                return ToolResult(False, "", "No hay herramienta de portapapeles disponible")
        return ToolResult(False, "", "Uso: clipboard action=read o action=write + text")

    def _chunk_text(self, text, max_chars=512):
        sentences = re.split(r'(?<=[.!?])\s+', text.replace("\n", " "))
        chunks = []
        current = ""
        for s in sentences:
            if len(current) + len(s) < max_chars:
                current += s + " "
            else:
                if current.strip():
                    chunks.append(current.strip())
                current = s + " "
        if current.strip():
            chunks.append(current.strip())
        return chunks

    def _format_size(self, bytes_val):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_val < 1024:
                return f"{bytes_val:.1f} {unit}"
            bytes_val /= 1024
        return f"{bytes_val:.1f} TB"
