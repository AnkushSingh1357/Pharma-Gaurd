import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from qdrant_client import QdrantClient
from app.integrations.hf_embed import get_retrieval_hf_encoder

client = QdrantClient(host='localhost', port=6333)
encoder = get_retrieval_hf_encoder()
vector = encoder.embed('Alectinib adverse reactions and common side effects')

response = client.query_points(collection_name='ai_knowledge_spine_chunks', query=vector, limit=15, with_payload=True)
for i, p in enumerate(response.points):
    source_id = p.payload.get('source_id', '')
    print(f"--- RANK {i+1} | Source ID: {source_id} | Score: {p.score} ---")
    if "lbl" in source_id.lower():
        print("TEXT:", p.payload.get('text'))
