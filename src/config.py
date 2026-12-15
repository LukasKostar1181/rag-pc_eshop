"""Spoločná konfigurácia. Hodnoty sa dajú prepísať premennými prostredia."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "pdf"
DB_DIR = ROOT / "db" / "chroma"
COLLECTION = "eshop_pdf"

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")  # nie localhost (IPv6 oneskorenie na Windows)
LLM_MODEL = os.getenv("RAG_LLM_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "bge-m3")

# chunking: ~1800 znakov ≈ 450–600 tokenov, prekryv 300 znakov
CHUNK_CHARS = int(os.getenv("RAG_CHUNK_CHARS", 1800))
CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", 300))
MIN_CHUNK_CHARS = 80

TOP_K = int(os.getenv("RAG_TOP_K", 5))
ENTITY_BOOST = 0.12      # o koľko sa zvýhodní chunk označený entitou z otázky (kosínusová podobnosť)
NUM_CTX = 8192
TEMPERATURE = 0.1
# ochrana proti zacykleniu malého modelu („sériu sériu sériu…“)
REPEAT_PENALTY = 1.05    # penalizácia opakovaných tokenov (1.15 už kazilo slovenčinu)
REPEAT_LAST_N = 256      # koľko posledných tokenov sa na penalizáciu sleduje
MAX_TOKENS = 800         # tvrdý limit dĺžky odpovede
