from sentence_transformers import SentenceTransformer, CrossEncoder

print("1/4 BGE-M3 (embeddings texte)...", flush=True)
SentenceTransformer("BAAI/bge-m3")

print("2/4 Reranker bge-reranker-v2-m3...", flush=True)
CrossEncoder("BAAI/bge-reranker-v2-m3")

print("3/4 CLIP images...", flush=True)
SentenceTransformer("clip-ViT-B-32")

print("4/4 CLIP multilingue (requêtes texte)...", flush=True)
SentenceTransformer("sentence-transformers/clip-ViT-B-32-multilingual-v1")

print("Tous les modèles sont téléchargés.", flush=True)
