"""Einmalig ausführen: Chunks einbetten und in Chroma speichern.
pip install chromadb sentence-transformers
"""
import chromadb
from sentence_transformers import SentenceTransformer
from common import load_chunks, DB_DIR, COLLECTION, EMBED_MODEL

rows = load_chunks()
print(f"{len(rows)} Chunks geladen")

model = SentenceTransformer(EMBED_MODEL)
embeddings = model.encode(
    [r["text_for_embedding"] for r in rows],
    batch_size=16,
    normalize_embeddings=True,
    show_progress_bar=True,
)

client = chromadb.PersistentClient(path=DB_DIR)
try:
    client.delete_collection(COLLECTION)
except Exception:
    pass
col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

def meta(r):
    keys = ["source_type", "kind", "recipient", "date", "chapter", "section", "page", "context"]
    return {k: r[k] for k in keys if r.get(k) is not None}

B = 200
for i in range(0, len(rows), B):
    part = rows[i:i + B]
    col.add(
        ids=[r["id"] for r in part],
        embeddings=embeddings[i:i + B].tolist(),
        documents=[r["text"] for r in part],
        metadatas=[meta(r) for r in part],
    )
print("Fertig:", col.count(), "Chunks in", DB_DIR)
