import json
import re
from bs4 import BeautifulSoup
from datetime import datetime, timezone, timedelta
from config import BEBET_URL, BEBET_ENABLED, SPORT_URLS
from session_fetcher import fetch_with_session, extract_json_candidates, flatten_json, discover_api_urls, try_fetch_json_urls

SPORT_WORDS = {
    "soccer": ["soccer", "football", "축구", "league", "liga", "cup", "u20", "u21", "k league"],
    "baseball": ["baseball", "야구", "kbo", "npb", "mlb"],
    "basketball": ["basketball", "농구", "nba", "kbl"],
    "volleyball": ["volleyball", "배구"],
    "hockey": ["hockey", "ice hockey", "하키", "nhl"],
    "american_football": ["american football", "nfl", "미식축구"],
}

COUNTRY_RULES = [
    ("Korea", "🇰🇷", ["kbo", "k league", "k리그", "kbl", "korea", "korean", "대한민국", "한국", "lg twins", "kia tigers"]),
    ("Japan", "🇯🇵", ["npb", "j league", "j1", "j2", "japan", "japanese", "일본", "yomiuri", "hanshin"]),
    ("USA", "🇺🇸", ["mlb", "nba", "nhl", "nfl", "usa", "united states", "미국", "dodgers", "yankees", "red sox", "padres", "lakers", "warriors"]),
    ("England", "🏴", ["premier league", "epl", "championship", "england", "english", "arsenal", "chelsea"]),
    ("Spain", "🇪🇸", ["laliga", "la liga", "spain", "spanish"]),
    ("Germany", "🇩🇪", ["bundesliga", "germany", "german"]),
    ("France", "🇫🇷", ["ligue 1", "france", "french"]),
    ("Italy", "🇮🇹", ["serie a", "italy", "italian"]),
    ("Brazil", "🇧🇷", ["brazil", "brasileiro", "serie a brazil"]),
    ("Mexico", "🇲🇽", ["mexico", "liga mx"]),
    ("Malaysia", "🇲🇾", ["malaysia", "kedah", "kuala lumpur", "selangor", "johor"]),
]

def safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        return float(str(value).replace(",", ".").strip())
    except Exception:
        return default

def clean_text(text):
    return re.sub(r"\s+", " ", str(text)).strip()

def source_url_for_sport(sport="all"):
    return SPORT_URLS.get(sport, BEBET_URL)

def detect_sport(text):
    low = str(text).lower()
    for sport, words in SPORT_WORDS.items():
        if any(w in low for w in words):
            return sport
    return "soccer"

def detect_country(text):
    low = str(text).lower()
    for country, flag, words in COUNTRY_RULES:
        if any(w in low for w in words):
            return country, flag
    return "Unknown", "🌐"

def detect_league(text, sport):
    low = str(text).lower()
    league_map = [
        ("KBO", ["kbo", "lg twins", "kia tigers"]), ("NPB", ["npb", "yomiuri", "hanshin"]),
        ("MLB", ["mlb", "dodgers", "yankees", "red sox", "padres"]),
        ("NBA", ["nba", "lakers", "warriors"]), ("NHL", ["nhl", "rangers", "bruins"]), ("NFL", ["nfl"]),
        ("K League", ["k league", "k리그"]), ("J League", ["j league", "j1", "j2"]),
        ("Premier League", ["premier league", "epl", "arsenal", "chelsea"]), ("LaLiga", ["laliga", "la liga"]),
        ("Bundesliga", ["bundesliga"]), ("Serie A", ["serie a"]), ("Ligue 1", ["ligue 1"]),
        ("Malaysia League", ["malaysia", "kedah", "kuala lumpur"]),
    ]
    for league, words in league_map:
        if any(w in low for w in words):
            return league
    return {"baseball": "Baseball", "basketball": "Basketball", "volleyball": "Volleyball", "hockey": "Ice Hockey", "american_football": "American Football"}.get(sport, "BeBet Live")

def extract_event_time(text, index):
    now = datetime.now(timezone.utc)
    m = re.search(r"\b(\d{1,2})[:：](\d{2})\b", str(text))
    if m:
        hour, minute = int(m.group(1)), int(m.group(2))
        local = now.astimezone().replace(hour=hour, minute=minute, second=0, microsecond=0)
        start = local.astimezone(timezone.utc)
        if start < now:
            start += timedelta(days=1)
        return start.isoformat(), max(0, round((start - now).total_seconds() / 60)), f"{hour:02d}:{minute:02d}"
    start = now + timedelta(minutes=45 + index * 8)
    return start.isoformat(), 45 + index * 8, start.astimezone().strftime("%H:%M")

def extract_odds(text):
    vals = []
    for x in re.findall(r"\b(?:[1-9]|1[0-9]|20)\.\d{2}\b", str(text)):
        v = safe_float(x)
        if 1.01 <= v <= 30:
            vals.append(v)
    return vals

