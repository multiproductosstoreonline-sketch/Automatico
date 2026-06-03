import numpy as np
from sentence_transformers import SentenceTransformer
from denia.config import EMBEDDING_MODEL


class Embedder:
    _instance = None

    def __new__(cls, model_name=EMBEDDING_MODEL):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_name=EMBEDDING_MODEL):
        if self._initialized:
            return
        self._initialized = True
        self.model_name = model_name
        print(f"[Embedder] Cargando {model_name}...")
        self.model = SentenceTransformer(model_name)
        dim = getattr(self.model, 'get_sentence_embedding_dimension', getattr(self.model, 'get_embedding_dimension', lambda: 384))()
        print(f"[Embedder] Listo (dimensión: {dim})")

    def embed(self, text):
        return self.model.encode(text, normalize_embeddings=True)

    def embed_batch(self, texts):
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def similarity(self, a, b):
        return float(np.dot(a, b))
