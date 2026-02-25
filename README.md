## Serper Indexing Automation

`serper_indexing_report.py` reads URLs from a Google Sheet, checks whether each page appears in Google index using the `site:` operator through the Serper.dev Search API, and writes timestamped CSV + JSON reports into `reports/`.

### Setup

1. Get a Serper API key from [serper.dev](https://serper.dev/).
2. Export it:

```bash
export SERPER_API_KEY="your-key"
```

### Run full report

```bash
python serper_indexing_report.py
```

### Test first 3 URLs

```bash
python serper_indexing_report.py --limit 3
```

### Optional arguments

- `--sheet-url` override Google Sheet URL
- `--output-dir` choose report folder
- `--serper-api-key` pass key directly
