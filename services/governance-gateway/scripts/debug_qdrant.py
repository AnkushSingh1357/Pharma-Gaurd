import os
import sys

# Add the project root to pythonpath
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from qdrant_client import QdrantClient
from app.integrations.hf_embed import get_retrieval_hf_encoder

client = QdrantClient(host='localhost', port=6333)
encoder = get_retrieval_hf_encoder()
vector = encoder.embed('What are the common side effects of Alectinib?')

response = client.query_points(collection_name='ai_knowledge_spine_chunks', query=vector, limit=20, with_payload=True)
for p in response.points:
    print(f"Source ID: {p.payload.get('source_id')} | Score: {p.score}")
