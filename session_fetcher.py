import json
import re
import requests
from urllib.parse import urljoin

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

def fetch_with_session(url, timeout=18):
    s = requests.Session()
    s.headers.update(DEFAULT_HEADERS)
    # warm-up root
    try:
        root = re.match(r"^https?://[^/]+", url)
        if root:
            s.get(root.group(0), timeout=timeout)
    except Exception:
        pass
    r = s.get(url, headers={**DEFAULT_HEADERS, "Referer": url}, timeout=timeout)
    r.raise_for_status()
    return r.text, s

def extract_json_candidates(html):
    candidates = []

    # __NEXT_DATA__ or Nuxt state
    for pattern in [
        r'<script[^>]+id=["\\\']__NEXT_DATA__["\\\'][^>]*>(.*?)</script>',
        r'window\.__NUXT__\s*=\s*(\{.*?\});',
        r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\});',
        r'window\.__DATA__\s*=\s*(\{.*?\});',
    ]:
        for m in re.finditer(pattern, html, flags=re.S | re.I):
            raw = m.group(1).strip()
            try:
                candidates.append(json.loads(raw))
            except Exception:
                pass

    # generic JSON scripts
    for m in re.finditer(r'<script[^>]+type=["\\\']application/json["\\\'][^>]*>(.*?)</script>', html, flags=re.S | re.I):
        raw = m.group(1).strip()
        try:
            candidates.append(json.loads(raw))
        except Exception:
            pass

    return candidates

def flatten_json(obj):
    stack = [obj]
    while stack:
        item = stack.pop()
        yield item
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)

def discover_api_urls(html, base_url):
    urls = set()

    # common api references in scripts/html
    for m in re.finditer(r'["\\\']([^"\\\']*(?:api|matches|events|odds|fixtures)[^"\\\']*)["\\\']', html, flags=re.I):
        path = m.group(1)
        if not path or path.startswith("data:"):
            continue
        if path.startswith("http"):
            urls.add(path)
        elif path.startswith("/"):
            urls.add(urljoin(base_url, path))

    # keep reasonable count
    return list(urls)[:20]

def try_fetch_json_urls(session, urls, timeout=12):
    data = []
    for url in urls:
        try:
            r = session.get(url, headers={**DEFAULT_HEADERS, "Accept": "application/json,*/*"}, timeout=timeout)
            if r.status_code >= 400:
                continue
            ctype = r.headers.get("content-type", "")
            txt = r.text.strip()
            if "json" in ctype or txt.startswith("{") or txt.startswith("["):
                data.append((url, r.json()))
        except Exception:
            continue
    return data
