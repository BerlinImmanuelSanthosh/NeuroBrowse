import chromadb
from chromadb.config import Settings
import json
import time
import os

class AgentMemory:
    def __init__(self):
        self.client = chromadb.Client(Settings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=os.path.join(os.path.dirname(__file__), "..", "memory_store"),
            anonymized_telemetry=False
        ))
        try:
            self.collection = self.client.get_collection("agent_memory")
        except:
            self.collection = self.client.create_collection("agent_memory")

    def save_task(self, task: str, steps: list, result: str):
        doc_id = f"task_{int(time.time())}"
        self.collection.add(
            documents=[task],
            metadatas=[{"steps": json.dumps(steps), "result": result, "timestamp": time.time()}],
            ids=[doc_id]
        )

    def recall_similar(self, task: str, n=3) -> list:
        try:
            results = self.collection.query(query_texts=[task], n_results=n)
            memories = []
            for i, doc in enumerate(results["documents"][0]):
                meta = results["metadatas"][0][i]
                memories.append({
                    "task": doc,
                    "steps": json.loads(meta.get("steps", "[]")),
                    "result": meta.get("result", "")
                })
            return memories
        except:
            return []

    def get_all_tasks(self) -> list:
        try:
            results = self.collection.get()
            tasks = []
            for i, doc in enumerate(results["documents"]):
                meta = results["metadatas"][i]
                tasks.append({
                    "task": doc,
                    "result": meta.get("result", ""),
                    "timestamp": meta.get("timestamp", 0)
                })
            return sorted(tasks, key=lambda x: x["timestamp"], reverse=True)
        except:
            return []
