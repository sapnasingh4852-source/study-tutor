"""Retrieval and generation for the tutor chatbot.

Docs live in docs/*.md. Every paragraph is a chunk with a stable id
("<file>::<n>"), because the evaluator needs ids that survive restarts.
"""

import os
import re
import time
from pathlib import Path
from statistics import mean

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # metrics tests run without the optional deps
    pass

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_WORDS = 90
TOP_K = 4

SYSTEM_PROMPT = """You are a patient study tutor for a computer science student.

Rules:
- Answer only from the numbered notes in the prompt.
- Cite the chunk ids you used, like [normalization::0].
- If the notes do not contain the answer, reply exactly:
  "I don't know based on the provided notes."
- Explain in short steps, then give one small example when it helps.
"""


# ----------------------------------------
# CHUNKING
# ----------------------------------------

def _paragraphs(text):
    for block in re.split(r"\n\s*\n", text):
        block = " ".join(block.split())
        if block:
            yield block


def chunk_text(filename, text):
    """Split a markdown file into <= MAX_WORDS chunks, ids <file>::<n>."""
    chunks = []
    buffer = []

    def flush():
        if buffer:
            chunks.append({
                "id": f"{filename}::{len(chunks)}",
                "source": filename,
                "text": " ".join(buffer),
            })
            buffer.clear()

    for paragraph in _paragraphs(text):
        words = paragraph.split()
        if len(words) > MAX_WORDS:
            flush()
            for start in range(0, len(words), MAX_WORDS):
                buffer.append(" ".join(words[start:start + MAX_WORDS]))
                flush()
            continue

        buffer.append(paragraph)
        if sum(len(p.split()) for p in buffer) > MAX_WORDS:
            buffer.pop()
            flush()
            buffer.append(paragraph)

    flush()
    return chunks


def load_chunks(docs_dir=DOCS_DIR):
    chunks = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        chunks.extend(chunk_text(path.stem, path.read_text(encoding="utf-8")))
    return chunks


# ----------------------------------------
# BM25 SEARCH
# ----------------------------------------

STOPWORDS = {
    "a", "about", "after", "all", "also", "an", "and", "any", "are", "as",
    "at", "be", "before", "between", "but", "by", "can", "could", "did",
    "do", "does", "during", "each", "every", "for", "from", "had", "has",
    "have", "how", "i", "if", "in", "into", "is", "it", "its", "just",
    "may", "me", "more", "most", "my", "no", "not", "of", "on", "only",
    "or", "other", "our", "over", "should", "so", "some", "still", "such",
    "than", "that", "the", "their", "them", "then", "there", "these",
    "they", "this", "those", "to", "under", "use", "used", "using", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "why", "will", "with", "would", "you", "your",
}


def tokenize(text):
    return [
        token for token in re.findall(r"[a-z0-9]+", text.lower())
        if len(token) > 1 and token not in STOPWORDS
    ]


class BM25:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.docs = [tokenize(c["text"]) for c in chunks]
        self.avg_len = mean(len(d) for d in self.docs) if self.docs else 0.0

        self.df = {}
        for doc in self.docs:
            for term in set(doc):
                self.df[term] = self.df.get(term, 0) + 1

    def idf(self, term):
        n = len(self.docs)
        df = self.df.get(term, 0)
        return 0.0 if df == 0 else 1 + (n - df + 0.5) / (df + 0.5)

    def score(self, query_terms, index):
        doc = self.docs[index]
        length = len(doc)
        total = 0.0
        for term in query_terms:
            tf = doc.count(term)
            if tf == 0:
                continue
            denom = tf + self.k1 * (1 - self.b + self.b * length / (self.avg_len or 1))
            total += self.idf(term) * tf * (self.k1 + 1) / denom
        return total

    def search(self, query, k=TOP_K):
        query_terms = tokenize(query)
        scored = [(self.score(query_terms, i), i) for i in range(len(self.chunks))]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [self.chunks[i] for score, i in scored[:k] if score > 0]


# ----------------------------------------
# GEMINI GENERATION
# ----------------------------------------

def _client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env.")

    from google import genai

    return genai.Client(api_key=api_key)


def build_prompt(question, chunks):
    notes = "\n\n".join(f"[{c['id']}] {c['text']}" for c in chunks)
    return f"NOTES:\n{notes}\n\nSTUDENT QUESTION:\n{question}"


def _cost(input_tokens, output_tokens):
    """Estimated USD. Leave the price vars empty to report 0.0."""
    in_price = float(os.getenv("PRICE_INPUT_PER_M", "0") or 0)
    out_price = float(os.getenv("PRICE_OUTPUT_PER_M", "0") or 0)
    return input_tokens / 1_000_000 * in_price + output_tokens / 1_000_000 * out_price


def generate(question, chunks):
    started = time.time()

    response = _client().models.generate_content(
        model=MODEL,
        contents=build_prompt(question, chunks),
        config={
            "system_instruction": SYSTEM_PROMPT,
            "temperature": 0.2,
        },
    )

    delay = time.time() - started
    usage = getattr(response, "usage_metadata", None)
    input_tokens = getattr(usage, "prompt_token_count", 0) or 0
    output_tokens = getattr(usage, "candidates_token_count", 0) or 0

    return {
        "answer": (response.text or "").strip(),
        "sources": [c["id"] for c in chunks],
        "cost": _cost(input_tokens, output_tokens),
        "delay": delay,
    }


def ask(question, k=TOP_K):
    chunks = load_chunks()
    retrieved = BM25(chunks).search(question, k)
    result = generate(question, retrieved)
    result["retrieved"] = retrieved
    return result