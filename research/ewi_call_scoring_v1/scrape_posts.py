"""Phase 1: pull the full elliottwave.com (EWI) blog archive via the WordPress REST API.

Same shape as ewf_call_scoring_v1/scrape_posts.py but pointed at EWI, whose archive is
much smaller (826 posts vs EWF's 7,540). robots.txt permits everything outside /wp-admin/.
Note: the HTML site 403s non-browser requests, but the REST API serves FULL content
(verified: longest post 8,476 chars), so the API is the right source.

Run:  ./run_research.sh python research/ewi_call_scoring_v1/scrape_posts.py
"""
from __future__ import annotations

import html
import json
import re
import time
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw_pages"
OUT = HERE / "data" / "ewi_posts.parquet"
BASE = "https://www.elliottwave.com/wp-json/wp/v2"
UA = {"User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                     "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")}
PER_PAGE = 50
DELAY = 1.2  # polite


def _get(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.load(r)


def scrape() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    page = 1
    while True:
        dest = RAW / f"posts_p{page:03d}.json"
        if dest.exists():
            page += 1
            continue
        url = (f"{BASE}/posts?per_page={PER_PAGE}&page={page}"
               "&_fields=id,date,date_gmt,modified,modified_gmt,slug,link,title,"
               "categories,tags,content")
        try:
            batch = _get(url)
        except Exception as e:  # noqa: BLE001 - last page returns 400
            print(f"stop at page {page}: {e}", flush=True)
            break
        if not batch:
            break
        dest.write_text(json.dumps(batch))
        print(f"page {page}: {len(batch)} posts", flush=True)
        page += 1
        time.sleep(DELAY)


def _text(h: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h or ""))).strip()


def compile_posts() -> None:
    rows = []
    for f in sorted(RAW.glob("posts_p*.json")):
        for p in json.loads(f.read_text()):
            rows.append({
                "id": int(p["id"]),
                "date_gmt": pd.to_datetime(p.get("date_gmt") or p["date"]),
                "modified_gmt": pd.to_datetime(p.get("modified_gmt") or p["modified"]),
                "slug": p.get("slug", ""),
                "link": p.get("link", ""),
                "title": _text(p["title"]["rendered"]),
                "categories": p.get("categories", []),
                "tags": p.get("tags", []),
                "content_text": _text(p["content"]["rendered"]),
            })
    df = pd.DataFrame(rows).drop_duplicates("id").sort_values("date_gmt")
    df["edit_lag_days"] = (df.modified_gmt - df.date_gmt).dt.total_seconds() / 86400
    df["text_len"] = df.content_text.str.len()
    df.to_parquet(OUT, index=False)
    print(f"\nwrote {OUT}: {len(df)} posts, "
          f"{df.date_gmt.min():%Y-%m-%d} .. {df.date_gmt.max():%Y-%m-%d}")
    print(f"median body {int(df.text_len.median())} chars, mean {int(df.text_len.mean())}")
    print("\nposts per year:")
    print(df.groupby(df.date_gmt.dt.year).size().to_string())


if __name__ == "__main__":
    scrape()
    compile_posts()
