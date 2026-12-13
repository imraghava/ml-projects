"""Hybrid retrieval: BM25 keyword search + dense vector search, fused with RRF.

Keyword search is strong on exact identifiers (``Depends``, ``HTTPException``,
``response_model``); dense search is strong on paraphrases ("how do I make a
parameter optional"). Reciprocal Rank Fusion combines the two rankings without
having to calibrate their very different score scales.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer
from sklearn.preprocessing import normalize

from .ingest import Chunk

TOKEN = re.compile(r"[a-z0-9_]+")
STOP = frozenset(ENGLISH_STOP_WORDS) - {"not", "no", "none"}


def tokenize(text: str) -> list[str]:
    """Lower-case word tokens; snake_case identifiers are also split into parts."""
    out = []
    for tok in TOKEN.findall(text.lower()):
        if tok in STOP or len(tok) < 2:
            continue
        out.append(tok)
        if "_" in tok:
            out.extend(p for p in tok.split("_") if len(p) > 1 and p not in STOP)
    return out


class BM25:
    """Okapi BM25 over a sparse term matrix (k1=1.5, b=0.75)."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.vectorizer = CountVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None)
        tf = self.vectorizer.fit_transform(texts).tocsc().astype(np.float32)
        n_docs = tf.shape[0]
        df = np.diff(tf.indptr)
        self.idf = np.log(1 + (n_docs - df + 0.5) / (df + 0.5)).astype(np.float32)
        lengths = np.asarray(tf.sum(axis=1)).ravel()
        norm = k1 * (1 - b + b * lengths / lengths.mean())
        tf = tf.tocoo()
        weights = tf.data * (k1 + 1) / (tf.data + norm[tf.row])
        self.matrix = sparse.csr_matrix((weights, (tf.row, tf.col)), shape=tf.shape)

    def scores(self, query: str) -> np.ndarray:
        q = self.vectorizer.transform([query])
        q.data[:] = 1.0  # count each query term once
        q = q.multiply(self.idf).tocsr()
        return np.asarray(self.matrix @ q.T.toarray()).ravel()


class Embedder(Protocol):
    name: str

    def fit(self, texts: list[str]) -> Embedder: ...
    def encode(self, texts: list[str]) -> np.ndarray: ...


class LSAEmbedder:
    """Offline dense embedder: TF-IDF + truncated SVD (latent semantic analysis).

    Needs no model download, so tests and CI run anywhere. Swap in a neural
    embedder (below) for production-quality semantic matching.
    """

    name = "lsa-256"

    def __init__(self, dim: int = 256, seed: int = 0):
        self.tfidf = TfidfVectorizer(
            tokenizer=tokenize, lowercase=False, token_pattern=None, sublinear_tf=True, ngram_range=(1, 2), min_df=2
        )
        self.svd = TruncatedSVD(n_components=dim, random_state=seed)

    def fit(self, texts: list[str]) -> LSAEmbedder:
        self.svd.fit(self.tfidf.fit_transform(texts))
        return self

    def encode(self, texts: list[str]) -> np.ndarray:
        return normalize(self.svd.transform(self.tfidf.transform(texts))).astype(np.float32)


