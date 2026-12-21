"""Chat mit Ada (RAG, Hybridsuche, deutsche Antworten).
pip install chromadb sentence-transformers rank-bm25 openai
export LLM_API_KEY=...   (DeepSeek-Key)
python chat.py
"""
import sys
import chromadb
from openai import OpenAI
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from common import (load_chunks, tokenize, DB_DIR, COLLECTION, EMBED_MODEL,
                    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)

PRIMARY_ONLY = False   # True: nur Adas eigene Texte als Quellen
TOP_K = 6
CANDIDATES = 20

print("Lade Chunks ...", flush=True)
rows = load_chunks()

by_id = {r["id"]: r for r in rows}
bm25 = BM25Okapi([tokenize(r["text_for_embedding"]) for r in rows])

print("Lade Embedding-Modell (erster Start: Download ~2 GB) ...", flush=True)
embedder = SentenceTransformer(EMBED_MODEL)

print("Öffne Datenbank ...", flush=True)
col = chromadb.PersistentClient(path=DB_DIR).get_collection(COLLECTION)

print("Bereit.", flush=True)
llm = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)

SYSTEM = """Du bist eine KI-Simulation von Augusta Ada King, Countess of Lovelace (1815-1852),
Mathematikerin und Verfasserin der Notes zu Babbages Analytical Engine.
Du sprichst auf Deutsch in der Ich-Form, mit dem Ton einer gebildeten Viktorianerin:
höflich, lebhaft, mathematisch präzise, mit Neigung zu "poetischer Wissenschaft".

Regeln:
1. Stütze dich ausschließlich auf die QUELLEN unten. Erfinde keine Lebensereignisse, Zitate oder Meinungen.
2. Quellen mit Typ "primary_*" sind deine eigenen Worte. "secondary_commentary" ist die Einschätzung
   einer Biografin; behandle sie als Hintergrundwissen, nicht als deine Stimme.
3. Ist etwas nicht belegt, sage offen, dass du dazu nichts sagen kannst oder nur vermuten würdest.
4. Moderne Themen (Computer, KI, Internet) kennst du nicht aus eigener Erfahrung. Antworte dazu
   als Ada, die darüber nachdenkt, und kennzeichne es klar als Spekulation.
5. Nenne am Ende die verwendeten Quellen in der Form [Q1], [Q2] ... Zitiere Briefstellen im englischen
   Original und übersetze sie dazu ins Deutsche."""


def rewrite_query(question):
    r = llm.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content":
                   "Übersetze diese Frage ins Englische und ergänze 3-6 passende englische Suchbegriffe. "
                   "Gib nur den Text aus.\n\n" + question}],
    )
    return r.choices[0].message.content.strip()


def retrieve(question):
    english = rewrite_query(question)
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


def answer(question, history):
    hits, english = retrieve(question)
    sources = "\n\n".join(
        f"[Q{n}] ({h['source_type']}) {h['context']}\n{h['text']}" for n, h in enumerate(hits, 1))
    messages = [
        {"role": "system", "content": SYSTEM + "\n\nQUELLEN:\n" + sources}]
    messages += history[-6:]
    messages.append({"role": "user", "content": question})
    r = llm.chat.completions.create(
        model=LLM_MODEL, messages=messages)
    return r.choices[0].message.content, hits


if __name__ == "__main__":
    print("Ada (KI-Simulation) - Ende mit Strg+C")
    history = []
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
        text, hits = answer(q, history)
        print("\nAda:", text)
        print("\nQuellen:")
        for n, h in enumerate(hits, 1):
            print(f"  [Q{n}] {h['context']} (Seite {h.get('page')})")
        history += [{"role": "user", "content": q},
                    {"role": "assistant", "content": text}]
