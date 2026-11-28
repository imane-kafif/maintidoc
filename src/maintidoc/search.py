from functools import lru_cache
from qdrant_client.models import Filter, FieldCondition, MatchAny
from sentence_transformers import SentenceTransformer, CrossEncoder
from maintidoc import config
from maintidoc.index import get_client

RERANK_MODEL = "BAAI/bge-reranker-v2-m3"

@lru_cache(maxsize=1)
def _embedder():
    return SentenceTransformer(config.TEXT_MODEL)

@lru_cache(maxsize=1)
def _reranker():
    return CrossEncoder(RERANK_MODEL)

def _access_filter(user_groups):
    if not user_groups:
        return None
    return Filter(must=[FieldCondition(key="allowed_groups",
                                       match=MatchAny(any=list(user_groups)))])

def vector_search(query, user_groups, k=15):
    """Recherche vectorielle filtrée par groupes d'accès."""
    q = _embedder().encode(query, normalize_embeddings=True).tolist()
    res = get_client().query_points(
        config.TEXT_COLLECTION, query=q, limit=k,
        query_filter=_access_filter(user_groups), with_payload=True)
    return [dict(h.payload, score=h.score) for h in res.points]

def rerank(query, candidates, top_k=5):
    if not candidates:
        return []
    scores = _reranker().predict([(query, c["text"]) for c in candidates])
    ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
    return [dict(c, rerank_score=float(s)) for c, s in ranked[:top_k]]

def search(query, user_groups, use_reranker=True, k=15, top_k=5):
    cands = vector_search(query, user_groups, k=k)
    return rerank(query, cands, top_k) if use_reranker else cands[:top_k]
