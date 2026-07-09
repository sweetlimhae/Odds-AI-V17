from itertools import combinations
import math
from utils import safe_float
from ai import analyze_market

def flatten_picks(games):
    picks = []
    for game in games or []:
        for market in game.get("markets", []):
            if safe_float(market.get("odds")) > 1:
                picks.append(analyze_market(game, market))
    return sorted(
        picks,
        key=lambda p: (p["decision"] == "BET", p["confidence"], p["sharp_score"], p["ev"]),
        reverse=True
    )

def unique_by_game_and_team(picks):
    seen_games = set()
    used_teams = set()
    result = []
    for p in picks:
        game = p.get("game")
        home = str(p.get("home", "")).lower()
        away = str(p.get("away", "")).lower()
        pick = str(p.get("pick", "")).lower()
        if game in seen_games:
            continue
        # same team overlap minimize
        team_key = pick or home
        if team_key in used_teams:
            continue
        seen_games.add(game)
        used_teams.add(team_key)
        result.append(p)
    return result

def hit_rate_from_picks(picks):
    if not picks:
        return 0
    probs = [safe_float(p.get("ai_probability")) / 100 for p in picks]
    return round(math.prod(probs) * 100, 1)

def combo_item(name, picks, profile, index):
    if not picks:
        return None
    total_odds = math.prod([safe_float(p["odds"], 1) for p in picks])
    size = len(picks)
    hit_rate = hit_rate_from_picks(picks)
    if profile == "safe":
        stake = "시드 2~3%"
        memo = "안전형: 적중률 우선. 무리하지 않는 2폴더."
    elif profile == "normal":
        stake = "시드 1~2%"
        memo = "평균형: 적중률과 배당 균형."
    else:
        stake = "시드 0.5~1%"
        memo = "도전형: 배당 기대값 우선. 변동성 큼."
    return {
        "type": f"{name} {index}",
        "profile": profile,
        "folder_size": size,
        "total_odds": round(total_odds, 2),
        "estimated_hit_rate": hit_rate,
        "stake_guide": stake,
        "profile_memo": memo,
        "avg_score": round(sum(p["score"] for p in picks) / size, 1),
        "avg_confidence": round(sum(p["confidence"] for p in picks) / size, 1),
        "avg_ev": round(sum(p["ev"] for p in picks) / size, 2),
        "avg_kelly": round(sum(p["kelly"] for p in picks) / size, 2),
        "avg_edge": round(sum(p["ai_edge"] for p in picks) / size, 2),
        "picks": picks,
    }

def pick_pair_combos(pool, profile, count=2):
    pool = unique_by_game_and_team(pool)
    if len(pool) < 2:
        return []

    pairs = []
    for combo in combinations(pool[:16], 2):
        item = combo_item(
            "안전형" if profile == "safe" else "평균형" if profile == "normal" else "도전형",
            list(combo),
            profile,
            1
        )
        if profile == "safe":
            rank = (item["estimated_hit_rate"], item["avg_confidence"], -item["total_odds"])
        elif profile == "normal":
            distance = abs(item["total_odds"] - 3.8)
            rank = (item["avg_confidence"], item["estimated_hit_rate"], -distance)
        else:
            rank = (item["avg_edge"], item["avg_ev"], item["total_odds"], item["avg_confidence"])
        pairs.append((rank, item))

    pairs.sort(key=lambda x: x[0], reverse=True)

    selected = []
    used_game_sets = []
    for _, item in pairs:
        games = {p["game"] for p in item["picks"]}
        # avoid exact same pair
        if any(games == old for old in used_game_sets):
            continue
        used_game_sets.append(games)
        item["type"] = item["type"].rsplit(" ", 1)[0] + f" {len(selected)+1}"
        selected.append(item)
        if len(selected) >= count:
            break
    return selected

def build_recommendations(games):
    picks = flatten_picks(games)

    safe_pool = [
        p for p in picks
        if p["decision"] in ["BET", "WATCH"]
        and p["risk"] in ["low", "medium"]
        and p["confidence"] >= 74
        and p["sharp_score"] >= 42
        and p["ev"] >= -1
    ]

    normal_pool = [
        p for p in picks
        if p["decision"] in ["BET", "WATCH"]
        and p["confidence"] >= 68
        and p["ev"] >= -3
    ]

    challenge_pool = [
        p for p in picks
        if p["confidence"] >= 58
        and p["ai_edge"] >= -4
        and p["ev"] >= -6
    ]

    combos = []
    combos += pick_pair_combos(safe_pool, "safe", 2)
    combos += pick_pair_combos(normal_pool, "normal", 2)
    combos += pick_pair_combos(challenge_pool, "challenge", 2)

    return combos[:6], picks, len(combos) == 0

def build_summary(picks, combos, no_bet):
    if not picks:
        return {
            "total_picks": 0, "top_score": 0, "top_confidence": 0,
            "avg_ev": 0, "avg_edge": 0, "recommendation_count": 0,
            "bet_count": 0, "watch_count": 0, "no_bet_count": 0,
            "no_bet": True, "message": "분석 가능한 경기가 없습니다.",
        }
    bet_count = len([p for p in picks if p["decision"] == "BET"])
    watch_count = len([p for p in picks if p["decision"] == "WATCH"])
    no_bet_count = len([p for p in picks if p["decision"] == "NO_BET"])
    return {
        "total_picks": len(picks),
        "bet_count": bet_count,
        "watch_count": watch_count,
        "no_bet_count": no_bet_count,
        "top_score": max(p["score"] for p in picks),
        "top_confidence": max(p["confidence"] for p in picks),
        "avg_ev": round(sum(p["ev"] for p in picks) / len(picks), 2),
        "avg_edge": round(sum(p["ai_edge"] for p in picks) / len(picks), 2),
        "recommendation_count": len(combos),
        "no_bet": no_bet,
        "message": "2폴더 6개 조합 생성" if not no_bet else "오늘은 관망 추천",
    }
