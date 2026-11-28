import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from sentence_transformers import SentenceTransformer
from maintidoc import config
from maintidoc.extract import extract_all

def get_client():
    if config.USE_DOCKER_QDRANT:
        return QdrantClient(url=config.QDRANT_URL)
    return QdrantClient(path=str(config.QDRANT_PATH))

def point_id(it):
    key = f"{it['doc_id']}|{it['doc_version']}|{it['page']}|{it['element_id']}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))

def main():
    client = get_client()
    if not client.collection_exists(config.TEXT_COLLECTION):
        client.create_collection(
            config.TEXT_COLLECTION,
            vectors_config=VectorParams(size=config.TEXT_DIM, distance=Distance.COSINE),
        )
    items = extract_all()
    model = SentenceTransformer(config.TEXT_MODEL)
    vectors = model.encode([i["text"] for i in items], batch_size=8,
                           normalize_embeddings=True, show_progress_bar=True)
    client.upsert(config.TEXT_COLLECTION, points=[
        PointStruct(id=point_id(i), vector=v.tolist(), payload=i)
        for i, v in zip(items, vectors)
    ])
    print("Points en base :", client.count(config.TEXT_COLLECTION).count)

if __name__ == "__main__":
    main()
