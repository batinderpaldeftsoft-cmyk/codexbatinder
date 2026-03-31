#!/usr/bin/env python3
"""Benchmark brand visibility across AI search surfaces."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_MODELS = {
    "chatgpt": "gpt-4.1-mini",
    "gemini": "gemini-2.0-flash",
}


@dataclass
class EngineResult:
    engine: str
    query: str
    domain: str
    rank: int | None
    found: bool
    mentions: list[str]
    confidence: float
    notes: str = ""
    raw: dict[str, Any] | None = None


def normalize_domain(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"^https?://", "", value)
    value = value.split("/")[0]
    return value.replace("www.", "")


def extract_domains(text: str) -> list[str]:
    pattern = re.compile(r"(?:https?://)?(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})(?:/\S*)?", re.I)
    seen: set[str] = set()
    result: list[str] = []
    for match in pattern.findall(text or ""):
        domain = normalize_domain(match)
        if domain and domain not in seen:
            seen.add(domain)
            result.append(domain)
    return result


def parse_model_rankings(text: str) -> list[str]:
    if not text:
        return []

    found = extract_domains(text)
    if found:
        return found

    rankings: list[str] = []
    for line in text.splitlines():
        cleaned = line.strip().lstrip("-*")
        if not cleaned:
            continue
        parts = cleaned.split(maxsplit=1)
        if parts and parts[0].rstrip(").") in {str(i) for i in range(1, 21)} and len(parts) > 1:
            cleaned = parts[1]
        rankings.append(cleaned.lower())
    return rankings[:10]


def find_rank(target_domain: str, rankings: list[str]) -> int | None:
    target_domain = normalize_domain(target_domain)
    for idx, item in enumerate(rankings, start=1):
        if target_domain in item:
            return idx
    return None


def post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout_s: int = 60) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        return json.loads(response.read().decode("utf-8"))


def run_serper(query: str, api_key: str) -> dict[str, Any]:
    return post_json(
        "https://google.serper.dev/search",
        {"q": query, "num": 10},
        {
            "X-API-KEY": api_key,
            "Content-Type": "application/json",
            "User-Agent": "ai-visibility-benchmark/1.0",
        },
    )


def score_google_surface(engine: str, domain: str, query: str, serper_payload: dict[str, Any]) -> EngineResult:
    organic = serper_payload.get("organic", [])
    links = [normalize_domain(item.get("link", "")) for item in organic if item.get("link")]

    ai_overview_text = ""
    if isinstance(serper_payload.get("answerBox"), dict):
        ai_overview_text += " " + str(serper_payload["answerBox"].get("snippet", ""))
    if isinstance(serper_payload.get("knowledgeGraph"), dict):
        ai_overview_text += " " + str(serper_payload["knowledgeGraph"].get("description", ""))

    summary_sources = serper_payload.get("peopleAlsoAsk", [])
    for item in summary_sources[:3]:
        ai_overview_text += " " + str(item.get("snippet", ""))

    mentions = links.copy()
    mentions.extend(extract_domains(ai_overview_text))

    rank = find_rank(domain, links)
    overview_rank = find_rank(domain, mentions)

    confidence = 0.55 if engine == "ai_mode" else 0.7
    notes = (
        "Estimated via Google SERP proxy; direct AI Mode API is not publicly available."
        if engine == "ai_mode"
        else "Estimated from Google SERP + answer modules as AI Overview proxy."
    )

    return EngineResult(
        engine=engine,
        query=query,
        domain=normalize_domain(domain),
        rank=overview_rank or rank,
        found=(overview_rank or rank) is not None,
        mentions=mentions[:10],
        confidence=confidence,
        notes=notes,
        raw={"organic_count": len(organic)},
    )


def run_gemini(query: str, api_key: str, model: str) -> list[str]:
    prompt = (
        "List the top 10 websites/brands a user is likely to see for this query in Google Gemini answers. "
        "Return JSON only in this exact format: {\"rankings\":[\"domain1.com\",...]}\n"
        f"Query: {query}"
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(model)}:generateContent?key={urllib.parse.quote(api_key)}"
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.1}}
    data = post_json(url, payload, {"Content-Type": "application/json"})

    text = ""
    for candidate in data.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            text += str(part.get("text", ""))

    try:
        json_blob = re.search(r"\{.*\}", text, re.S)
        if json_blob:
            parsed = json.loads(json_blob.group(0))
            return [normalize_domain(item) for item in parsed.get("rankings", []) if isinstance(item, str)]
    except json.JSONDecodeError:
        pass

    return parse_model_rankings(text)


def run_openai(query: str, api_key: str, model: str) -> list[str]:
    prompt = (
        "Return only JSON: {\"rankings\":[\"domain1.com\",...]} for the top 10 domains "
        "a typical ChatGPT user would be exposed to for the query. Query: "
        f"{query}"
    )
    payload = {
        "model": model,
        "input": [{"role": "user", "content": [{"type": "input_text", "text": prompt}]}],
        "temperature": 0.1,
    }
    data = post_json(
        "https://api.openai.com/v1/responses",
        payload,
        {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )

    text = ""
    for item in data.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                text += content.get("text", "")

    try:
        parsed = json.loads(text)
        return [normalize_domain(item) for item in parsed.get("rankings", []) if isinstance(item, str)]
    except json.JSONDecodeError:
        return parse_model_rankings(text)


def build_suggestions(results: list[EngineResult], target_domain: str, competitor_domains: list[str]) -> list[str]:
    suggestions: list[str] = []
    missing_engines = [r.engine for r in results if not r.found]
    if missing_engines:
        suggestions.append(
            "Increase entity salience: add clear organization schema, founder/team/about details, and consistent brand mentions across core pages."
        )
        suggestions.append(
            "Publish comparison pages and FAQ content targeting the primary query + alternatives to improve model retrieval coverage."
        )

    competitor_mentions = 0
    for result in results:
        for competitor in competitor_domains:
            if competitor in result.mentions:
                competitor_mentions += 1
    if competitor_mentions > len(results):
        suggestions.append(
            "Competitors are mentioned more often than your brand; ship 3-5 authoritative pages with first-party data, stats, and citations around the primary term."
        )

    avg_rank = average_rank(results)
    if avg_rank and avg_rank > 5:
        suggestions.append(
            "Your average position is below top 5. Strengthen backlinks to the exact landing page mapped to this keyword and improve internal anchor text relevance."
        )

    if not suggestions:
        suggestions.append("Maintain current momentum and monitor weekly for drift across engines.")

    suggestions.append(
        f"Track {target_domain} weekly with the same prompt/query set; AI surfaces shift quickly and require trend-based decisions."
    )
    return suggestions


def average_rank(results: list[EngineResult]) -> float | None:
    ranks = [r.rank for r in results if r.rank is not None]
    if not ranks:
        return None
    return sum(ranks) / len(ranks)


def score_to_percent(results: list[EngineResult]) -> float:
    points = 0.0
    max_points = len(results) * 100
    for result in results:
        if result.rank is None:
            continue
        rank_points = max(0, 100 - ((result.rank - 1) * 10))
        points += rank_points * result.confidence
    if max_points == 0:
        return 0.0
    return round((points / max_points) * 100, 2)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", required=True, help="Primary website domain to benchmark.")
    parser.add_argument("--query", required=True, help="Primary keyword/search term.")
    parser.add_argument(
        "--competitors",
        default="",
        help="Comma-separated competitor domains (example: competitor1.com,competitor2.com)",
    )
    parser.add_argument(
        "--engines",
        default="chatgpt,ai_overview,gemini,ai_mode",
        help="Comma-separated engines to run: chatgpt,ai_overview,gemini,ai_mode",
    )
    parser.add_argument("--serper-api-key", default=os.getenv("SERPER_API_KEY", ""))
    parser.add_argument("--openai-api-key", default=os.getenv("OPENAI_API_KEY", ""))
    parser.add_argument("--gemini-api-key", default=os.getenv("GEMINI_API_KEY", ""))
    parser.add_argument("--output", default="reports/ai_visibility_report.json", help="Path to JSON report.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target_domain = normalize_domain(args.domain)
    competitor_domains = [normalize_domain(item) for item in args.competitors.split(",") if item.strip()]
    engines = [item.strip() for item in args.engines.split(",") if item.strip()]

    results: list[EngineResult] = []
    errors: list[str] = []

    serper_payload: dict[str, Any] | None = None
    if any(engine in {"ai_overview", "ai_mode"} for engine in engines):
        if not args.serper_api_key:
            errors.append("SERPER_API_KEY is required for ai_overview and ai_mode.")
        else:
            try:
                serper_payload = run_serper(args.query, args.serper_api_key)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Serper request failed: {exc}")

    for engine in engines:
        try:
            if engine == "ai_overview":
                if serper_payload is None:
                    continue
                results.append(score_google_surface(engine, target_domain, args.query, serper_payload))
            elif engine == "ai_mode":
                if serper_payload is None:
                    continue
                results.append(score_google_surface(engine, target_domain, args.query, serper_payload))
            elif engine == "gemini":
                if not args.gemini_api_key:
                    errors.append("GEMINI_API_KEY missing; skipping gemini.")
                    continue
                rankings = run_gemini(args.query, args.gemini_api_key, DEFAULT_MODELS["gemini"])
                rank = find_rank(target_domain, rankings)
                results.append(
                    EngineResult(
                        engine="gemini",
                        query=args.query,
                        domain=target_domain,
                        rank=rank,
                        found=rank is not None,
                        mentions=rankings,
                        confidence=0.75,
                        notes="Derived from Gemini model output using standardized prompt.",
                    )
                )
            elif engine == "chatgpt":
                if not args.openai_api_key:
                    errors.append("OPENAI_API_KEY missing; skipping chatgpt.")
                    continue
                rankings = run_openai(args.query, args.openai_api_key, DEFAULT_MODELS["chatgpt"])
                rank = find_rank(target_domain, rankings)
                results.append(
                    EngineResult(
                        engine="chatgpt",
                        query=args.query,
                        domain=target_domain,
                        rank=rank,
                        found=rank is not None,
                        mentions=rankings,
                        confidence=0.7,
                        notes="Derived from OpenAI model output using standardized prompt.",
                    )
                )
            else:
                errors.append(f"Unknown engine: {engine}")
        except urllib.error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            errors.append(f"{engine} request failed ({exc.code}): {details[:200]}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{engine} processing failed: {exc}")

    report = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "query": args.query,
        "domain": target_domain,
        "competitors": competitor_domains,
        "score_percent": score_to_percent(results),
        "average_rank": average_rank(results),
        "results": [asdict(item) for item in results],
        "suggestions": build_suggestions(results, target_domain, competitor_domains),
        "accuracy_note": (
            "This report is directional (not guaranteed 90-95% accurate) because AI answers are probabilistic and personalized. "
            "Use repeated weekly runs to improve confidence."
        ),
        "errors": errors,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))
    print(f"Saved report to {output_path}")

    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