class SentenceTransformerEmbedder:
    """Neural embedder (default: all-MiniLM-L6-v2, 384-d), used in the live demo."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer

        self.name = model_name.split("/")[-1]
        self.model = SentenceTransformer(model_name)

    def fit(self, texts: list[str]) -> SentenceTransformerEmbedder:
        return self

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False).astype(
            np.float32
        )


def make_embedder(kind: str = "auto") -> Embedder:
    if kind in ("auto", "minilm"):
        try:
            return SentenceTransformerEmbedder()
        except Exception:  # package missing or model download blocked
            if kind == "minilm":
                raise
    return LSAEmbedder()


class VectorIndex:
    """Inner-product index over normalised vectors (FAISS when installed, NumPy otherwise)."""

    def __init__(self, vectors: np.ndarray):
        self.vectors = vectors
        try:
            import faiss

            self.index = faiss.IndexFlatIP(vectors.shape[1])
            self.index.add(vectors)
        except ImportError:
            self.index = None

    def search(self, query_vec: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        if self.index is not None:
            scores, ids = self.index.search(query_vec.reshape(1, -1), min(k, self.vectors.shape[0]))
            keep = ids[0] >= 0  # FAISS pads with -1 when k exceeds the index size
            return ids[0][keep], scores[0][keep]
        sims = self.vectors @ query_vec
        ids = np.argsort(-sims)[:k]
        return ids, sims[ids]


@dataclass
class Hit:
    chunk: Chunk
    score: float
    bm25_rank: int | None = None
    dense_rank: int | None = None
    dense_sim: float = 0.0


@dataclass
class SearchResult:
    hits: list[Hit]
    coverage: float  # out-of-scope guardrail signal, see query_coverage()
    top_dense_sim: float
    top_bm25: float
    extra: dict = field(default_factory=dict)


class HybridRetriever:
    MODES = ("bm25", "dense", "hybrid")

    def __init__(self, chunks: list[Chunk], embedder: Embedder, rrf_k: int = 60, pool: int = 50):
        self.chunks = chunks
        texts = [c.for_index() for c in chunks]
        self.bm25 = BM25(texts)
        self.embedder = embedder.fit(texts)
        self.index = VectorIndex(self.embedder.encode(texts))
        self.rrf_k, self.pool = rrf_k, pool

    def search(self, query: str, k: int = 5, mode: str = "hybrid") -> SearchResult:
        if mode not in self.MODES:
            raise ValueError(f"mode must be one of {self.MODES}")
        bm = self.bm25.scores(query)
        bm_ids = np.argsort(-bm)[: self.pool]
        qv = self.embedder.encode([query])[0]
        d_ids, d_sims = self.index.search(qv, self.pool)
        sim_of = dict(zip(d_ids.tolist(), d_sims.tolist(), strict=True))

        bm_rank = {int(i): r for r, i in enumerate(bm_ids) if bm[i] > 0}
        d_rank = {int(i): r for r, i in enumerate(d_ids)}
        if mode == "bm25":
            fused = {i: float(bm[i]) for i in bm_rank}
        elif mode == "dense":
            fused = {i: sim_of[i] for i in d_rank}
        else:
            fused = {}
            for ranks in (bm_rank, d_rank):
                for i, r in ranks.items():
                    fused[i] = fused.get(i, 0.0) + 1.0 / (self.rrf_k + r + 1)

        top = sorted(fused, key=fused.get, reverse=True)[:k]
        hits = [
            Hit(
                self.chunks[i],
                fused[i],
                bm_rank.get(i),
                d_rank.get(i),
                sim_of.get(i, float(self.index.vectors[i] @ qv)),
            )
            for i in top
        ]
        return SearchResult(hits, self.query_coverage(query, hits[:3]), float(d_sims[0]), float(bm[bm_ids[0]]))

    def query_coverage(self, query: str, hits: list[Hit]) -> float:
        """IDF-weighted share of the query's terms that appear in the top results.

        Similarity scores only say "this chunk shares *some* words with the question";
        coverage asks whether the *informative* words of the question are actually
        present. Terms the corpus has never seen get the maximum IDF, so a question
        about "Mount Everest" scores low even though "mount" appears in the docs.
        """
        terms = set(tokenize(query))
        if not terms or not hits:
            return 0.0
        vocab, idf = self.bm25.vectorizer.vocabulary_, self.bm25.idf
        weight = {t: float(idf[vocab[t]]) if t in vocab else float(idf.max()) for t in terms}
        seen = set().union(*(tokenize(h.chunk.for_index()) for h in hits))
        return sum(w for t, w in weight.items() if t in seen) / sum(weight.values())