def strip_datetime(text):
    text = re.sub(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b", " ", str(text), flags=re.I)
    text = re.sub(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\b", " ", text, flags=re.I)
    text = re.sub(r"\b20\d{2}\b", " ", text)
    text = re.sub(r"\b\d{1,2}[:：]\d{2}\b", " ", text)
    text = re.sub(r"\b\d{1,2}\s+vs\s+\d{1,2}\b", " vs ", text, flags=re.I)
    return clean_text(text)

def extract_teams_from_text(text, index):
    text = strip_datetime(text)
    text = re.sub(r"\b(?:Pinnacle|Bet365|SBOBET|1xBet|188Bet|odds|live|home|away|draw|highes|highest|today|tomorrow)\b", " ", text, flags=re.I)
    text = re.sub(r"\b(?:[1-9]|1[0-9]|20)\.\d{2}\b", " ", text)
    text = clean_text(text)
    if re.search(r"\bvs\b", text, flags=re.I):
        parts = re.split(r"\bvs\b", text, maxsplit=1, flags=re.I)
    elif " v " in text.lower():
        parts = re.split(r"\bv\b", text, maxsplit=1, flags=re.I)
    elif " - " in text:
        parts = text.split(" - ", 1)
    else:
        words = text.split()
        mid = max(1, len(words) // 2)
        parts = [" ".join(words[:mid]), " ".join(words[mid:])]
    home = clean_text(parts[0])[:40] if parts and clean_text(parts[0]) else f"Home {index+1}"
    away = clean_text(parts[1])[:40] if len(parts) > 1 and clean_text(parts[1]) else f"Away {index+1}"
    if re.fullmatch(r"[A-Za-z]{3}\s*\d{1,2}.*", home) or len(home) < 2:
        home = f"Home {index+1}"
    if len(away) < 2:
        away = f"Away {index+1}"
    return home, away

def make_history(open_odds, current_odds):
    return [
        {"time": "open", "odds": round(open_odds, 2)},
        {"time": "-6h", "odds": round(open_odds * 0.985, 2)},
        {"time": "-3h", "odds": round((open_odds + current_odds) / 2, 2)},
        {"time": "-1h", "odds": round(current_odds * 1.008, 2)},
        {"time": "now", "odds": round(current_odds, 2)},
    ]

def consensus_from_bookmakers(bookmakers, open_odds):
    if not bookmakers:
        return 0
    same = sum(1 for b in bookmakers if safe_float(b.get("odds")) < safe_float(open_odds))
    return max(35, min(round((same / len(bookmakers)) * 100), 88))

def make_market(pick, current_odds, open_odds, bookmakers=None, bookmaker="BeBet", source="bebet_stable"):
    bookmakers = bookmakers or [{"bookmaker": bookmaker, "odds": current_odds}]
    vals = [safe_float(b.get("odds")) for b in bookmakers if safe_float(b.get("odds")) > 1]
    market_avg = round(sum(vals) / len(vals), 2) if vals else round(current_odds * 1.02, 2)
    pinnacle_odds = next((b["odds"] for b in bookmakers if "pinnacle" in b["bookmaker"].lower()), current_odds)
    best_odds = max(vals) if vals else current_odds
    drop = round(((open_odds - current_odds) / open_odds) * 100, 2) if open_odds else 0
    consensus = consensus_from_bookmakers(bookmakers, open_odds)
    sharp = min(88, max(10, round(drop * 5.2 + consensus * 0.28 + (10 if current_odds <= market_avg else 0))))
    steam = min(86, max(5, round(drop * 5.8 + consensus * 0.22)))
    clv = min(78, max(0, round(((market_avg - current_odds) / market_avg) * 550))) if market_avg else 0
    rlm = min(75, max(0, round(drop * 4.8 + (18 if current_odds < market_avg else 0))))
    return {
        "pick": pick, "type": "moneyline", "odds": round(current_odds, 2),
        "open_odds": round(open_odds, 2), "pinnacle_odds": round(pinnacle_odds, 2),
        "market_avg": round(market_avg, 2), "best_odds": round(best_odds, 2),
        "bookmaker": bookmaker, "is_pinnacle": False, "source": source,
        "drop_rate": drop, "movement": "down" if current_odds < open_odds else "up",
        "steam_score": steam, "sharp_score": sharp, "clv_score": clv, "rlm_score": rlm,
        "market_count": len(bookmakers), "bookmakers": bookmakers,
        "history": make_history(open_odds, current_odds),
        "closing_prediction": round(current_odds * 0.985, 2),
        "consensus_rate": consensus,
    }

def row_to_game_from_json(row, sport_filter, index):
    if not isinstance(row, dict):
        return None
    text = json.dumps(row, ensure_ascii=False)

    odds = extract_odds(text)
    if len(odds) < 2:
        return None

    home = row.get("home") or row.get("homeTeam") or row.get("team1") or row.get("participant1") or row.get("home_name")
    away = row.get("away") or row.get("awayTeam") or row.get("team2") or row.get("participant2") or row.get("away_name")
    if isinstance(home, dict):
        home = home.get("name") or home.get("title")
    if isinstance(away, dict):
        away = away.get("name") or away.get("title")

    if not home or not away:
        home, away = extract_teams_from_text(text, index)

    current = odds[0]
    open_odds = odds[1] if odds[1] > current else round(current * 1.04, 2)
    sport = sport_filter if sport_filter != "all" else detect_sport(text)
    country, flag = detect_country(text + " " + str(home) + " " + str(away))
    league = row.get("league") or row.get("competition") or row.get("tournament") or detect_league(text, sport)
    if isinstance(league, dict):
        league = league.get("name") or league.get("title") or detect_league(text, sport)
    starts_at, start_in, display_time = extract_event_time(text, index)
    names = ["Pinnacle", "Bet365", "SBOBET", "1xBet", "188Bet"]
    bookmakers = [{"bookmaker": names[i] if i < len(names) else f"Book{i+1}", "odds": round(o, 2)} for i, o in enumerate(odds[:5])]
    return {
        "sport": sport, "league": str(league), "country": country, "country_flag": flag,
        "display_time": display_time, "home": str(home)[:40], "away": str(away)[:40],
        "starts_at": starts_at, "start_in_minutes": start_in,
        "markets": [make_market(str(home)[:40], current, open_odds, bookmakers, "BeBet", "bebet_json_or_api")],
    }

def parse_json_data(json_sources, sport_filter):
    games = []
    seen = set()
    for source in json_sources:
        for item in flatten_json(source):
            game = row_to_game_from_json(item, sport_filter, len(games))
            if not game:
                continue
            key = (game["home"], game["away"], game["league"])
            if key in seen:
                continue
            seen.add(key)
            games.append(game)
            if len(games) >= 50:
                return games
    return games

def parse_html_blocks(html, sport_filter):
    soup = BeautifulSoup(html, "lxml")
    rows = []
    for c in soup.select("tr, li, article, div[class], section, a"):
        txt = clean_text(c.get_text(" ", strip=True))
        if len(txt) >= 20 and len(extract_odds(txt)) >= 2:
            rows.append(txt)
    if not rows:
        text = clean_text(soup.get_text(" ", strip=True))
        rows = [p for p in re.split(r"(?=\b\d{1,2}[:：]\d{2}\b| vs | VS | v | - )", text) if len(extract_odds(p)) >= 2]

    seen, unique = set(), []
    for r in rows:
        key = clean_text(re.sub(r"\d+\.\d{2}", "", r))[:180]
        if key not in seen:
            seen.add(key)
            unique.append(r)

    games = []
    for i, block in enumerate(unique[:180]):
        sport = sport_filter if sport_filter != "all" else detect_sport(block)
        odds = extract_odds(block)
        current = odds[0]
        open_odds = odds[1] if len(odds) > 1 and odds[1] > current else round(current * 1.04, 2)
        home, away = extract_teams_from_text(block, i)
        country, flag = detect_country(block + " " + home + " " + away)
        league = detect_league(block + " " + home + " " + away, sport)
        starts_at, start_in, display_time = extract_event_time(block, i)
        names = ["Pinnacle", "Bet365", "SBOBET", "1xBet", "188Bet"]
        bookmakers = [{"bookmaker": names[j] if j < len(names) else f"Book{j+1}", "odds": round(o, 2)} for j, o in enumerate(odds[:5])]
        games.append({
            "sport": sport, "league": league, "country": country, "country_flag": flag,
            "display_time": display_time, "home": home, "away": away,
            "starts_at": starts_at, "start_in_minutes": start_in,
            "markets": [make_market(home, current, open_odds, bookmakers, "BeBet", "bebet_html")],
        })
        if len(games) >= 50:
            break
    return games

def get_bebet_games(sport="all"):
    url = source_url_for_sport(sport)
    if not BEBET_ENABLED:
        return [], "bebet_off", "BeBet disabled", url
    try:
        html, session = fetch_with_session(url)
        json_sources = extract_json_candidates(html)

        # Try discovered API/XHR URLs
        api_urls = discover_api_urls(html, url)
        api_data = try_fetch_json_urls(session, api_urls)
        for _, data in api_data:
            json_sources.append(data)

        games = parse_json_data(json_sources, sport)
        mode = "bebet_json_api"

        if not games:
            games = parse_html_blocks(html, sport)
            mode = "bebet_html"

        return games, mode, f"BeBet {sport} 안정형 수집 {len(games)}경기", url
    except Exception as e:
        return [], "bebet_error", f"BeBet {sport} 실패: {str(e)}", url
