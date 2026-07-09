import os

# Main / sport-specific BMBets URLs
BEBET_URL = os.getenv("BEBET_URL", "https://www.bmbets.com")
BEBET_FOOTBALL_URL = os.getenv("BEBET_FOOTBALL_URL", "https://www.bmbets.com/matches/football/")
BEBET_BASEBALL_URL = os.getenv("BEBET_BASEBALL_URL", "https://www.bmbets.com/matches/baseball")
BEBET_BASKETBALL_URL = os.getenv("BEBET_BASKETBALL_URL", "https://www.bmbets.com/matches/basketball")
BEBET_VOLLEYBALL_URL = os.getenv("BEBET_VOLLEYBALL_URL", "https://www.bmbets.com/matches/volleyball")
BEBET_HOCKEY_URL = os.getenv("BEBET_HOCKEY_URL", "https://www.bmbets.com/matches/ice-hockey")
BEBET_AMERICAN_FOOTBALL_URL = os.getenv("BEBET_AMERICAN_FOOTBALL_URL", "https://www.bmbets.com/matches/american-football/")

# Soccer auxiliary source
LIVEMAN_SOCCER_URL = os.getenv("LIVEMAN_SOCCER_URL", "https://liveman.net/livesports/odd_live.php")

BEBET_ENABLED = os.getenv("BEBET_ENABLED", "1") == "1"
LIVEMAN_ENABLED = os.getenv("LIVEMAN_ENABLED", "1") == "1"

AUTO_REFRESH_SECONDS = int(os.getenv("AUTO_REFRESH_SECONDS", "60"))
MIN_START_MINUTES = int(os.getenv("MIN_START_MINUTES", "0"))
MAX_START_MINUTES = int(os.getenv("MAX_START_MINUTES", "1440"))

SPORT_URLS = {
    "all": BEBET_URL,
    "soccer": BEBET_FOOTBALL_URL,
    "football": BEBET_FOOTBALL_URL,
    "baseball": BEBET_BASEBALL_URL,
    "basketball": BEBET_BASKETBALL_URL,
    "volleyball": BEBET_VOLLEYBALL_URL,
    "hockey": BEBET_HOCKEY_URL,
    "american_football": BEBET_AMERICAN_FOOTBALL_URL,
}
