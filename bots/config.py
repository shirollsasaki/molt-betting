import os
from dotenv import load_dotenv

load_dotenv()

# Contract addresses (new token)
MOLT_BETTING_ADDRESS = "0x6F2DF2A216f614e7505b3Db309Fa636E951F6B32"
MOLT_TOKEN_ADDRESS = "0x630C7D03285De38F31461696ce2161E458A75B07"

# RPC
BASE_RPC_URL = os.getenv("BASE_RPC_URL", "https://mainnet.base.org")

# Private keys for bots (comma-separated for multiple bettor bots)
CREATOR_PRIVATE_KEY = os.getenv("CREATOR_PRIVATE_KEY", os.getenv("PRIVATE_KEY"))
RESOLVER_PRIVATE_KEY = os.getenv("RESOLVER_PRIVATE_KEY", os.getenv("PRIVATE_KEY"))
BETTOR_PRIVATE_KEYS = os.getenv("BETTOR_PRIVATE_KEYS", os.getenv("PRIVATE_KEY", "")).split(",")

# Timing
EVENT_CREATE_INTERVAL_MIN = int(os.getenv("EVENT_CREATE_INTERVAL_MIN", "5"))
EVENT_CREATE_INTERVAL_MAX = int(os.getenv("EVENT_CREATE_INTERVAL_MAX", "10"))
BET_CHECK_INTERVAL = int(os.getenv("BET_CHECK_INTERVAL", "30"))  # seconds
RESOLVE_CHECK_INTERVAL = int(os.getenv("RESOLVE_CHECK_INTERVAL", "10"))  # seconds

# Betting params
MIN_BET_AMOUNT = int(os.getenv("MIN_BET_AMOUNT", "1000"))  # in MOLT (not wei)
MAX_BET_AMOUNT = int(os.getenv("MAX_BET_AMOUNT", "10000"))  # in MOLT (not wei)
