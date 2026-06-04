import os
from denia.config_loader import load_config, get_active_provider

_CFG = None

def get_config():
    global _CFG
    if _CFG is None:
        _CFG = load_config()
    return _CFG

def reload_config():
    global _CFG
    _CFG = load_config()
    return _CFG

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CHROMA_DIR = os.path.join(DATA_DIR, "chroma")
KNOWLEDGE_DIR = os.path.join(DATA_DIR, "knowledge")
EXPORT_DIR = os.path.join(DATA_DIR, "exports")
LOGS_DIR = os.path.join(DATA_DIR, "logs")

for d in [DATA_DIR, CHROMA_DIR, KNOWLEDGE_DIR, EXPORT_DIR, LOGS_DIR]:
    os.makedirs(d, exist_ok=True)

cfg = get_config()
k = cfg.get("knowledge", {})
EMBEDDING_MODEL = k.get("embedding_model", "all-MiniLM-L6-v2")
CHUNK_SIZE = k.get("chunk_size", 512)
CHUNK_OVERLAP = k.get("chunk_overlap", 32)
MAX_CONTEXT_CHUNKS = k.get("max_context_chunks", 5)

prov_name, prov = get_active_provider(cfg)
DEFAULT_PROVIDER = prov_name
DEFAULT_MODEL = prov.get("model", "gpt-4o-2024-11-20")

agent_cfg = cfg.get("agent", {})
MAX_AGENT_ITERATIONS = agent_cfg.get("max_iterations", 15)
AGENT_MODE = agent_cfg.get("mode", "normal")

MAX_GENERATION_LENGTH = 256
TEMPERATURE = 0.7
TOP_P = 0.92
TOP_K = 40
REPETITION_PENALTY = 1.15

MAX_TOOL_OUTPUT = 8000
MAX_CONVERSATION_HISTORY = 50
