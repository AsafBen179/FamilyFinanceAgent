"""Tool for semantic search of past expenses."""
import json
from app.services.vector_db import vector_db
import logging

logger = logging.getLogger(__name__)


def search_similar_expenses(query: str, limit: int = 5) -> str:
    """Find similar past expenses using semantic search."""
    try:
        results = vector_db.search_similar(query, limit=limit)

        if not results:
            response = {
                "type": "similar_expenses",
                "query": query,
                "results": [],
                "has_results": False
            }
            return json.dumps(response, ensure_ascii=False)

        similar = []
        for ctx in results:
            similarity = max(0, 1 - ctx.distance)
            similar.append({
                "text": ctx.text,
                "category": ctx.category,
                "amount": ctx.amount,
                "currency": "ILS",
                "similarity": similarity
            })

        response = {
            "type": "similar_expenses",
            "query": query,
            "results": similar,
            "has_results": True
        }
        return json.dumps(response, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Search error: {e}")
        response = {
            "type": "similar_expenses",
            "query": query,
            "error": str(e)
        }
        return json.dumps(response, ensure_ascii=False)
