import hashlib
import math
import re
from functools import lru_cache

from .config import get_settings

TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_./:-]{1,}")


class HashingEmbedder:
    """Small offline embedding fallback.

    It is lexical, not as good as a transformer embedding, but it makes the project run without
    downloading a model. It is deterministic and normalized, so Chroma can still rank chunks.
    """

    def __init__(self, dim: int):
        self.dim = dim

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [self._one(text) for text in texts]

    def _one(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        tokens = TOKEN_RE.findall(text.lower())
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "big") % self.dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[bucket] += sign
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / norm for x in vector]


@lru_cache
def get_embedder() -> HashingEmbedder:
    return HashingEmbedder(get_settings().embedding_dim)
