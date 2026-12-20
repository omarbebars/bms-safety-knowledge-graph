"""Vector RAG baseline over the rendered markdown docs."""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from bdt.config import DOCS_DIR
from bdt.llm.provider import LLM

log = logging.getLogger(__name__)
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class Embedder(Protocol):
    """Turns texts into unit-length vectors."""

    name: str

    def embed(self, texts: list[str]) -> np.ndarray:
        """Return an (n, d) array."""
        ...


class FastEmbedder:
    """all-MiniLM-L6-v2 through fastembed (ONNX, CPU, no torch)."""

    name = "fastembed-minilm"

    def __init__(self) -> None:
        from fastembed import TextEmbedding

        self.model = TextEmbedding(MODEL_NAME)

    def embed(self, texts: list[str]) -> np.ndarray:
        v = np.array(list(self.model.embed(texts)), dtype=float)
        return v / np.linalg.norm(v, axis=1, keepdims=True)


class HashEmbedder:
    """Bag-of-words hashing. Offline fallback and test double, much weaker than MiniLM."""

    name = "hash-bow"

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim))
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z0-9\-\.]+", t.lower()):
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)  # noqa: S324
                out[i, h % self.dim] += 1.0
        n = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(n == 0, 1, n)


def default_embedder() -> Embedder:
    """MiniLM if it loads, else the hash embedder."""
    try:
        return FastEmbedder()
    except Exception as exc:  # noqa: BLE001
        log.warning("fastembed unavailable (%s), using hash embedder", exc)
        return HashEmbedder()


@dataclass
class Chunk:
    """A section of a doc."""

    source: str
    heading: str
    text: str


def chunk_docs(docs_dir: Path = DOCS_DIR) -> list[Chunk]:
    """Split each markdown file at headings, keeping the file title in every chunk."""
    chunks: list[Chunk] = []
    for f in sorted(docs_dir.glob("*.md")):
        text = f.read_text()
        title = text.splitlines()[0].lstrip("# ").strip()
        for part in re.split(r"\n(?=#{2,4} )", text):
            part = part.strip()
            if len(part) < 40:
                continue
            heading = part.splitlines()[0].lstrip("# ").strip()
            chunks.append(Chunk(f.name, heading, f"{title}\n{part}"))
    return chunks


class VectorRAG:
    """Retrieve top-k chunks and let the LLM answer from them."""

    def __init__(self, llm: LLM, embedder: Embedder | None = None, docs_dir: Path = DOCS_DIR):
        self.llm = llm
        self.embedder = embedder or default_embedder()
        self.chunks = chunk_docs(docs_dir)
        self.matrix = self.embedder.embed([c.text for c in self.chunks])

    def search(self, query: str, k: int = 5) -> list[tuple[Chunk, float]]:
        """Top-k chunks by cosine similarity."""
        q = self.embedder.embed([query])[0]
        sims = self.matrix @ q
        idx = np.argsort(-sims)[:k]
        return [(self.chunks[i], float(sims[i])) for i in idx]

    def answer(self, question: str, k: int = 5) -> dict:
        """Return {'text', 'sources', 'input_tokens', 'output_tokens'}."""
        hits = self.search(question, k)
        context = "\n\n---\n\n".join(c.text for c, _ in hits)
        out = self.llm.complete(
            "[role:answer] Answer the question using only the documents. Cite ids such as "
            "REQ-004 or FM-02 when you use them. If the documents do not contain the answer, say so.",
            f"Question: {question}\n\nObservations:\n{context}",
            700,
        )
        return {
            "text": out.text,
            "sources": [f"{c.source}#{c.heading}" for c, _ in hits],
            "input_tokens": out.input_tokens,
            "output_tokens": out.output_tokens,
        }
