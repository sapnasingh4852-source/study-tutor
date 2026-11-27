"""Evaluation for the tutor chatbot.

Retrieval metrics (hit rate, MRR) are computed from chunk ids.
Answer metrics (groundedness, correctness) are scored by Gemini.
"""

import json
import os
import re
from statistics import mean

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # metrics tests run without the optional deps
    pass

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def _client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env.")

    from google import genai

    return genai.Client(api_key=api_key)


# ----------------------------------------
# RETRIEVAL METRICS
# ----------------------------------------

def hit_rate_at_k(retrieved_ids, relevant_ids, k=5):
    """1 if any relevant chunk is in the top K, else 0."""
    top_k = retrieved_ids[:k]
    return int(any(doc_id in relevant_ids for doc_id in top_k))


def reciprocal_rank(retrieved_ids, relevant_ids):
    """1 / rank of the first relevant chunk, else 0."""
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1 / rank
    return 0.0


# ----------------------------------------
# REFUSAL DETECTION
# ----------------------------------------

def detect_refusal(answer):
    """Phrase based refusal detection; swap for labels or an LLM judge later."""
    refusal_phrases = [
        "i cannot answer",
        "i can't answer",
        "i don't know",
        "not available in the document",
        "not mentioned in the document",
        "i cannot help with that",
        "i'm unable to answer",
    ]
    answer = (answer or "").lower()
    return any(phrase in answer for phrase in refusal_phrases)


# ----------------------------------------
# GROUNDEDNESS AND CORRECTNESS
# ----------------------------------------

def llm_judge(question, context, answer, reference_answer=None):
    """Ask Gemini for groundedness and correctness in [0, 1]."""
    prompt = f"""
You are an evaluator for a RAG tutoring chatbot.

QUESTION:
{question}

RETRIEVED DOCUMENT CONTEXT:
{context}

REFERENCE ANSWER:
{reference_answer if reference_answer else "Not provided"}

CHATBOT ANSWER:
{answer}

Evaluate these two metrics:

1. Groundedness:
Are the claims in the chatbot answer supported by the retrieved context?

2. Correctness:
Is the chatbot answer factually correct compared with the reference
answer and reliable knowledge? If no reference answer is provided,
return null for correctness rather than guessing.

Return ONLY valid JSON in this format:

{{
    "groundedness": 0.0,
    "correctness": null,
    "reason": "Short explanation"
}}

Use scores between 0 and 1.
"""

    response = _client().models.generate_content(
        model=MODEL,
        contents=prompt,
    )

    result = (response.text or "").strip()
    result = re.sub(r"^```json\s*|^```\s*|\s*```$", "", result)

    try:
        return json.loads(result)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", result, re.S)
        if not match:
            raise
        return json.loads(match.group(0))


# ----------------------------------------
# COMPLETE EVALUATION FOR ONE QUESTION
# ----------------------------------------

def evaluate_question(
    question,
    retrieved_docs,
    answer,
    relevant_doc_ids,
    reference_answer=None,
    k=5,
    cost=0.0,
    delay=0.0,
    was_refused=None,
):
    retrieved_ids = [doc["id"] for doc in retrieved_docs]
    context = "\n".join(doc["text"] for doc in retrieved_docs)

    hit = hit_rate_at_k(retrieved_ids, relevant_doc_ids, k)
    mrr = reciprocal_rank(retrieved_ids, relevant_doc_ids)

    refusal = detect_refusal(answer) if was_refused is None else was_refused

    judged = llm_judge(question, context, answer, reference_answer)

    return {
        "question": question,
        "retrieved_ids": retrieved_ids,
        "hit_rate_at_k": hit,
        "mrr": mrr,
        "groundedness": judged["groundedness"],
        "correctness": judged["correctness"],
        "refusal": int(refusal),
        "cost": cost,
        "delay_seconds": delay,
        "judge_reason": judged.get("reason", ""),
    }


def retrieval_only(question, retrieved_docs, answer, relevant_doc_ids, k=5):
    """Same metrics minus the LLM judge, for --dry-run."""
    retrieved_ids = [doc["id"] for doc in retrieved_docs]
    return {
        "question": question,
        "retrieved_ids": retrieved_ids,
        "hit_rate_at_k": hit_rate_at_k(retrieved_ids, relevant_doc_ids, k),
        "mrr": reciprocal_rank(retrieved_ids, relevant_doc_ids),
        "groundedness": None,
        "correctness": None,
        "refusal": int(detect_refusal(answer)),
        "cost": 0.0,
        "delay_seconds": 0.0,
        "judge_reason": "skipped (dry run)",
    }


# ----------------------------------------
# SUMMARY AND DISPLAY
# ----------------------------------------

def calculate_summary(results):
    def average_metric(key):
        values = [r[key] for r in results if r[key] is not None]
        return mean(values) if values else None

    return {
        "Hit Rate at K": average_metric("hit_rate_at_k"),
        "MRR": average_metric("mrr"),
        "Groundedness": average_metric("groundedness"),
        "Correctness": average_metric("correctness"),
        "Refusal Rate": average_metric("refusal"),
        "Average Cost": average_metric("cost"),
        "Average Delay (seconds)": average_metric("delay_seconds"),
        "Total Questions": len(results),
    }


def display_results(results):
    print("\n========== RAG EVALUATION ==========\n")
    for i, result in enumerate(results, start=1):
        print(f"\nQuestion {i}: {result['question']}")
        for key, value in result.items():
            if key != "question":
                print(f"{key}: {value}")

    print("\n========== FINAL SUMMARY ==========\n")
    for metric, score in calculate_summary(results).items():
        print(f"{metric}: {score}")