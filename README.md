# Study Tutor

A RAG chatbot that answers only from your notes, plus the evaluation harness
from the original script wired to the same pipeline.

Ask a question and the bot retrieves the closest note chunks, answers with
Gemini, and cites the chunk ids it used. If the notes do not cover the topic,
it says so. `run_eval.py` then scores those answers with hit rate, MRR,
refusal, groundedness and correctness.

## Files

| Path | Purpose |
| --- | --- |
| `app.py` | Web server: chat page, `/chat`, `/health` |
| `rag.py` | Chunking, BM25 retrieval, Gemini generation |
| `evaluator.py` | Metrics and the LLM judge |
| `run_eval.py` | Runs a question set and writes `eval_results.json` |
| `web/index.html` | Chat UI (no build step) |
| `docs/*.md` | Sample study notes (normalization, indexes, joins, transactions) |
| `evals/questions.json` | Questions with relevant chunk ids and reference answers |
| `tests/test_core.py` | Unit tests for chunking, retrieval and metrics |

## Setup

```bash
cd tutor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste your key into GEMINI_API_KEY
```

Get a key at https://aistudio.google.com/apikey. Python 3.10+.

## Run the chatbot

```bash
python app.py
```

Open http://localhost:8000. The header shows the chunk count from your notes.

## Run the evaluation

```bash
python run_eval.py --dry-run   # retrieval and refusal only, no API calls
python run_eval.py             # full run with the LLM judge
```

`--dry-run` uses the top chunk as a stand-in answer, so groundedness and
correctness are skipped. A full run calls Gemini once per question plus once
for the judge, and saves `eval_results.json`.

Options: `--k 4` retrieved chunks, `--limit 3` first N questions,
`--out path.json`.

## What the metrics mean

- **Hit Rate at K** - was any relevant chunk in the top K retrieved chunks.
- **MRR** - 1 / rank of the first relevant chunk, so 1.0 means it was ranked first.
- **Groundedness** - judged score for whether the answer is supported by the retrieved context.
- **Correctness** - judged score against the reference answer; `null` when no reference is given.
- **Refusal Rate** - share of answers that declined to answer.
- **Average Cost / Delay** - estimated from token usage and wall time.

Cost stays `0.0` unless you set `PRICE_INPUT_PER_M` and `PRICE_OUTPUT_PER_M`
in `.env`; the price table changes over time, so the script does not guess.

## Add your own notes

1. Drop `.md` files into `docs/`.
2. Restart the app. Chunk ids follow `<filename>::<n>`.
3. To score them, add questions to `evals/questions.json` and list the ids that
   contain the answer:

```bash
python -c "from rag import load_chunks; [print(c['id']) for c in load_chunks()]"
```

Chunk ids are positional, so edits that add or remove paragraphs shift the ids
after that point. Re-check the ids in `questions.json` after rewording a note.

## Tests

```bash
python -m unittest discover -s tests -v
```

They cover chunk ids, BM25 retrieval, prompt building and every metric, and
run without an API key.

## Limits

Retrieval is lexical (BM25), so synonyms and paraphrases can miss. The chat is
single-turn: the browser keeps the transcript, but each request answers from
the notes alone. Swapping in embeddings means changing `BM25.search` in
`rag.py`; the rest of the pipeline and the evaluator stay the same.