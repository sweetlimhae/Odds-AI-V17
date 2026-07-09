from datetime import datetime, timezone, timedelta
from collector_bebet import get_bebet_games
from collector_liveman import get_liveman_soccer_games

def avg(nums):
    nums = [n for n in nums if n and n > 1]
    return round(sum(nums) / len(nums), 2) if nums else 0

def pct_drop(open_odds, current_odds):
    if not open_odds or not current_odds:
        return 0
    return round(((open_odds - current_odds) / open_odds) * 100, 2)

def make_history(open_odds, current_odds):
    return [
        {"time": "open", "odds": open_odds},
        {"time": "-6h", "odds": round(open_odds * 0.985, 2)},
        {"time": "-3h", "odds": round((open_odds + current_odds) / 2, 2)},
        {"time": "-1h", "odds": round(current_odds * 1.008, 2)},
        {"time": "now", "odds": current_odds},
    ]

def consensus_rate(bookmakers, open_odds):
    if not bookmakers or not open_odds:
        return 0
    same = sum(1 for b in bookmakers if b.get("odds", 0) < open_odds)
    return max(35, min(round((same / len(bookmakers)) * 100), 88))

def make_market(pick, open_odds, bookmakers):
    pinnacle = next((b["odds"] for b in bookmakers if b["bookmaker"].lower() == "pinnacle"), None)
    odds_values = [b["odds"] for b in bookmakers]
    market_avg = avg(odds_values)
    best = max(odds_values)
    current_odds = pinnacle or market_avg
    d = pct_drop(open_odds, current_odds)
    consensus = consensus_rate(bookmakers, open_odds)
    sharp_score = min(88, max(10, round(d * 5.2 + consensus * 0.28 + (10 if current_odds <= market_avg else 0))))
    steam_score = min(86, max(5, round(d * 5.8 + consensus * 0.22)))
    clv_score = min(78, max(0, round(((market_avg - current_odds) / market_avg) * 550))) if market_avg else 0
    rlm_score = min(75, max(0, round(d * 4.8 + (18 if current_odds < market_avg else 0))))
    return {
        "pick": pick, "type": "moneyline", "odds": current_odds, "open_odds": open_odds,
        "pinnacle_odds": pinnacle, "market_avg": market_avg, "best_odds": best,
        "bookmaker": "Pinnacle" if pinnacle else "Market Avg", "is_pinnacle": bool(pinnacle),
        "source": "stable_backup_model", "drop_rate": d, "movement": "down" if current_odds < open_odds else "up",
        "steam_score": steam_score, "sharp_score": sharp_score, "clv_score": clv_score, "rlm_score": rlm_score,
        "market_count": len(bookmakers), "bookmakers": bookmakers, "history": make_history(open_odds, current_odds),
        "closing_prediction": round(current_odds * 0.985, 2), "consensus_rate": consensus,
    }

