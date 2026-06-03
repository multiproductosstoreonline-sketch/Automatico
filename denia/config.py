import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CHROMA_DIR = os.path.join(DATA_DIR, "chroma")
KNOWLEDGE_DIR = os.path.join(DATA_DIR, "knowledge")
EXPORT_DIR = os.path.join(DATA_DIR, "exports")
LOGS_DIR = os.path.join(DATA_DIR, "logs")

for d in [DATA_DIR, CHROMA_DIR, KNOWLEDGE_DIR, EXPORT_DIR, LOGS_DIR]:
    os.makedirs(d, exist_ok=True)

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
DEFAULT_PROVIDER = "copilot"
DEFAULT_MODEL = "gpt-4o-2024-11-20"

MAX_GENERATION_LENGTH = 256
MAX_CONTEXT_CHUNKS = 5
CHUNK_SIZE = 512
CHUNK_OVERLAP = 32

TEMPERATURE = 0.7
TOP_P = 0.92
TOP_K = 40
REPETITION_PENALTY = 1.15

MAX_TOOL_OUTPUT = 8000
MAX_CONVERSATION_HISTORY = 50
MAX_AGENT_ITERATIONS = 12
