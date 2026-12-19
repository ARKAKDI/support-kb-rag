# support-kb-rag

The retrieval half of a RAG support bot, built so it can be measured. It splits a
help center into sections, finds the right sections for a customer question with
BM25, embeddings or both, reranks the candidates, and scores every pipeline on
labelled questions with recall@k, MRR and nDCG.

The answer a support bot gives can only be as good as the sections it was given,
so this repo answers one question with numbers: **which retrieval setup puts the
right help article in front of the model?**

It ships with a synthetic help center for a made-up payment platform, **Paylane**
(15 articles, 59 sections in [`kb/`](kb): payouts, refunds, disputes, 3D Secure,
declines, webhooks, API errors), and 48 labelled merchant questions in
[`evals/queries.jsonl`](evals/queries.jsonl), split into 16 dev and 32 test questions.

Core code needs only `numpy`. Real embedding models and rerankers plug in when you have them.

## How it works

```
kb/*.md ──> sections ──┬─> BM25 ─────────────────┐
                       │                         ├─> RRF fusion ──> top 20 ──> reranker ──> top k
                       └─> embedder ──> cosine ──┘        (hybrid)                            │
                                                                                              v
evals/queries.jsonl ─────────────────────────────> hit@1, recall@3/5, MRR@10, nDCG@10, misses per query
```

| Part | Options |
|---|---|
| Embedders | `hashing` (signed hashing of words and character n-grams, typo tolerant), `lsa` (TF-IDF + SVD fitted on the KB), `st:<model>` (any sentence-transformers model), `api:<model>` (any OpenAI-compatible `/embeddings` endpoint, cached on disk) |
| Retrievers | `bm25`, `dense:<embedder>`, `hybrid:<embedder>` (BM25 + dense with reciprocal rank fusion) |
| Rerankers | `lexical` (offline, features of the query and candidate together, weights fitted on the dev split), `ce:<model>` (cross-encoder), `llm:<model>` (listwise ranking through OpenRouter; falls back to the first-stage order if the model fails or returns nonsense) |

A pipeline is a short string: `hybrid:hashing>lexical` means "BM25 + hashing
embeddings fused with RRF, then the top 20 reranked by the lexical reranker".

## Quick start

```bash
git clone https://github.com/ARKAKDI/support-kb-rag.git
cd support-kb-rag
python -m pip install -r requirements-dev.txt

make test     # 17 tests, under a second
make eval     # score all offline pipelines on the test split

python -m kbrag search "customer's card was closed, where does the refund go?"
python -m kbrag ask "how long do refunds take?"            # prints the context the model would get
python -m kbrag ask "how long do refunds take?" --model openai/gpt-4o-mini   # needs OPENROUTER_API_KEY
```

With real models (`pip install sentence-transformers`):

```bash
make eval-st   # all-MiniLM-L6-v2 embeddings + ms-marco cross-encoder
python -m kbrag eval --pipelines "bm25,hybrid:api:text-embedding-3-small"   # needs EMBEDDINGS_API_KEY
```

`--min-recall5 0.9 --gate <pipeline>` makes `eval` exit with code 1 when that
pipeline scores lower, which is how CI blocks a change that breaks retrieval.

## Results on the test split

Offline pipelines only (`make eval`, full report in
[`reports/sample-test/report.md`](reports/sample-test/report.md)). The
reranker's weights and the choice of `hashing` for the default pipeline were
made on the dev split; the test split was scored once at the end.

| Pipeline | hit@1 | recall@3 | recall@5 | mrr@10 | ndcg@10 |
|---|---|---|---|---|---|
| `bm25` | 0.812 | 0.891 | 0.922 | 0.873 | 0.876 |
| `dense:hashing` | 0.594 | 0.797 | 0.906 | 0.734 | 0.782 |
| `dense:lsa` | 0.688 | 0.797 | 0.875 | 0.784 | 0.802 |
| `hybrid:lsa` | 0.750 | 0.875 | 0.922 | 0.833 | 0.843 |
| `hybrid:hashing` | 0.750 | 0.875 | **0.953** | 0.845 | 0.858 |
| `hybrid:hashing>lexical` | 0.812 | 0.875 | 0.922 | 0.874 | 0.874 |

What this says:

- **BM25 is a hard baseline on a help center.** Merchants use the same words as
  the articles ("409", "IBAN", "3DS"), and the offline embedders do not beat it alone.
- **Hybrid search finds more**: the best recall@5, at the cost of a worse first result.
- **Reranking wins the top spot back**: hit@1 and MRR go up from the hybrid
  results to BM25's level, but on 32 questions the two are a tie, not a win.
- **The remaining misses are vocabulary gaps**, e.g. "volume discount for big
  merchants" vs the section "Custom pricing". Counting words cannot close them;
  that is what `st:` / `api:` embeddings and the `ce:` / `llm:` rerankers are
  for. Those were not run for this README, so there are no numbers for them here.

The same comparison on your own help center is the useful part: swap in your
articles and questions, and the numbers tell you whether a paid embedding model
or a reranker is worth it before you put it in front of customers.

## Project layout

```
kbrag/
  corpus.py      Markdown articles -> section chunks with stable ids (article#section)
  text.py        tokenizer and small stemmer shared by every component
  bm25.py        Okapi BM25
  embeddings.py  hashing, LSA, sentence-transformers and API embedders
  retrieval.py   BM25, dense and hybrid (RRF) retrievers
  rerank.py      lexical, cross-encoder and LLM rerankers
  pipeline.py    builds a pipeline from a spec string
  evals.py       metrics and the eval loop
  tune.py        grid search for the reranker weights on the dev split
  report.py      report.md, summary.json, per_query.jsonl
  cli.py         search / eval / tune / ask
```

## Adding your own data

- Articles: Markdown files in `kb/`, one `# Title` and `## Section` headings. Each section becomes a chunk.
- Questions: one JSON object per line with `id`, `split` (`dev` or `test`),
  `query` and `relevant` (a list of section ids). Keep tuning on `dev` only.

## License

MIT