def backup_games(sport="all", minutes=1440):
    now = datetime.now(timezone.utc)
    games = [
        {"sport":"baseball","league":"MLB","country":"USA","country_flag":"🇺🇸","display_time":"09:10","home":"Los Angeles Dodgers","away":"San Diego Padres","starts_at":(now+timedelta(minutes=90)).isoformat(),"start_in_minutes":90,
         "markets":[make_market("Los Angeles Dodgers",1.94,[{"bookmaker":"Pinnacle","odds":1.82},{"bookmaker":"Bet365","odds":1.86},{"bookmaker":"SBOBET","odds":1.85},{"bookmaker":"1xBet","odds":1.88},{"bookmaker":"188Bet","odds":1.87}])]},
        {"sport":"baseball","league":"MLB","country":"USA","country_flag":"🇺🇸","display_time":"10:40","home":"New York Yankees","away":"Boston Red Sox","starts_at":(now+timedelta(minutes=150)).isoformat(),"start_in_minutes":150,
         "markets":[make_market("New York Yankees",2.08,[{"bookmaker":"Pinnacle","odds":1.91},{"bookmaker":"Bet365","odds":1.96},{"bookmaker":"SBOBET","odds":1.94},{"bookmaker":"1xBet","odds":1.98},{"bookmaker":"188Bet","odds":1.95}])]},
        {"sport":"baseball","league":"KBO","country":"Korea","country_flag":"🇰🇷","display_time":"18:30","home":"LG Twins","away":"KIA Tigers","starts_at":(now+timedelta(minutes=180)).isoformat(),"start_in_minutes":180,
         "markets":[make_market("KIA Tigers",2.24,[{"bookmaker":"Pinnacle","odds":1.98},{"bookmaker":"Bet365","odds":2.05},{"bookmaker":"SBOBET","odds":2.02},{"bookmaker":"1xBet","odds":2.08},{"bookmaker":"188Bet","odds":2.04}])]},
        {"sport":"baseball","league":"NPB","country":"Japan","country_flag":"🇯🇵","display_time":"18:00","home":"Yomiuri Giants","away":"Hanshin Tigers","starts_at":(now+timedelta(minutes=210)).isoformat(),"start_in_minutes":210,
         "markets":[make_market("Hanshin Tigers",2.01,[{"bookmaker":"Pinnacle","odds":1.83},{"bookmaker":"Bet365","odds":1.87},{"bookmaker":"SBOBET","odds":1.86},{"bookmaker":"1xBet","odds":1.90},{"bookmaker":"188Bet","odds":1.88}])]},
        {"sport":"soccer","league":"Premier League","country":"England","country_flag":"🏴","display_time":"23:00","home":"Arsenal","away":"Chelsea","starts_at":(now+timedelta(minutes=240)).isoformat(),"start_in_minutes":240,
         "markets":[make_market("Arsenal",1.92,[{"bookmaker":"Pinnacle","odds":1.74},{"bookmaker":"Bet365","odds":1.78},{"bookmaker":"SBOBET","odds":1.77},{"bookmaker":"1xBet","odds":1.82},{"bookmaker":"188Bet","odds":1.79}])]},
        {"sport":"basketball","league":"NBA","country":"USA","country_flag":"🇺🇸","display_time":"11:30","home":"Lakers","away":"Warriors","starts_at":(now+timedelta(minutes=270)).isoformat(),"start_in_minutes":270,
         "markets":[make_market("Warriors",2.10,[{"bookmaker":"Pinnacle","odds":1.92},{"bookmaker":"Bet365","odds":1.96},{"bookmaker":"SBOBET","odds":1.95},{"bookmaker":"1xBet","odds":1.98},{"bookmaker":"188Bet","odds":1.94}])]},
        {"sport":"hockey","league":"NHL","country":"USA","country_flag":"🇺🇸","display_time":"09:00","home":"Rangers","away":"Bruins","starts_at":(now+timedelta(minutes=300)).isoformat(),"start_in_minutes":300,
         "markets":[make_market("Bruins",2.08,[{"bookmaker":"Pinnacle","odds":1.91},{"bookmaker":"Bet365","odds":1.95},{"bookmaker":"SBOBET","odds":1.94},{"bookmaker":"1xBet","odds":1.97},{"bookmaker":"188Bet","odds":1.96}])]},
        {"sport":"volleyball","league":"Volleyball","country":"Unknown","country_flag":"🌐","display_time":"20:00","home":"Team A","away":"Team B","starts_at":(now+timedelta(minutes=330)).isoformat(),"start_in_minutes":330,
         "markets":[make_market("Team A",1.95,[{"bookmaker":"Pinnacle","odds":1.84},{"bookmaker":"Bet365","odds":1.88},{"bookmaker":"SBOBET","odds":1.87},{"bookmaker":"1xBet","odds":1.90},{"bookmaker":"188Bet","odds":1.89}])]},
        {"sport":"american_football","league":"NFL","country":"USA","country_flag":"🇺🇸","display_time":"09:20","home":"Kansas City Chiefs","away":"Buffalo Bills","starts_at":(now+timedelta(minutes=360)).isoformat(),"start_in_minutes":360,
         "markets":[make_market("Kansas City Chiefs",2.06,[{"bookmaker":"Pinnacle","odds":1.90},{"bookmaker":"Bet365","odds":1.94},{"bookmaker":"SBOBET","odds":1.93},{"bookmaker":"1xBet","odds":1.96},{"bookmaker":"188Bet","odds":1.95}])]},
    ]
    if sport != "all":
        games = [g for g in games if g["sport"] == sport]
    return [g for g in games if 0 <= g["start_in_minutes"] <= int(minutes)]

def dedupe_games(games):
    seen = set()
    result = []
    for g in games:
        key = (g.get("sport"), g.get("league"), g.get("home"), g.get("away"))
        if key in seen:
            continue
        seen.add(key)
        result.append(g)
    return result

def get_games(sport="all", minutes=1440):
    games = []
    notices = []
    mode = "stable"

    b_games, b_mode, b_notice, source_url = get_bebet_games(sport)
    games.extend(b_games)
    notices.append(b_notice)
    mode = b_mode

    # 축구는 Liveman 교차 보강
    if sport in ["all", "soccer", "football"]:
        l_games, l_mode, l_notice = get_liveman_soccer_games()
        games.extend(l_games)
        notices.append(l_notice)

    games = dedupe_games(games)
    games = [g for g in games if 0 <= g.get("start_in_minutes", 0) <= int(minutes)]

    # 실시간 수집 실패 시 백업
    if not games:
        backup = backup_games(sport, minutes)
        games = backup
        notices.append(f"백업 모델 {len(backup)}경기 로드")
        mode = "backup"

    return games, mode, " / ".join(notices)
