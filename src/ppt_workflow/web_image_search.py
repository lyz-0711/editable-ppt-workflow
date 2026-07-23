from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def search_web_images(query: str, output_dir: Path, topn: int = 12, download: bool = False) -> dict[str, Any]:
    query = repair_mojibake(query)
    output_dir.mkdir(parents=True, exist_ok=True)
    candidates = []
    seen = set()
    for expanded_query in expand_queries(query):
        html_text = fetch_bing_images(expanded_query)
        for candidate in parse_bing_image_candidates(html_text):
            image_url = candidate.get("image_url", "")
            if not image_url or image_url in seen:
                continue
            if not is_relevant(query, candidate):
                continue
            seen.add(image_url)
            candidate["expanded_query"] = expanded_query
            candidates.append(candidate)
            if len(candidates) >= topn:
                break
        if len(candidates) >= topn:
            break
    candidates = candidates[:topn]
    records = []
    for index, item in enumerate(candidates, 1):
        record = {
            "rank": index,
            "query": query,
            "expanded_query": item.get("expanded_query", query),
            "image_url": item.get("image_url"),
            "source_url": item.get("source_url"),
            "title": item.get("title"),
            "source": "bing_images",
            "license_caveat": "License not verified automatically; use official/attributable sources when submitting.",
            "usage_note": "Candidate only. Confirm relevance and rights before embedding.",
        }
        if download and record["image_url"]:
            downloaded = try_download(record["image_url"], output_dir / "downloads", index)
            record.update(downloaded)
        records.append(record)
    result = {"query": query, "topn": topn, "download": download, "results": records}
    safe = safe_name(query)
    (output_dir / f"web_image_candidates-{safe}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def fetch_bing_images(query: str) -> str:
    url = "https://www.bing.com/images/search?" + urllib.parse.urlencode({"q": query, "form": "HDRSC2", "first": "1"})
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8", errors="ignore")


def parse_bing_image_candidates(text: str) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    seen = set()
    for raw in re.findall(r'm="(\{.*?\})"', text):
        decoded = html.unescape(raw)
        image_url = find_jsonish_value(decoded, "murl")
        source_url = find_jsonish_value(decoded, "purl")
        title = find_jsonish_value(decoded, "t")
        if not image_url or image_url in seen:
            continue
        seen.add(image_url)
        candidates.append({"image_url": image_url, "source_url": source_url or "", "title": title or ""})
    if candidates:
        return candidates
    for match in re.findall(r'&quot;murl&quot;:&quot;(.*?)&quot;.*?&quot;purl&quot;:&quot;(.*?)&quot;', text):
        image_url, source_url = (html.unescape(value).replace("\\/", "/") for value in match)
        if image_url and image_url not in seen:
            seen.add(image_url)
            candidates.append({"image_url": image_url, "source_url": source_url, "title": ""})
    return candidates


def find_jsonish_value(text: str, key: str) -> str | None:
    match = re.search(rf'"{re.escape(key)}"\s*:\s*"(.*?)"', text)
    if not match:
        return None
    return html.unescape(match.group(1)).replace("\\/", "/")


def try_download(url: str, output_dir: Path, index: int) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".jpg"
    target = output_dir / f"candidate-{index:02d}{ext}"
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read(8 * 1024 * 1024)
        target.write_bytes(data)
        return {"downloaded_path": str(target), "downloaded_size": target.stat().st_size}
    except Exception as error:
        return {"download_error": f"{type(error).__name__}: {str(error)[:160]}"}


def safe_name(value: str) -> str:
    keep = []
    for char in value:
        if char.isalnum() or char in "-_":
            keep.append(char)
        else:
            keep.append("-")
    return "".join(keep).strip("-")[:80] or "query"


def expand_queries(query: str) -> list[str]:
    queries = [query]
    if any(word in query for word in ["八字", "五行", "命理", "国风", "中国风"]):
        queries.extend([
            "BaZi five elements chart Chinese astrology",
            "Chinese Wu Xing five elements diagram",
            "four pillars BaZi chart illustration",
            "五行 八字 命理 图解",
        ])
    if any(word in query for word in ["架构", "技术", "系统"]):
        queries.extend([
            "technology architecture diagram illustration",
            "system architecture abstract illustration",
        ])
    return list(dict.fromkeys(queries))


def is_relevant(original_query: str, candidate: dict[str, str]) -> bool:
    haystack = " ".join([candidate.get("image_url", ""), candidate.get("source_url", ""), candidate.get("title", "")]).lower()
    if any(bad in haystack for bad in ["inventory", "forecast", "retail", "stockout", "mahjong", "solitaire"]):
        return False
    if any(word in original_query for word in ["八字", "五行", "命理"]):
        good = ["bazi", "ba-zi", "four-pillar", "fourpillar", "wuxing", "wu-xing", "five-elements", "astrology", "feng", "五行", "八字", "命理"]
        return any(word in haystack for word in good)
    if any(word in original_query for word in ["中国风", "国风"]):
        good = ["chinese", "china", "oriental", "国风", "中国", "traditional"]
        return any(word in haystack for word in good)
    return True


def repair_mojibake(value: str) -> str:
    if any(marker in value for marker in ["å", "æ", "ç", "è", "é", "ä"]):
        try:
            repaired = value.encode("latin1").decode("utf-8")
            if repaired.count("�") < value.count("�") and repaired != value:
                return repaired
        except Exception:
            return value
    return value
