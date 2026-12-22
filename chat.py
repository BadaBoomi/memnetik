"""Chat mit Ada (RAG, Hybridsuche, deutsche Antworten)."""
from common import (load_chunks, tokenize, DB_DIR, COLLECTION, EMBED_MODEL,
                    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from openai import OpenAI
import chromadb
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4
from dotenv import load_dotenv

load_dotenv()


PRIMARY_ONLY = False   # True: nur Adas eigene Texte als Quellen
TOP_K = 6
CANDIDATES = 20

SYSTEM = ""
rows = []
by_id = {}
bm25 = None
embedder = None
col = None
llm = None
DEBUG_CONVERSATIONS = os.getenv("DEBUG_CONVERSATIONS", "false").strip().lower() in {
    "1", "true", "yes", "on"
}
CONVERSATIONS_LOG = Path(
    os.getenv("CONVERSATIONS_LOG", "conversations_log.csv"))
_log_lock = Lock()


def _create_completion(session_id, **payload):
    called_at = datetime.now(timezone.utc).isoformat()
    response = llm.chat.completions.create(**payload)
    if DEBUG_CONVERSATIONS:
        CONVERSATIONS_LOG.parent.mkdir(parents=True, exist_ok=True)
        with _log_lock:
            needs_header = (
                not CONVERSATIONS_LOG.exists() or CONVERSATIONS_LOG.stat().st_size == 0
            )
            with CONVERSATIONS_LOG.open("a", newline="", encoding="utf-8") as log_file:
                writer = csv.writer(log_file)
                if needs_header:
                    writer.writerow(
                        ["session_id", "timestamp", "payload", "response"])
                writer.writerow([
                    session_id,
                    called_at,
                    json.dumps(payload, ensure_ascii=False),
                    response.model_dump_json(),
                ])
    return response


def initialize():
    global SYSTEM, rows, by_id, bm25, embedder, col, llm
    if llm is not None:
        return

    SYSTEM = os.getenv("ADA_SYSTEM_PROMPT")
    if not SYSTEM or not SYSTEM.strip():
        raise RuntimeError("ADA_SYSTEM_PROMPT fehlt in der .env-Datei.")

    print("Lade Chunks ...", flush=True)
    rows = load_chunks()
    by_id = {r["id"]: r for r in rows}
    bm25 = BM25Okapi([tokenize(r["text_for_embedding"]) for r in rows])

    print("Lade Embedding-Modell (erster Start: Download ~2 GB) ...", flush=True)
    embedder = SentenceTransformer(EMBED_MODEL)

    print("Öffne Datenbank ...", flush=True)
    col = chromadb.PersistentClient(path=DB_DIR).get_collection(COLLECTION)
    llm = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
    print("Bereit.", flush=True)


def rewrite_query(question, session_id):
    r = _create_completion(
        session_id,
        model=LLM_MODEL,
        messages=[{"role": "user", "content":
                   "Übersetze diese Frage ins Englische und ergänze 3-6 passende englische Suchbegriffe. "
                   "Gib nur den Text aus.\n\n" + question}],
    )
    return r.choices[0].message.content.strip()


def retrieve(question, session_id):
    english = rewrite_query(question, session_id)
    queries = [question, english]
    where = {"source_type": {
        "$in": ["primary_letter", "primary_note"]}} if PRIMARY_ONLY else None

    scores = {}

    def add(ids):
        for rank, i in enumerate(ids):
            # Reciprocal Rank Fusion
            scores[i] = scores.get(i, 0) + 1 / (60 + rank)

    for q in queries:
        emb = embedder.encode([q], normalize_embeddings=True).tolist()
        res = col.query(query_embeddings=emb,
                        n_results=CANDIDATES, where=where)
        add(res["ids"][0])
    bm = bm25.get_scores(tokenize(english))
    order = sorted(range(len(rows)), key=lambda i: -bm[i])
    if PRIMARY_ONLY:
        order = [i for i in order if rows[i]
                 ["source_type"] != "secondary_commentary"]
    add([rows[i]["id"] for i in order[:CANDIDATES]])

    top = sorted(scores, key=scores.get, reverse=True)[:TOP_K]
    return [by_id[i] for i in top], english


def answer(question, history, session_id=None):
    if llm is None:
        initialize()
    session_id = session_id or str(uuid4())
    hits, english = retrieve(question, session_id)
    sources = "\n\n".join(
        f"({h['source_type']}) {h['context']}\n{h['text']}" for h in hits)
    messages = [
        {"role": "system", "content":
            SYSTEM + "\n\nMaterial zur Orientierung:\n" + sources}]
    messages += history[-6:]
    messages.append({"role": "user", "content": question})
    r = _create_completion(session_id, model=LLM_MODEL, messages=messages)
    return r.choices[0].message.content


if __name__ == "__main__":
    initialize()
    print("Ada (KI-Simulation) - Ende mit Strg+C")
    history = []
    cli_session_id = str(uuid4())
    while True:
        try:
            q = input("\nDu: ").strip()
        except KeyboardInterrupt:
            sys.exit(0)
        except EOFError:
            sys.exit(
                "Keine interaktive Eingabe verfügbar. Bitte chat.py in einem Terminal starten.")
        if not q:
            continue
        text = answer(q, history, cli_session_id)
        print("\nAda:", text)
        history += [{"role": "user", "content": q},
                    {"role": "assistant", "content": text}]
