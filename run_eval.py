"""Run the tutor against a question set and score it.

    python run_eval.py                 # full run, needs GEMINI_API_KEY
    python run_eval.py --dry-run       # retrieval only, no API calls
"""

import argparse
import json
from pathlib import Path

import evaluator
import rag

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", default=str(ROOT / "evals" / "questions.json"))
    parser.add_argument("--k", type=int, default=rag.TOP_K)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", default=str(ROOT / "eval_results.json"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    if args.limit:
        questions = questions[:args.limit]

    index = rag.BM25(rag.load_chunks())
    results = []

    for item in questions:
        retrieved = index.search(item["question"], args.k)

        if args.dry_run:
            answer = retrieved[0]["text"][:300] if retrieved else "I don't know based on the provided notes."
            row = evaluator.retrieval_only(
                item["question"], retrieved, answer, item["relevant_ids"], args.k
            )
        else:
            generated = rag.generate(item["question"], retrieved)
            row = evaluator.evaluate_question(
                item["question"],
                retrieved,
                generated["answer"],
                item["relevant_ids"],
                reference_answer=item.get("reference_answer"),
                k=args.k,
                cost=generated["cost"],
                delay=generated["delay"],
            )
            row["answer"] = generated["answer"]

        results.append(row)

    evaluator.display_results(results)

    payload = {"summary": evaluator.calculate_summary(results), "results": results}
    Path(args.out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved {args.out}")


if __name__ == "__main__":
    main()