import sys
from pathlib import Path

# Add shared and app directories
_retrieval_dir = Path("c:/Users/ASUS/Desktop/Healcare stuff/AS-Application/AS-Application/services/retrieval-service")
sys.path.insert(0, str(_retrieval_dir))
sys.path.insert(0, str(_retrieval_dir.parent.parent / "shared"))

from app.integrations.hf_embed import get_retrieval_hf_encoder

def test_encoder():
    encoder = get_retrieval_hf_encoder()
    if not encoder.available:
        print("FAIL: Encoder not available (sentence-transformers not installed).")
        sys.exit(1)
        
    print("Encoder loaded. Embedding a test sentence...")
    vector = encoder.embed("What is the dose for Aspirin?")
    print(f"Success! Vector generated. Dimension size: {len(vector)}")
    if len(vector) == 768:
        print("PASS: Dimension size perfectly matches Qdrant snapshot!")
    else:
        print("FAIL: Dimension size mismatch.")
        
if __name__ == "__main__":
    test_encoder()
