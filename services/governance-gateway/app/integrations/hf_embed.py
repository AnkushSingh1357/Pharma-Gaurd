import os
from typing import List

try:
    from sentence_transformers import SentenceTransformer
    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False


class HFEncoder:
    def __init__(self, model_name: str = "ncbi/MedCPT-Query-Encoder"):
        self.model_name = model_name
        self._model = None

    @property
    def available(self) -> bool:
        return _AVAILABLE

    def _get_model(self):
        if not self._model and self.available:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed(self, text: str) -> List[float]:
        if not self.available:
            raise RuntimeError("sentence-transformers not installed. Cannot embed.")
        model = self._get_model()
        # MedCPT query encoding
        return model.encode(text).tolist()


def get_retrieval_hf_encoder() -> HFEncoder:
    return HFEncoder()
