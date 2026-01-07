"""Vector database service for semantic expense search (long-term memory)."""
import chromadb
from chromadb.config import Settings
from dataclasses import dataclass
import logging
import os

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_db")


@dataclass
class ExpenseMatch:
    """Result from a vector similarity search."""
    text: str
    category: str
    amount: float
    distance: float


class VectorDBService:
    """ChromaDB wrapper for storing and searching expense embeddings."""

    def __init__(self):
        self.client = None
        self.collection = None

    def initialize_collection(self):
        """Initialize ChromaDB with persistent storage."""
        os.makedirs(DATA_DIR, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=DATA_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="expenses",
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"VectorDB ready: {self.collection.count()} documents")

    def add_expense(self, expense_id: str, expense_text: str, metadata: dict):
        """Add an expense to the vector store."""
        if not self.collection:
            raise RuntimeError("VectorDB not initialized")

        self.collection.add(
            ids=[expense_id],
            documents=[expense_text],
            metadatas=[metadata]
        )

    def search_similar(self, query: str, limit: int = 5) -> list[ExpenseMatch]:
        """Find expenses similar to the query text."""
        if not self.collection or self.collection.count() == 0:
            return []

        results = self.collection.query(
            query_texts=[query],
            n_results=min(limit, self.collection.count())
        )

        matches = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                meta = results["metadatas"][0][i] if results["metadatas"] else {}
                dist = results["distances"][0][i] if results["distances"] else 0.0
                matches.append(ExpenseMatch(
                    text=doc,
                    category=meta.get("category", "other"),
                    amount=meta.get("amount", 0.0),
                    distance=dist
                ))

        return matches


vector_db = VectorDBService()
