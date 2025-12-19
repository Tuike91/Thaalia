# backend/chroma_store.py
from typing import List
import hashlib
import chromadb
from sentence_transformers import SentenceTransformer

from .config import CHUNK_SIZE, CHUNK_OVERLAP, NUM_RELEVANT_CHUNKS


# Luo pysyvä Chroma-tietokanta projektikansioon
client = chromadb.PersistentClient(path=".chroma")

_COLLECTION_NAME = "materials"
_collection = client.get_or_create_collection(
    _COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"})

# Ladataan sentence-transformers -malli (multilingual, sopii myös suomeksi)
# Ensimmäisellä kerralla lataa mallin, joten voi kestää hetken.
_embedding_model = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# Pidetään mielessä, millä tekstillä indeksi on rakennettu
_last_material_hash: str | None = None


def _split_into_chunks(text: str) -> List[str]:
    """
    Pilkkoo tekstin päällekkäisiin pätkiin (chunks) konfiguraation mukaan.
    Yksinkertainen liukuva ikkuna merkkijonon yli.
    """
    text = text.strip()
    if not text:
        return []

    chunks: List[str] = []
    step = max(1, CHUNK_SIZE - CHUNK_OVERLAP)

    for start in range(0, len(text), step):
        end = start + CHUNK_SIZE
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

    return chunks


def reset_index() -> None:
    """
    Poistaa vanhan indeksin Chromasta ja luo tyhjän kokoelman.
    Kutsutaan aina, kun materiaali vaihtuu.
    """
    global _collection, _last_material_hash
    try:
        client.delete_collection(_COLLECTION_NAME)
    except Exception:
        # Ei haittaa, jos kokoelmaa ei ollut
        pass

    _collection = client.get_or_create_collection(
        _COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"})

    _last_material_hash = None


def build_index_from_material(material_text: str) -> None:
    """
    Rakentaa koko indeksin annetusta kurssimateriaalista.
    Pilkkoo tekstin chunkkeihin ja lisää ne Chromaan omilla embeddingeillä.
    """
    global _last_material_hash

    material_text = material_text.strip()
    if not material_text:
        reset_index()
        return

    # Tarkistetaan, onko materiaali sama kuin aiemmin
    h = hashlib.sha256(
        material_text.encode("utf-8", errors="ignore")
    ).hexdigest()
    if _last_material_hash == h:
        # Sama materiaali, ei tarvitse rakentaa uudestaan
        return

    reset_index()

    chunks = _split_into_chunks(material_text)
    if not chunks:
        return

    # Tehdään embeddingit paikallisesti
    embeddings = _embedding_model.encode(chunks, convert_to_numpy=True)

    ids = [f"{h}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"index": i} for i in range(len(chunks))]

    _collection.add(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
        embeddings=embeddings.tolist(),  # <- muutettu listaksi
    )

    _last_material_hash = h


def query_similar_chunks(query: str, top_k: int | None = None) -> List[str]:
    """
    Hakee Chromasta kyselyä lähimpänä olevat tekstipalat.
    Palauttaa listan chunk-tekstejä.
    """
    query = query.strip()
    if not query:
        return []

    max_results = top_k if top_k is not None else NUM_RELEVANT_CHUNKS

    query_emb = _embedding_model.encode([query], convert_to_numpy=True)

    result = _collection.query(
        query_embeddings=query_emb.tolist(),
        n_results=max_results,
    )

    docs = result.get("documents", [[]])
    if not docs or not docs[0]:
        return []

    return docs[0]


