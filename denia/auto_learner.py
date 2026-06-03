import time
import json
import os
import re
from denia.scraper import WebScraper
from denia.knowledge_base import KnowledgeBase
from denia.generator import Generator
from denia.config import KNOWLEDGE_DIR
from denia.terminal import Colors

SEED_TOPICS = [
    "Inteligencia artificial",
    "Red neuronal artificial",
    "Aprendizaje automático",
    "Procesamiento del lenguaje natural",
    "Física cuántica",
    "Astronomía",
    "Biología molecular",
    "Biotecnología",
    "Historia del mundo",
    "Filosofía",
    "Matemáticas",
    "Literatura universal",
    "Arte renacentista",
    "Música clásica",
    "Economía",
    "Psicología cognitiva",
    "Química orgánica",
    "Programación",
    "Python",
    "JavaScript",
    "Linux",
    "Ciberseguridad",
    "Robótica",
    "Energía renovable",
    "Cambio climático",
]

SEED_URLS = [
    "https://es.wikipedia.org/wiki/Portada",
    "https://es.wikipedia.org/wiki/Ciencia",
    "https://es.wikipedia.org/wiki/Tecnolog%C3%ADa",
    "https://es.wikipedia.org/wiki/Arte",
    "https://es.wikipedia.org/wiki/Historia",
    "https://es.wikipedia.org/wiki/Filosof%C3%ADa",
]


class AutoLearner:
    def __init__(self, knowledge_base=None, scraper=None, generator=None):
        self.kb = knowledge_base or KnowledgeBase()
        self.scraper = scraper or WebScraper()
        self.generator = generator
        self.state_file = os.path.join(KNOWLEDGE_DIR, "auto_learn_state.json")
        self.state = self._load_state()

    def _load_state(self):
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, Exception):
                pass
        return {"learned_topics": [], "learned_urls": [], "cycles": 0, "total_added": 0}

    def _save_state(self):
        with open(self.state_file, "w") as f:
            json.dump(self.state, f, indent=2)

    def learn_topic(self, topic):
        if topic in self.state["learned_topics"]:
            return 0

        texts = self.scraper.learn_wikipedia(topic, depth=2)
        if not texts:
            return 0

        docs = []
        metas = []
        for url, text in texts.items():
            chunks = self._chunk(text)
            docs.extend(chunks)
            metas.extend([{"source": url, "topic": topic}] * len(chunks))

        if docs:
            added = len(self.kb.add_texts(docs, metas))
            self.state["learned_topics"].append(topic)
            self.state["total_added"] += added
            self._save_state()
            return added
        return 0

    def learn_url(self, url, max_pages=3):
        if url in self.state["learned_urls"]:
            return 0

        texts = self.scraper.crawl(url, max_pages=max_pages, domain_only=True)
        if not texts:
            return 0

        docs = []
        metas = []
        for page_url, text in texts.items():
            chunks = self._chunk(text)
            docs.extend(chunks)
            metas.extend([{"source": page_url}] * len(chunks))

        if docs:
            added = len(self.kb.add_texts(docs, metas))
            self.state["learned_urls"].append(url)
            self.state["total_added"] += added
            self._save_state()
            return added
        return 0

    def learn_batch(self, num_topics=5):
        unlearned = [t for t in SEED_TOPICS if t not in self.state["learned_topics"]]
        if not unlearned:
            return 0, []

        batch = unlearned[:num_topics]
        total = 0
        results = []

        for topic in batch:
            added = self.learn_topic(topic)
            if added:
                results.append((topic, added))
                total += added
                print(f"  + {topic}: {added} fragmentos")
            time.sleep(0.3)

        return total, results

    def discover_new_topics(self):
        for url in SEED_URLS[:2]:
            if url in self.state["learned_urls"]:
                continue
            topics = self.scraper.discover_topics(url)
            for t in topics:
                if t not in SEED_TOPICS and t not in self.state["learned_topics"]:
                    added = self.learn_topic(t)
                    if added:
                        print(f"  [Descubierto] {t}: {added} fragmentos")
                    time.sleep(0.3)
            break

    def learn_continuously(self, cycles=1, topics_per_cycle=5):
        print(f"\n{Colors.BOLD}{Colors.CYAN}Aprendizaje Autónomo{Colors.RESET}")
        print(f"{'─' * 50}")
        print(f"Ciclos: {cycles} | Temas por ciclo: {topics_per_cycle}")
        print()

        for cycle in range(cycles):
            print(f"{Colors.YELLOW}Ciclo {cycle + 1}/{cycles}{Colors.RESET}")

            total, results = self.learn_batch(topics_per_cycle)
            if total > 0:
                print(f"  Total: {total} fragmentos añadidos")
            else:
                print(f"  No hay nuevos temas por aprender")

            if cycle == 0:
                self.discover_new_topics()

            stats = self.kb.stats()
            print(f"  Memoria total: {stats['total_docs']} documentos, {stats['topics']} temas")
            print()

        print(f"{Colors.GREEN}Aprendizaje completado.{Colors.RESET}")
        print(f"Total documentos en memoria: {self.kb.count()}")

    def auto_learn_with_reasoning(self, cycles=3):
        print(f"\n{Colors.BOLD}{Colors.CYAN}DenIA aprende autónomamente...{Colors.RESET}")
        print()

        for cycle in range(cycles):
            stats_before = self.kb.count()
            unlearned = [t for t in SEED_TOPICS if t not in self.state["learned_topics"]]

            if not unlearned:
                print("  ✓ Todos los temas base ya están aprendidos")
                self.discover_new_topics()
                break

            batch = unlearned[:3]
            for topic in batch:
                added = self.learn_topic(topic)
                status = f"+{added}" if added else "ya aprendido"
                print(f"  {Colors.GREEN}\u25b6{Colors.RESET} {topic}: {status}")
                time.sleep(0.3)

            stats_after = self.kb.count()
            print(f"  Memoria: {stats_before} → {stats_after} documentos")

            if self.generator and cycle % 2 == 0:
                try:
                    summary = self.generator.think(
                        f"Acabo de aprender sobre: {', '.join(batch)}. "
                        f"Ahora tengo {stats_after} documentos en mi base de conocimiento. "
                        f"¿Qué temas nuevos debería explorar para seguir mejorando?"
                    )
                    print(f"  {Colors.DIM}[Reflexión: {summary[:100]}]{Colors.RESET}")
                except Exception:
                    pass

            print()

        print(f"  {Colors.GREEN}Aprendizaje completado: {self.kb.count()} documentos totales{Colors.RESET}")

    def _chunk(self, text, max_chars=512):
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
