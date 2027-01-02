"""Sovereign zero-API-key dense semantic embeddings, SHA-256 disk cache, WiredChunkGraph, and BM25+RRF."""

from __future__ import annotations

import hashlib
import json
import math
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.nlp_chunker import (
    SemanticChunk,
    extract_clinical_entities,
    normalize_clinical_text,
    tokenize_clinical,
)

EMBEDDING_DIM = 384
SEMANTIC_EDGE_THRESHOLD = 0.28
CACHE_DIR = Path(__file__).resolve().parents[1] / ".rag_cache"


def _stable_bucket(feature: str, dim: int = EMBEDDING_DIM) -> tuple[int, float]:
    """Deterministic signed feature hashing via CRC32/Blake2b (zero external deps)."""
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    val = int.from_bytes(digest, "little")
    idx = val % dim
    sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
    return idx, sign


def _char_ngrams(text: str) -> list[str]:
    cleaned = " ".join(normalize_clinical_text(text).lower().split())
    if len(cleaned) < 3:
        return [cleaned] if cleaned else []
    padded = f"^{cleaned}$"
    grams: list[str] = []
    for n in (3, 4):
        if len(padded) >= n:
            for i in range(len(padded) - n + 1):
                grams.append(f"c{n}:{padded[i : i + n]}")
    return grams


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm <= 1e-12:
        return vec
    inv = 1.0 / norm
    return [round(v * inv, 6) for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


@dataclass
class GraphEdge:
    target_id: str
    edge_type: str  # NEXT_CHUNK | PREV_CHUNK | SEMANTIC_LINK | CLINICAL_ENTITY_LINK
    weight: float
    shared_entities: list[str] = field(default_factory=list)


class WiredChunkGraph:
    """Knowledge graph connecting chunks via adjacency, semantic similarity, and shared clinical entities."""

    def __init__(self, chunks: list[SemanticChunk], vectors: dict[str, list[float]]) -> None:
        self.chunks_by_id: dict[str, SemanticChunk] = {c.chunk_id: c for c in chunks}
        self.vectors = vectors
        self.edges: dict[str, list[GraphEdge]] = defaultdict(list)
        self._build_graph(chunks)

    def _build_graph(self, chunks: list[SemanticChunk]) -> None:
        # 1. Adjacent chunk edges (NEXT_CHUNK / PREV_CHUNK) within same file
        by_file: dict[tuple[str, str], list[SemanticChunk]] = defaultdict(list)
        for c in chunks:
            by_file[(c.folder, c.file)].append(c)

        for file_chunks in by_file.values():
            file_chunks.sort(key=lambda ch: ch.chunk_index)
            for i in range(len(file_chunks) - 1):
                a, b = file_chunks[i], file_chunks[i + 1]
                self.edges[a.chunk_id].append(GraphEdge(b.chunk_id, "NEXT_CHUNK", 0.85))
                self.edges[b.chunk_id].append(GraphEdge(a.chunk_id, "PREV_CHUNK", 0.75))

        # 2. Shared clinical entity links (CLINICAL_ENTITY_LINK)
        entity_index: dict[str, list[str]] = defaultdict(list)
        for c in chunks:
            for ent in c.entities:
                entity_index[ent].append(c.chunk_id)

        pair_entities: dict[tuple[str, str], list[str]] = defaultdict(list)
        for ent, cids in entity_index.items():
            # Cap fanout on very common entities
            if len(cids) > 40:
                continue
            for i in range(len(cids)):
                for j in range(i + 1, len(cids)):
                    a_id, b_id = cids[i], cids[j]
                    key = (a_id, b_id) if a_id < b_id else (b_id, a_id)
                    pair_entities[key].append(ent)

        for (a_id, b_id), shared in pair_entities.items():
            w = min(0.95, 0.35 + 0.15 * len(shared))
            self.edges[a_id].append(GraphEdge(b_id, "CLINICAL_ENTITY_LINK", w, shared))
            self.edges[b_id].append(GraphEdge(a_id, "CLINICAL_ENTITY_LINK", w, shared))

        # 3. Semantic similarity links (SEMANTIC_LINK, cosine >= 0.28)
        n = len(chunks)
        for i in range(n):
            cid_i = chunks[i].chunk_id
            vec_i = self.vectors.get(cid_i)
            if not vec_i:
                continue
            candidates: list[tuple[str, float]] = []
            for j in range(n):
                if i == j:
                    continue
                cid_j = chunks[j].chunk_id
                vec_j = self.vectors.get(cid_j)
                if not vec_j:
                    continue
                sim = cosine_similarity(vec_i, vec_j)
                if sim >= SEMANTIC_EDGE_THRESHOLD:
                    candidates.append((cid_j, sim))
            candidates.sort(key=lambda x: x[1], reverse=True)
            for cid_j, sim in candidates[:5]:
                self.edges[cid_i].append(GraphEdge(cid_j, "SEMANTIC_LINK", round(sim, 4)))

    def neighbors(self, chunk_id: str) -> list[GraphEdge]:
        return self.edges.get(chunk_id, [])

    def edge_summary(self) -> dict[str, int]:
        counts: Counter[str] = Counter()
        for edge_list in self.edges.values():
            for e in edge_list:
                counts[e.edge_type] += 1
        return dict(counts)

    def spread_activation(
        self,
        seed_scores: dict[str, float],
        hops: int = 2,
        decay: float = 0.45,
    ) -> tuple[dict[str, float], list[dict[str, Any]]]:
        """Multi-hop spreading activation across NEXT/PREV, SEMANTIC_LINK, and CLINICAL_ENTITY_LINK."""
        activation: dict[str, float] = dict(seed_scores)
        frontier: dict[str, float] = dict(seed_scores)
        hop_trace: list[dict[str, Any]] = []

        for hop in range(1, hops + 1):
            next_frontier: dict[str, float] = defaultdict(float)
            for src_id, src_score in frontier.items():
                if src_score <= 0.01:
                    continue
                for edge in self.edges.get(src_id, []):
                    propagated = src_score * edge.weight * (decay ** hop)
                    if propagated > 0.01:
                        next_frontier[edge.target_id] += propagated
                        if len(hop_trace) < 16:
                            hop_trace.append(
                                {
                                    "hop": hop,
                                    "from": src_id,
                                    "to": edge.target_id,
                                    "edge_type": edge.edge_type,
                                    "weight": round(edge.weight, 3),
                                }
                            )
            for tid, val in next_frontier.items():
                activation[tid] = activation.get(tid, 0.0) + val
            frontier = dict(next_frontier)

        return activation, hop_trace


class SovereignEmbeddingIndex:
    """Zero-API-key hashed dense semantic embeddings + IDF + SHA-256 disk cache + BM25 + RRF."""

    def __init__(self, chunks: list[SemanticChunk], cache_dir: Path | None = None) -> None:
        self.chunks = chunks
        self.cache_dir = cache_dir or CACHE_DIR
        self.idf: dict[str, float] = {}
        self.vectors: dict[str, list[float]] = {}
        self._corpus_hash = self._compute_corpus_hash(chunks)
        self._load_or_build()
        self.graph = WiredChunkGraph(self.chunks, self.vectors)

    @staticmethod
    def _compute_corpus_hash(chunks: list[SemanticChunk]) -> str:
        h = hashlib.sha256()
        h.update(f"dim={EMBEDDING_DIM}:".encode("utf-8"))
        for c in chunks:
            h.update(c.chunk_id.encode("utf-8", errors="ignore"))
            h.update(b"\x00")
            h.update(c.text.encode("utf-8", errors="ignore"))
            h.update(b"\n")
        return h.hexdigest()

    def _embed_text(self, text: str, tokens: list[str] | None = None) -> list[float]:
        toks = tokens if tokens is not None else tokenize_clinical(text)
        vec = [0.0] * EMBEDDING_DIM

        tf = Counter(toks)
        total_toks = max(len(toks), 1)
        for term, cnt in tf.items():
            idf = self.idf.get(term, 1.5)
            w = (1.0 + math.log(cnt)) * idf * (1.0 / math.sqrt(total_toks))
            idx, sign = _stable_bucket(f"w:{term}")
            vec[idx] += sign * w * 1.4

        # Character n-grams for morphological / multilingual / typo resilience
        grams = _char_ngrams(text)
        g_tf = Counter(grams)
        g_norm = max(len(grams), 1)
        for g, cnt in g_tf.items():
            gw = (cnt / g_norm) * 0.85
            idx, sign = _stable_bucket(g)
            vec[idx] += sign * gw

        return _l2_normalize(vec)

    def _load_or_build(self) -> None:
        cache_file = self.cache_dir / f"rag_{self._corpus_hash[:24]}.json.zlib"
        if cache_file.exists():
            try:
                raw = zlib.decompress(cache_file.read_bytes()).decode("utf-8")
                payload = json.loads(raw)
                if payload.get("corpus_hash") == self._corpus_hash:
                    self.idf = payload["idf"]
                    self.vectors = payload["vectors"]
                    return
            except Exception:
                pass

        n_docs = max(len(self.chunks), 1)
        df: Counter[str] = Counter()
        for c in self.chunks:
            for term in set(c.tokens):
                df[term] += 1

        self.idf = {
            term: round(math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0, 5)
            for term, freq in df.items()
        }
        self.vectors = {
            c.chunk_id: self._embed_text(f"{c.section} {c.text}", c.tokens)
            for c in self.chunks
        }

        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(
                {
                    "corpus_hash": self._corpus_hash,
                    "dim": EMBEDDING_DIM,
                    "idf": self.idf,
                    "vectors": self.vectors,
                },
                separators=(",", ":"),
            ).encode("utf-8")
            cache_file.write_bytes(zlib.compress(payload, level=4))
        except OSError:
            pass

    def embed_query(self, query: str) -> list[float]:
        return self._embed_text(query, tokenize_clinical(query))

    def _bm25_scores(self, query: str, chunks: list[SemanticChunk]) -> dict[str, float]:
        q_tokens = tokenize_clinical(query)
        if not q_tokens or not chunks:
            return {}
        n_docs = len(chunks)
        avgdl = sum(len(c.tokens) for c in chunks) / max(n_docs, 1)
        df: Counter[str] = Counter()
        for c in chunks:
            for term in set(c.tokens):
                df[term] += 1

        k1, b = 1.5, 0.75
        q_lower = normalize_clinical_text(query).lower().strip()
        scores: dict[str, float] = {}
        for c in chunks:
            tf = Counter(c.tokens)
            dl = max(len(c.tokens), 1)
            sc = 0.0
            header_tokens = set(tokenize_clinical(f"{c.file} {c.section}"))
            for term in q_tokens:
                if tf[term] == 0:
                    continue
                idf = math.log((n_docs - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
                num = tf[term] * (k1 + 1.0)
                den = tf[term] + k1 * (1.0 - b + b * (dl / max(avgdl, 1.0)))
                sc += idf * (num / den)
                if term in header_tokens:
                    sc += 0.6 * idf
            if q_lower and (q_lower in c.section.lower() or q_lower in c.text.lower()):
                sc += 1.5
            if c.section.lower().startswith("sources"):
                sc *= 0.35
            if sc > 0:
                scores[c.chunk_id] = sc
        return scores

    def hybrid_search(
        self,
        query: str,
        top_k: int = 4,
        extra_chunks: list[SemanticChunk] | None = None,
        boost_patient: bool = False,
        hops: int = 2,
    ) -> dict[str, Any]:
        """
        Hybrid Dense Cosine + BM25 + WiredChunkGraph multi-hop spreading activation
        fused via Reciprocal Rank Fusion (RRF).
        """
        working_chunks = list(self.chunks) + (extra_chunks or [])
        if not working_chunks:
            return {"hits": [], "hop_trace": [], "graph_edges": self.graph.edge_summary()}

        q_vec = self.embed_query(query)
        q_entities = extract_clinical_entities(query)

        # 1. Dense semantic similarity
        dense_scores: dict[str, float] = {}
        for c in working_chunks:
            c_vec = self.vectors.get(c.chunk_id)
            if c_vec is None:
                c_vec = self._embed_text(f"{c.section} {c.text}", c.tokens)
            sim = cosine_similarity(q_vec, c_vec)
            if q_entities and c.entities:
                overlap = len(q_entities & c.entities)
                if overlap:
                    sim += 0.08 * overlap
            if sim > 0.05:
                dense_scores[c.chunk_id] = sim

        # 2. BM25 lexical/synonym scores
        bm25_scores = self._bm25_scores(query, working_chunks)

        # 3. WiredChunkGraph multi-hop spreading activation from top seeds
        seed_ids = set(
            sorted(dense_scores, key=dense_scores.get, reverse=True)[:5]  # type: ignore[arg-type]
        ) | set(
            sorted(bm25_scores, key=bm25_scores.get, reverse=True)[:5]  # type: ignore[arg-type]
        )
        seed_map: dict[str, float] = {}
        for cid in seed_ids:
            seed_map[cid] = max(dense_scores.get(cid, 0.0), min(1.0, bm25_scores.get(cid, 0.0) / 8.0))
        graph_scores, hop_trace = self.graph.spread_activation(seed_map, hops=hops, decay=0.45)

        # 4. Reciprocal Rank Fusion (RRF, k=60)
        k_rrf = 60.0
        dense_rank = {
            cid: idx + 1
            for idx, cid in enumerate(sorted(dense_scores, key=dense_scores.get, reverse=True))  # type: ignore[arg-type]
        }
        bm25_rank = {
            cid: idx + 1
            for idx, cid in enumerate(sorted(bm25_scores, key=bm25_scores.get, reverse=True))  # type: ignore[arg-type]
        }
        graph_rank = {
            cid: idx + 1
            for idx, cid in enumerate(sorted(graph_scores, key=graph_scores.get, reverse=True))  # type: ignore[arg-type]
        }

        chunk_map = {c.chunk_id: c for c in working_chunks}
        rrf_scores: dict[str, float] = {}
        for cid, chunk in chunk_map.items():
            sc = 0.0
            if cid in bm25_rank:
                sc += 1.25 / (k_rrf + bm25_rank[cid])
            if cid in dense_rank:
                sc += 1.0 / (k_rrf + dense_rank[cid])
            if cid in graph_rank:
                sc += 0.85 / (k_rrf + graph_rank[cid])
            if boost_patient and chunk.folder.startswith("patient/") and sc > 0:
                sc *= 1.35
            if sc > 0:
                rrf_scores[cid] = sc

        # File-diversity re-ranking
        ranked_ids = sorted(rrf_scores, key=rrf_scores.get, reverse=True)[: max(top_k * 4, 16)]  # type: ignore[arg-type]
        file_counts: Counter[str] = Counter()
        diversified: list[tuple[SemanticChunk, float]] = []
        for cid in ranked_ids:
            ch = chunk_map[cid]
            fkey = f"{ch.folder}/{ch.file}"
            adj = round(rrf_scores[cid] * (0.82 ** file_counts[fkey]), 5)
            file_counts[fkey] += 1
            diversified.append((ch, adj))
        diversified.sort(key=lambda item: item[1], reverse=True)

        return {
            "hits": diversified[:top_k],
            "hop_trace": hop_trace,
            "graph_edges": self.graph.edge_summary(),
        }
