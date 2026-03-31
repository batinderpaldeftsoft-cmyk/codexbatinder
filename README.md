## AI Visibility Benchmark Tool

`ai_visibility_benchmark.py` benchmarks how visible a brand/domain is across:

- ChatGPT (via OpenAI Responses API)
- Google AI Overview (estimated via Serper Google modules)
- Gemini (via Gemini API)
- Google AI Mode (estimated via Serper proxy because no public direct API)

It returns:

- per-engine rank/visibility for your domain
- competitor mentions
- a combined performance score
- actionable SEO/AEO suggestions

> Accuracy note: no AI visibility tool can guarantee 90-95% absolute accuracy today because outputs are dynamic, personalized, and probabilistic. This tool is designed for **directional benchmarking** with consistent prompts and weekly tracking.

---

## Required APIs

To run all engines, configure:

1. **Serper.dev API key** (`SERPER_API_KEY`) for AI Overview + AI Mode proxy
2. **OpenAI API key** (`OPENAI_API_KEY`) for ChatGPT surface
3. **Gemini API key** (`GEMINI_API_KEY`) for Gemini surface

Set env vars:

```bash
export SERPER_API_KEY="your-serper-key"
export OPENAI_API_KEY="your-openai-key"
export GEMINI_API_KEY="your-gemini-key"
```

---

## Run

```bash
python ai_visibility_benchmark.py \
  --domain yoursite.com \
  --query "best divorce lawyer miami" \
  --competitors "competitor1.com,competitor2.com"
```

Optional flags:

- `--engines "chatgpt,ai_overview,gemini,ai_mode"`
- `--output reports/ai_visibility_report.json`
- `--serper-api-key ...`
- `--openai-api-key ...`
- `--gemini-api-key ...`

---

## Output

The script writes JSON output to `reports/ai_visibility_report.json` (or your custom path) with:

- `score_percent`
- `average_rank`
- `results[]` by engine
- `suggestions[]`
- `errors[]`

---

## Existing tool kept intact

`serper_indexing_report.py` is still available for index coverage checks from Google Sheets.
