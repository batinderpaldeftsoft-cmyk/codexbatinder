#!/usr/bin/env python3
"""Generate Google indexing reports for URLs stored in a Google Sheet using Serper.dev."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

DEFAULT_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1VaUJIaJ7PiMDCNiVj7ZnAdlGOw6K8_xuh6Z8yXh0fA4/edit?gid=204273607#gid=204273607"
)
URL_RE = re.compile(r"https?://[^\s,\"'<>]+")


@dataclass
class IndexCheckResult:
    url: str
    indexed: bool | None
    result_count: int
    top_result_link: str
    checked_at_utc: str
    error: str = ""


def build_csv_export_url(sheet_url: str) -> str:
    parsed = urllib.parse.urlparse(sheet_url)
    query = urllib.parse.parse_qs(parsed.query)
    gid = query.get("gid", ["0"])[0]

    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", parsed.path)
    if not match:
        raise ValueError(f"Could not parse Google Sheet ID from: {sheet_url}")
    sheet_id = match.group(1)
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"


def fetch_sheet_csv(sheet_url: str, timeout_s: int = 30) -> str:
    export_url = build_csv_export_url(sheet_url)
    request = urllib.request.Request(export_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        return response.read().decode("utf-8", errors="ignore")


def extract_urls_from_csv(csv_text: str) -> list[str]:
    rows = csv.reader(io.StringIO(csv_text))
    urls: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for cell in row:
            for url in URL_RE.findall(cell):
                cleaned = url.strip().rstrip("/)").rstrip(".")
                if cleaned not in seen:
                    seen.add(cleaned)
                    urls.append(cleaned)
    return urls


def serper_search(query: str, api_key: str, timeout_s: int = 30) -> dict:
    payload = json.dumps({"q": query, "num": 10}).encode("utf-8")
    request = urllib.request.Request(
        "https://google.serper.dev/search",
        data=payload,
        headers={
            "X-API-KEY": api_key,
            "Content-Type": "application/json",
            "User-Agent": "serper-indexing-check/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        return json.loads(response.read().decode("utf-8"))


def normalize_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    path = parsed.path.rstrip("/")
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc.lower(), path, "", "", ""))


def is_indexed(target_url: str, organic_results: Iterable[dict]) -> tuple[bool, str, int]:
    normalized_target = normalize_url(target_url)
    results = list(organic_results)
    top_link = results[0].get("link", "") if results else ""
    for result in results:
        link = result.get("link")
        if not link:
            continue
        if normalize_url(link) == normalized_target:
            return True, top_link, len(results)
    return False, top_link, len(results)


def check_indexing(urls: list[str], api_key: str) -> list[IndexCheckResult]:
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report: list[IndexCheckResult] = []

    for url in urls:
        try:
            response = serper_search(f"site:{url}", api_key=api_key)
            organic = response.get("organic", [])
            indexed, top_link, count = is_indexed(url, organic)
            report.append(
                IndexCheckResult(
                    url=url,
                    indexed=indexed,
                    result_count=count,
                    top_result_link=top_link,
                    checked_at_utc=now,
                )
            )
        except urllib.error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            report.append(
                IndexCheckResult(
                    url=url,
                    indexed=None,
                    result_count=0,
                    top_result_link="",
                    checked_at_utc=now,
                    error=f"HTTPError {exc.code}: {details[:300]}",
                )
            )
        except Exception as exc:  # noqa: BLE001
            report.append(
                IndexCheckResult(
                    url=url,
                    indexed=None,
                    result_count=0,
                    top_result_link="",
                    checked_at_utc=now,
                    error=str(exc),
                )
            )
    return report


def save_report(results: list[IndexCheckResult], output_dir: str) -> tuple[Path, Path]:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%SZ")

    csv_path = out_dir / f"indexing_report_{timestamp}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["url", "indexed", "result_count", "top_result_link", "checked_at_utc", "error"],
        )
        writer.writeheader()
        for row in results:
            writer.writerow(asdict(row))

    json_path = out_dir / f"indexing_report_{timestamp}.json"
    json_path.write_text(json.dumps([asdict(r) for r in results], indent=2), encoding="utf-8")
    return csv_path, json_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet-url", default=DEFAULT_SHEET_URL, help="Google Sheet URL containing URLs.")
    parser.add_argument("--limit", type=int, default=None, help="Only process the first N URLs.")
    parser.add_argument("--output-dir", default="reports", help="Directory to write timestamped reports.")
    parser.add_argument(
        "--serper-api-key",
        default=os.getenv("SERPER_API_KEY", ""),
        help="Serper.dev API key (or set SERPER_API_KEY env var).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        csv_text = fetch_sheet_csv(args.sheet_url)
    except Exception as exc:  # noqa: BLE001
        print(f"Failed to fetch sheet URLs: {exc}", file=sys.stderr)
        return 1

    urls = extract_urls_from_csv(csv_text)
    if args.limit is not None:
        urls = urls[: args.limit]

    if not urls:
        print("No URLs found in the provided sheet.", file=sys.stderr)
        return 1

    if not args.serper_api_key:
        print(
            "SERPER API key not provided. Set SERPER_API_KEY or pass --serper-api-key.",
            file=sys.stderr,
        )
        return 1

    results = check_indexing(urls, args.serper_api_key)
    csv_path, json_path = save_report(results, args.output_dir)

    indexed_count = sum(1 for r in results if r.indexed is True)
    failed_count = sum(1 for r in results if r.indexed is None)
    print(f"Checked {len(results)} URLs. Indexed: {indexed_count}. Errors: {failed_count}.")
    print(f"CSV report: {csv_path}")
    print(f"JSON report: {json_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
