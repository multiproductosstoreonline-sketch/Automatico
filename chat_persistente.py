#!/usr/bin/env python3
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from denia.knowledge_base import KnowledgeBase
from denia.generator import Generator
from denia.model import Embedder

HISTORY_FILE = "/tmp/denia_history.json"


def load_history():
    try:
        with open(HISTORY_FILE) as f:
            return json.load(f)
    except:
        return []


def save_history(history):
    os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
    with open(HISTORY_FILE, "w") as f:
        json.dump(history[-20:], f)


def main():
    print("Cargando DenIA...", file=sys.stderr)
    kb = KnowledgeBase()
    embedder = Embedder()
    gen = Generator()
    print("¡Listo! Escribe tu mensaje (o 'salir' para terminar)", file=sys.stderr)
    sys.stderr.flush()

    history = []
    mode_line = sys.stdin.readline().strip()

    for line in sys.stdin:
        line = line.strip()
        if not line or line.lower() in ("salir", "quit", "exit", "q"):
            break

        results = kb.search(line, top_k=3)
        answer = gen.answer_rag(line, results, history)
        history.append({"role": "user", "content": line})
        history.append({"role": "assistant", "content": answer})
        if len(history) > 20:
            history = history[-20:]

        print(answer)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
