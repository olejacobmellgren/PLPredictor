"""Single place for every setting. Nothing else in the project hard-codes paths, seasons or seeds."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
TEAM_NAMES_FILE = ROOT / "data" / "team_names.csv"   # the ONE team-name mapping used by all sources

SEED = 42

# ---- seasons -------------------------------------------------------------------------------
FIRST_SEASON_START = 2000          # 2000/01 onward: shots, corners and cards exist
LAST_DATAHUB_SEASON_START = 2025   # DataHub currently ends with 2025/26
FPL_SEASONS = ["2024-2025", "2025-2026", "2026-2027"]
N_GAMEWEEKS = 38
MATCHES_PER_COMPLETED_SEASON = 380

# ---- sources -------------------------------------------------------------------------------
DATAHUB_BASE = "https://datahub.io/football/english-premier-league/_r/-/season-{code}.csv"
FOOTBALL_DATA_BASE = "https://www.football-data.co.uk/mmz4281/{code}/E0.csv"   # odds + cross-check
FPL_RAW_BASE = "https://raw.githubusercontent.com/olbauday/FPL-Core-Insights/main/data"
FPL_TREE_API = "https://api.github.com/repos/olbauday/FPL-Core-Insights/git/trees/main?recursive=1"
FPL_BOOTSTRAP_URL = "https://fantasy.premierleague.com/api/bootstrap-static/"

HTTP_TIMEOUT = 60
HTTP_WORKERS = 4
USER_AGENT = "pl-predictor/0.1 (personal research project)"


def season_code(start_year: int) -> str:
    """2024 -> '2425' (the code DataHub and football-data.co.uk use)."""
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def season_label(start_year: int) -> str:
    """2024 -> '2024/25'."""
    return f"{start_year}/{(start_year + 1) % 100:02d}"


def fpl_season_dir(season: str) -> str:
    return season  # '2024-2025'


def fpl_gw_path(season: str, gw: int, filename: str) -> str:
    """Path of a Premier-League gameweek file inside the FPL repo (relative to /data)."""
    if season == "2024-2025":
        return f"{season}/matches/GW{gw}/{filename}"
    return f"{season}/By Tournament/Premier League/GW{gw}/{filename}"

# ---- features ------------------------------------------------------------------------------
MIN_TRAIN_SEASON = 2002            # 2000/01 and 2001/02 are Elo burn-in: features built, never trained on
ELO_INIT = 1500.0
ELO_K = 20.0
ELO_HFA = 65.0                     # home advantage in Elo points
ELO_SEASON_KEEP = 0.75             # new season Elo = 0.75*old + 0.25*1500 (partial regression to the mean)
ELO_PROMOTED = 1410.0              # prior for a team with no Premier League history
FORM_WINDOWS = (5, 10)
EWM_HALFLIFE = 6.0                 # in matches
SHRINK_K = 3.0                     # pseudo-matches pulling rolling means toward the league average
SHRINK_K_CONV = 20.0               # pseudo-shots for conversion rate
SHRINK_K_H2H = 6.0                 # pseudo-meetings pulling head-to-head toward zero (heavy shrinkage)
H2H_MAX_MEETINGS = 6
H2H_MAX_DAYS = 2200
MAX_HISTORY_DAYS = 400             # ignore a team's matches older than this (stale after relegation)
MIN_DETAIL_MATCHES = 3             # detailed rolling stats need at least this many earlier matches
LEAGUE_WINDOW = 760                # league-average priors use the previous 760 matches (two seasons)
HOME_ADV_WINDOW = 380              # "recent league-wide home advantage" = previous 380 matches
REST_CAP_DAYS = 14
DEFAULT_PRIORS = dict(goals=1.35, shots=12.5, sot=4.3, cs=0.27, ppg=1.37, home_adv=0.4, home_win=0.46,
                      poss=50.0, xg=1.35, bc=2.0, box=20.0, defact=45.0)

# ---- evaluation ----------------------------------------------------------------------------
TUNING_SEASONS = list(range(2019, 2025))    # walk-forward folds 2019/20 .. 2024/25
SELECTION_SEASON = 2025                     # 2025/26: choose the final model + possession/xG experiment
FINAL_TEST_SEASON = 2026                    # 2026/27: touched ONCE after every choice is frozen
BOOTSTRAP_N = 4000
POISSON_MAX_GOALS = 12
LOGREG_C_GRID = [0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]
POISSON_ALPHA_GRID = [1.0, 10.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0, 30000.0]
CLASSES = ["H", "D", "A"]

# ---- team news -----------------------------------------------------------------------------
TN_MIN_TEAM_MATCHES = 3            # earlier matches with player data needed before team-news features exist
TN_RECENT = 5                      # "recent minutes" window (team matches)
TN_USUAL_WINDOW = 10               # window used to judge how regularly a player starts
TN_VALUE_SHRINK_M = 5.0            # pseudo-90s pulling a player's per-90 rate toward the position average
TN_ROUND_BUFFER_HOURS = 3.0        # a round's snapshot counts as recorded this long after the round's last kickoff
TN_MAX_SNAPSHOT_AGE_HOURS = 48     # live predictions: older team news is not used
TN_KEY_START_RATE = 0.70
TN_KEY_TOP_N = 3
TN_PRIORS_ATT = {"GK": 0.0, "DEF": 0.04, "MID": 0.14, "FWD": 0.33, "UNK": 0.10}      # xG+xA per 90 (used until data exists)
TN_PRIORS_DEF = {"GK": 0.5, "DEF": 7.0, "MID": 4.5, "FWD": 1.5, "UNK": 4.0}          # tackles won+interceptions+clearances+blocks per 90
STACK_C_MAIN = 1.0                 # regularisation of the main-model part of the team-news stacker
STACK_C_NEWS = 0.1                 # strong regularisation for team-news features

# ---- live lineups (Highlightly) --------------------------------------------------------------
HL_BASE = "https://soccer.highlightly.net"
HL_LEAGUE_ID = 33973                # Premier League, looked up via /leagues by src.check_api
HL_SEASON = 2026
HL_DAILY_LIMIT = 95                 # plan allows 100/day; stay under
HL_LINEUP_LOOKAHEAD_MIN = 90        # only ask for lineups of matches kicking off within this many minutes (they are not published earlier)
WATCH_START_MIN = 75                # --watch starts polling a match this long before kickoff
WATCH_INTERVAL_S = 300
LINEUP_CACHE = ROOT / "data" / "cache" / "highlightly"
PLAYER_MAP_FILE = ROOT / "data" / "player_map.csv"            # written automatically
PLAYER_OVERRIDES_FILE = ROOT / "data" / "player_overrides.csv"  # manual: team,hl_name,fpl_web_name (wins over automatic matching)

# ---- dashboard -----------------------------------------------------------------------------
DB_PATH = ROOT / "data" / "predictions.db"
LABEL_CLEAR = 0.60                  # top probability >= this: "Clear favourite"
LABEL_LEANING = 0.45                # >= this: "Leaning"; below: "Too close to call"
MIN_LIVE_MATCHES = 50               # below this many scored live matches: "Too early to judge"
TEAM_MIN_MATCHES = 20               # below this many matches a team's numbers carry a small-sample warning
STALE_HOURS = {"results": 36, "team_news": 48, "lineups": 24, "predictions": 36}
UPCOMING_REFRESH_S = 60
UPDATE_LOCK = ROOT / "data" / "cache" / "update.lock"
FOOTBALL_DATA_FIXTURES = "https://www.football-data.co.uk/fixtures.csv"   # upcoming-round odds (benchmark display only, never a model input)
