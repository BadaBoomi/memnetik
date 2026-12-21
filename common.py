import os, json, re
from pathlib import Path

CHUNKS = Path(os.getenv("ADA_CHUNKS", "data/ada_chunks.jsonl"))
DB_DIR = os.getenv("ADA_DB", "./ada_db")
COLLECTION = "ada"
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-m3")

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-flash")


def load_chunks():
    with open(CHUNKS, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def tokenize(text):
    return re.findall(r"\w+", text.lower())
