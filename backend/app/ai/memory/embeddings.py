import hashlib
import io
import json
import math
import re
from typing import List, Tuple


EMBEDDING_DIM = 128


def extract_text_from_bytes(filename: str, data: bytes) -> Tuple[str, str]:
    """Extracts plain text from supported document formats."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else "txt"
    if ext == "pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        pages = [p.extract_text() or "" for p in reader.pages]
        return "\n\n".join(pages).strip(), "PDF"
    if ext in ("md", "markdown"):
        return data.decode("utf-8", errors="replace"), "MARKDOWN"
    if ext == "csv":
        return data.decode("utf-8", errors="replace"), "CSV"
    if ext == "json":
        try:
            obj = json.loads(data.decode("utf-8", errors="replace"))
            return json.dumps(obj, indent=2), "JSON"
        except Exception:
            return data.decode("utf-8", errors="replace"), "JSON"
    return data.decode("utf-8", errors="replace"), "TEXT"


def chunk_text(text: str, chunk_size: int = 220, overlap: int = 40) -> List[Tuple[str, int]]:
    """Token-approximate sliding window chunker returning (chunk_text, word_count)."""
    words = text.split()
    if not words:
        return []
    chunks: List[Tuple[str, int]] = []
    step = max(1, chunk_size - overlap)
    for start in range(0, len(words), step):
        slice_words = words[start : start + chunk_size]
        if not slice_words:
            break
        chunks.append((" ".join(slice_words), len(slice_words)))
        if start + chunk_size >= len(words):
            break
    return chunks


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]{2,}", text.lower())


def embed_text_local(text: str, dim: int = EMBEDDING_DIM) -> List[float]:
    """Deterministic local feature-hashing vector (normalized L2) for portable cosine retrieval.

    Used when an external embedding API key is not configured so hybrid vector+keyword RAG works
    deterministically on both PostgreSQL and SQLite without fabricating external API calls.
    """
    vec = [0.0] * dim
    tokens = tokenize(text)
    if not tokens:
        return vec

    # Unigrams + bigrams for better semantic phrase sensitivity
    features = list(tokens)
    features.extend(f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1))

    for feat in features:
        h = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
