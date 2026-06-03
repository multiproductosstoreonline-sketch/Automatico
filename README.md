# DenIA 🦾

Asistente de IA autónomo con conciencia, herramientas, memoria y multi-canal.

```
🤖 Chat natural como ChatGPT
🛠️ 21 herramientas (bash, python, browser, git, sistema...)
🧠 Agente consciente (anti-loops, reflexión, memoria episódica)
📚 Memoria permanente (RAG + ChromaDB)
🌐 Web scraper + aprendizaje autónomo
📱 Telegram / WhatsApp / Web / Terminal
🔌 5 proveedores LLM (Copilot, Groq, OpenAI, Anthropic, Local)
```

## ⚡ Inicio Rápido

```bash
git clone <tu-repo>
cd denia-ai

# Instalar dependencias
pip install -r requirements.txt
python3 -m playwright install chromium

# Iniciar chat
./iniciar.sh
```

## 📋 Requisitos

- **Python 3.10+**
- **Git** (para clonar)
- **API Key** de algún proveedor (o usar modo local)

## 🚀 Modos de Uso

### 1. Terminal (chat interactivo)
```bash
./iniciar.sh
```
Chat completo con herramientas, memoria y razonamiento.

### 2. Web UI
```bash
./iniciar.sh web
```
Abre `http://localhost:8890` en tu navegador.

### 3. Telegram
```bash
# 1. Crea un bot en @BotFather y obtén el token
# 2. Configura el token:
export TELEGRAM_BOT_TOKEN="tu_token_aqui"

# 3. Inicia el bot:
./iniciar.sh telegram
```

### 4. WhatsApp
```bash
./iniciar.sh whatsapp
# Escanea el código QR con tu teléfono
# La sesión se guarda para futuros usos
```

## 🔌 Proveedores

| Proveedor | API Key | Modelo | Costo |
|-----------|---------|--------|-------|
| **Copilot** | Automático (token GitHub) | GPT-4o, Claude Opus, Gemini | Incluido en tu suscripción |
| **Groq** | `GROQ_API_KEY` | Llama-3.3-70B, Mixtral | **Gratis** (5000 req/día) |
| **OpenAI** | `OPENAI_API_KEY` | GPT-4o, GPT-4o-mini | Pago por uso |
| **Anthropic** | `ANTHROPIC_API_KEY` | Claude Sonnet 4 | Pago por uso |
| **Local** | Ninguna | Qwen2.5-0.5B | **$0** (lento, CPU) |

### Configurar proveedor:

```bash
# Por variable de entorno
export GROQ_API_KEY="gsk_tu_key"
./iniciar.sh --provider groq

# Por comando dentro del chat
!apikey groq gsk_tu_key
!provider groq
```

## 🛠️ Herramientas (21 total)

| Herramienta | Descripción |
|-------------|-------------|
| `bash` | Ejecuta comandos en terminal |
| `python` | Ejecuta código Python |
| `browser` | Navegador web automatizado (navegar, click, type, screenshot) |
| `web_fetch` | Obtiene contenido de una URL |
| `web_search` | Busca en la web |
| `wikipedia` | Busca y aprende de Wikipedia |
| `file_read` | Lee archivos |
| `file_write` | Escribe archivos |
| `file_edit` | Edita archivos (reemplazar texto) |
| `file_list` | Lista directorios |
| `git` | Operaciones Git (status, add, commit, log, diff, branch, pull, push) |
| `system_info` | CPU, RAM, disco, SO, procesos |
| `process` | Listar, iniciar, detener procesos |
| `clipboard` | Leer/escribir portapapeles |
| `knowledge_add` | Guardar en memoria permanente |
| `knowledge_search` | Buscar en memoria |
| `knowledge_stats` | Estadísticas de memoria |
| `calculate` | Expresiones matemáticas |
| `datetime` | Fecha y hora actual |
| `think` | Razonar paso a paso |
| `webcrawl` | Explorar sitios web completos |

## 📦 Despliegue

### Docker / Easypanel

```bash
# Construir y ejecutar
docker compose up -d

# O en Easypanel: pega el docker-compose.yml en el panel
```

### Local (Linux/macOS)

```bash
git clone <tu-repo>
cd denia-ai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 -m playwright install chromium
./iniciar.sh
```

### Windows

```powershell
# 1. Instala Python 3.11 desde python.org
# 2. Abre PowerShell como Administrador:
pip install -r requirements.txt
python -m playwright install chromium

# 3. Inicia:
.\iniciar.bat

# O manualmente:
python denia/main.py --provider local
```

**Nota para Windows:** El modo local (Qwen2.5-0.5B) funciona sin API key. Para Copilot, asegúrate de tener el token de GitHub guardado.

## 🧠 Estructura del Proyecto

```
denia-ai/
├── denia/
│   ├── main.py              # Chat terminal interactivo
│   ├── agent.py              # Agente consciente (anti-loops, reflexión)
│   ├── providers.py          # 5 proveedores LLM
│   ├── tools.py              # 21 herramientas
│   ├── knowledge_base.py     # Memoria permanente (ChromaDB)
│   ├── generator.py          # Modelo local (Qwen2.5-0.5B)
│   ├── model.py              # Embeddings (all-MiniLM-L6-v2)
│   ├── scraper.py            # Web scraper + Wikipedia
│   ├── auto_learner.py       # Aprendizaje autónomo
│   ├── config.py             # Configuración
│   ├── terminal.py           # UI de terminal
│   ├── channels/
│   │   ├── __init__.py       # Gateway manager
│   │   ├── telegram.py       # Bot de Telegram
│   │   └── whatsapp.py       # WhatsApp bridge
│   └── web/
│       ├── server.py         # FastAPI web server
│       └── templates/        # HTML UI
├── data/                     # Datos generados (ChromaDB, exports)
├── Dockerfile
├── docker-compose.yml
├── iniciar.sh                # Lanzador Linux/macOS
├── iniciar.bat               # Lanzador Windows
├── requirements.txt
└── README.md
```

## 📝 Comandos del Chat

| Comando | Descripción |
|---------|-------------|
| `!ayuda` | Muestra ayuda |
| `!stats` | Estadísticas de memoria |
| `!temas` | Temas aprendidos |
| `!aprender <tema>` | Aprende de Wikipedia |
| `!crawl <url>` | Explora un sitio web |
| `!auto` | Aprendizaje autónomo |
| `!razonar <tarea>` | Activa razonamiento con herramientas |
| `!buscar <query>` | Busca en memoria |
| `!guardar <texto>` | Guarda en memoria |
| `!provider <nombre>` | Cambia de proveedor |
| `!modelo <nombre>` | Cambia de modelo |
| `!apikey <prov> <key>` | Configura API key |
| `!proveedores` | Lista proveedores |
| `!exportar <archivo>` | Exporta conocimiento |
| `salir` | Termina sesión |

## 🔒 Licencia

MIT
