import logging
from typing import Any, Dict
from qdrant_client import QdrantClient
from qdrant_client.http import models

from app.integrations.hf_embed import get_retrieval_hf_encoder

logger = logging.getLogger(__name__)

class QdrantRetrievalClient:
    def __init__(self, host: str = "localhost", port: int = 6333, collection_name: str = "ai_knowledge_spine_chunks"):
        self.collection_name = collection_name
        self.client = QdrantClient(host=host, port=port)
        self.encoder = get_retrieval_hf_encoder()

    def search(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        question = payload.get("question", "")
        max_sources = payload.get("max_sources", 5)
        intent = payload.get("intent", "medical_general")
        
        if not question:
            return {"decision": {"outcome": "deny_no_sources", "rationale": ["Empty question."]}, "candidates": []}

        # Embed query using MedCPT
        try:
            vector = self.encoder.embed(question)
        except Exception as e:
            logger.error(f"Failed to embed query: {e}")
            return {"decision": {"outcome": "deny_no_sources", "rationale": [f"Embedding failed: {e}"]}, "candidates": []}

        # Search Qdrant
        fetch_limit = max_sources * 3 if intent in {"medical_dose", "medical_line_of_therapy", "medical_safety"} else max_sources
        try:
            response = self.client.query_points(
                collection_name=self.collection_name,
                query=vector,
                limit=fetch_limit,
                with_payload=True
            )
            search_result = response.points
        except Exception as e:
            logger.error(f"Qdrant search failed: {e}")
            return {"decision": {"outcome": "deny_no_sources", "rationale": [f"Qdrant search failed: {e}"]}, "candidates": []}

        # Map to expected ChunkEvidence schema
        candidates = []
        for scored_point in search_result:
            payload_data = scored_point.payload or {}
            
            # Map the Qdrant payload to our internal structure
            candidates.append({
                "claim_id": payload_data.get("claim_id", ""),
                "chunk_id": payload_data.get("chunk_id", str(scored_point.id)),
                "source_id": payload_data.get("source_id", "UNKNOWN"),
                "text": payload_data.get("text", ""),
                "vector_score": scored_point.score,
                "evidence_score": payload_data.get("evidence_score", scored_point.score), # Fallback to vector score if missing
                "final_score": scored_point.score
            })

        # Proactive Filtering: Prioritize official labels if intent requires it
        if intent in {"medical_dose", "medical_line_of_therapy", "medical_safety"}:
            lbl_candidates = [c for c in candidates if "LBL" in str(c["source_id"]).upper()]
            other_candidates = [c for c in candidates if "LBL" not in str(c["source_id"]).upper()]
            candidates = (lbl_candidates + other_candidates)[:max_sources]
        else:
            candidates = candidates[:max_sources]

        return {
            "decision": {
                "outcome": "allow",
                "rationale": [f"Retrieved {len(candidates)} candidates from Qdrant via MedCPT encoding."]
            },
            "candidates": candidates
        }

def get_retrieval_client() -> QdrantRetrievalClient:
    return QdrantRetrievalClient()
