from sentence_transformers import SentenceTransformer
from maintidoc import config
from maintidoc.index import get_client

client = get_client()
model = SentenceTransformer(config.TEXT_MODEL)
q = model.encode("Que signifie le code AL-01 ?", normalize_embeddings=True).tolist()
for h in client.query_points(config.TEXT_COLLECTION, query=q, limit=3).points:
    p = h.payload
    print(round(h.score, 3), p["doc_id"], "p", p["page"], p["element_id"], "|", p["text"][:80])
