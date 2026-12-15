"""
ingest.py – indexovanie PDF:  PDF -> text po stranách -> chunky -> tagovanie entít z ontológie
                               -> embeddingy (bge-m3 cez Ollama) -> ChromaDB

Spustenie:  python src/ingest.py            (preindexuje všetko v data/pdf/)
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import chromadb
import ollama
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from ontology import get_ontology, normalize  # noqa: E402


def clean(text: str) -> str:
    text = text.replace("�", "").replace("­", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split(text: str, size: int = config.CHUNK_CHARS, overlap: int = config.CHUNK_OVERLAP) -> list[str]:
    """Rozdelí text na prekrývajúce sa okná; snaží sa deliť na hranici odseku/vety."""
    if len(text) <= size:
        return [text]
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if cut > start + size // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - overlap
    return chunks


def doc_entities(onto, path: Path, first_pages: str) -> list[str]:
    """Hlavné produkty dokumentu – z názvu súboru a úvodu (datasheet nemusí v každom odseku opakovať meno)."""
    from_name = onto.tag_text(normalize(path.stem))
    return sorted(set(from_name) | (set(onto.tag_text(first_pages[:1500])) if not from_name else set()))


def embed(texts: list[str], client: ollama.Client) -> list[list[float]]:
    out = []
    for i in range(0, len(texts), 16):
        out.extend(client.embed(model=config.EMBED_MODEL, input=texts[i:i + 16])["embeddings"])
    return out


def main():
    onto = get_ontology()
    oc = ollama.Client(host=config.OLLAMA_HOST)
    db = chromadb.PersistentClient(path=str(config.DB_DIR))
    try:
        db.delete_collection(config.COLLECTION)
    except Exception:
        pass
    col = db.create_collection(config.COLLECTION, metadata={"hnsw:space": "cosine"})

    pdfs = sorted(config.PDF_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"V {config.PDF_DIR} nie sú žiadne PDF.")
        return
    total = 0
    t0 = time.time()
    for path in pdfs:
        doc = pymupdf.open(path)
        pages = []
        for pno, page in enumerate(doc, start=1):
            try:
                pages.append((pno, clean(page.get_text())))
            except Exception as e:  # poškodená strana
                print(f"  ! {path.name} str. {pno}: {e}")
        d_ents = doc_entities(onto, path, " ".join(t for _, t in pages[:2]))
        ids, docs, metas = [], [], []
        for pno, text in pages:
            for ci, chunk in enumerate(split(text)):
                if len(chunk) < config.MIN_CHUNK_CHARS:
                    continue
                ents = sorted(set(onto.tag_text(chunk)) | set(d_ents))
                meta = {"source": path.name, "page": pno, "entities": "|".join(ents)}
                meta.update({f"ent_{e}": True for e in ents})
                ids.append(f"{path.stem}-p{pno}-c{ci}")
                docs.append(chunk)
                metas.append(meta)
        if not docs:
            print(f"  {path.name}: žiadny text (sken bez OCR?) – preskakujem")
            continue
        # do embeddingu pridáme názov dokumentu – chunk tak „vie“, o akom produkte je
        vectors = embed([f"{path.stem.replace('_', ' ')}\n{d}" for d in docs], oc)
        col.add(ids=ids, documents=docs, metadatas=metas, embeddings=vectors)
        total += len(docs)
        print(f"  {path.name}: {doc.page_count} strán, {len(docs)} chunkov, entity dokumentu: {d_ents}")
    print(f"Hotovo: {len(pdfs)} PDF, {total} chunkov, {time.time() - t0:.0f} s -> {config.DB_DIR}")


if __name__ == "__main__":
    main()
