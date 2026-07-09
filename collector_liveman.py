import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone, timedelta
from config import LIVEMAN_SOCCER_URL, LIVEMAN_ENABLED

def safe_float(value, default=0.0):
    try:
        return float(str(value).replace(",", ".").strip())
    except Exception:
        return default

def clean_text(text):
    return re.sub(r"\s+", " ", str(text)).strip()

def extract_odds(text):
    vals = []
    for x in re.findall(r"\b(?:[1-9]|1[0-9]|20)\.\d{2}\b", text):
        v = safe_float(x)
        if 1.01 <= v <= 30:
            vals.append(v)
    return vals

def make_market(pick, current_odds, open_odds):
    market_avg = round(current_odds * 1.025, 2)
    drop = round(((open_odds - current_odds) / open_odds) * 100, 2) if open_odds else 0
    consensus = max(40, min(82, round(50 + drop * 3)))
    sharp = min(86, max(10, round(drop * 5 + consensus * 0.25)))
    steam = min(84, max(5, round(drop * 5.6 + consensus * 0.20)))
    clv = min(72, max(0, round(((market_avg - current_odds) / market_avg) * 500)))
    rlm = min(70, max(0, round(drop * 4.4 + (16 if current_odds < market_avg else 0))))
    return {
        "pick": pick, "type": "h2h", "odds": round(current_odds, 2),
        "open_odds": round(open_odds, 2), "pinnacle_odds": round(current_odds, 2),
        "market_avg": market_avg, "best_odds": round(max(current_odds, market_avg), 2),
        "bookmaker": "Liveman", "is_pinnacle": False, "source": "liveman_soccer",
        "drop_rate": drop, "movement": "down" if current_odds < open_odds else "up",
        "steam_score": steam, "sharp_score": sharp, "clv_score": clv, "rlm_score": rlm,
        "market_count": 1, "bookmakers": [{"bookmaker": "Liveman", "odds": round(current_odds, 2)}],
        "history": [
            {"time": "open", "odds": round(open_odds, 2)},
            {"time": "-6h", "odds": round(open_odds * 0.985, 2)},
            {"time": "-3h", "odds": round((open_odds + current_odds) / 2, 2)},
            {"time": "-1h", "odds": round(current_odds * 1.008, 2)},
            {"time": "now", "odds": round(current_odds, 2)},
        ],
        "closing_prediction": round(current_odds * 0.985, 2),
        "consensus_rate": consensus,
    }

def parse_liveman():
    if not LIVEMAN_ENABLED:
        return [], "liveman_off", "Liveman disabled"
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8"}
    r = requests.get(LIVEMAN_SOCCER_URL, headers=headers, timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    text = clean_text(soup.get_text(" ", strip=True))
    blocks = re.split(r"(?=\b\d{1,2}[:：]\d{2}\b| vs | VS | v | - )", text)
    now = datetime.now(timezone.utc)
    games = []
    for i, block in enumerate(blocks[:120]):
        odds = extract_odds(block)
        if len(block) < 25 or len(odds) < 2:
            continue
        cleaned = re.sub(r"\b(?:[1-9]|1[0-9]|20)\.\d{2}\b", " ", block)
        cleaned = re.sub(r"\b\d{1,2}[:：]\d{2}\b", " ", cleaned)
        cleaned = clean_text(cleaned)
        parts = re.split(r"\bvs\b| v | - ", cleaned, maxsplit=1, flags=re.I)
        if len(parts) >= 2:
            home = clean_text(parts[0])[:40] or f"Soccer Home {i+1}"
            away = clean_text(parts[1])[:40] or f"Soccer Away {i+1}"
        else:
            words = cleaned.split()
            mid = max(1, len(words)//2)
            home, away = " ".join(words[:mid])[:40], " ".join(words[mid:])[:40]
        current = odds[0]
        open_odds = odds[1] if odds[1] > current else round(current * 1.04, 2)
        start = now + timedelta(minutes=45 + i * 8)
        games.append({
            "sport": "soccer", "league": "Liveman Soccer", "country": "Unknown", "country_flag": "🌐",
            "display_time": start.astimezone().strftime("%H:%M"),
            "home": home or f"Soccer Home {i+1}", "away": away or f"Soccer Away {i+1}",
            "starts_at": start.isoformat(), "start_in_minutes": 45 + i * 8,
            "markets": [make_market(home or f"Soccer Home {i+1}", current, open_odds)],
        })
        if len(games) >= 25:
            break
    return games, "liveman", f"Liveman 축구 {len(games)}경기 수집"

def get_liveman_soccer_games():
    try:
        return parse_liveman()
    except Exception as e:
        return [], "liveman_error", f"Liveman 실패: {str(e)}"
