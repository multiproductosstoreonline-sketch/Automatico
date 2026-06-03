import os
import hashlib
import json
import chromadb
from chromadb.config import Settings
from denia.config import CHROMA_DIR, KNOWLEDGE_DIR


class KnowledgeBase:
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=CHROMA_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name="denia_knowledge",
            metadata={"hnsw:space": "cosine"},
        )

    def add_texts(self, texts, metadatas=None):
        if not texts:
            return []

        ids = []
        documents = []
        mds = []

        for i, text in enumerate(texts):
            if not text or not text.strip():
                continue
            if len(text.strip()) < 20:
                continue

            doc_id = hashlib.md5(text.encode("utf-8")).hexdigest()[:16]

            existing = self.collection.get(ids=[doc_id])
            if existing and existing["ids"]:
                continue

            meta = dict(metadatas[i]) if metadatas and isinstance(metadatas[i], dict) else {}
            if "timestamp" not in meta:
                import datetime
                meta["timestamp"] = datetime.datetime.now().isoformat()

            ids.append(doc_id)
            documents.append(text[:2000])
            mds.append(meta)

        if ids:
            self.collection.add(
                documents=documents,
                metadatas=mds,
                ids=ids,
            )
        return ids

    def search(self, query, top_k=5, where=None):
        n_results = min(top_k, self.count())
        if n_results == 0:
            return []

        kwargs = {"query_texts": [query], "n_results": n_results}
        if where:
            kwargs["where"] = where

        results = self.collection.query(**kwargs)

        if not results["ids"] or not results["ids"][0]:
            return []

        output = []
        for i in range(len(results["ids"][0])):
            output.append({
                "id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "distance": results["distances"][0][i] if results.get("distances") else 0,
            })

        return output

    def search_by_topic(self, topic, top_k=10):
        return self.search(topic, top_k=top_k, where={"topic": topic})

    def count(self):
        return self.collection.count()

    def stats(self):
        all_data = self.collection.get()
        docs = all_data["documents"] if all_data else []
        metas = all_data["metadatas"] if all_data else []

        topics = set()
        sources = set()
        for m in (metas or []):
            if m:
                if m.get("topic"):
                    topics.add(m["topic"])
                if m.get("source"):
                    sources.add(m["source"])

        return {
            "total_docs": len(docs),
            "total_chars": sum(len(d) for d in docs) if docs else 0,
            "topics": len(topics),
            "sources": len(sources),
        }

    def get_sources(self):
        all_data = self.collection.get()
        sources = set()
        if all_data and all_data.get("metadatas"):
            for m in all_data["metadatas"]:
                if m and "source" in m:
                    sources.add(m["source"])
        return list(sources)

    def get_topics(self):
        all_data = self.collection.get()
        topics = set()
        if all_data and all_data.get("metadatas"):
            for m in all_data["metadatas"]:
                if m and "topic" in m:
                    topics.add(m["topic"])
        return list(topics)

    def delete_duplicates(self):
        all_data = self.collection.get()
        if not all_data or not all_data["ids"]:
            return 0

        seen = set()
        to_delete = []
        for i, doc in enumerate(all_data["documents"]):
            key = doc[:100]
            if key in seen:
                to_delete.append(all_data["ids"][i])
            seen.add(key)

        if to_delete:
            self.collection.delete(ids=to_delete)
        return len(to_delete)

    def export_json(self, filepath=None):
        all_data = self.collection.get()
        if not all_data or not all_data["ids"]:
            return None

        export = []
        for i in range(len(all_data["ids"])):
            export.append({
                "id": all_data["ids"][i],
                "content": all_data["documents"][i],
                "metadata": all_data["metadatas"][i] if all_data["metadatas"] else {},
            })

        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(export, f, indent=2, ensure_ascii=False)
            return filepath
        return export

    def import_json(self, filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        docs = []
        metas = []
        for item in data:
            docs.append(item.get("content", ""))
            metas.append(item.get("metadata", {}))

        return self.add_texts(docs, metas)

    def clear(self):
        all_data = self.collection.get()
        if all_data and all_data["ids"]:
            self.collection.delete(ids=all_data["ids"])
