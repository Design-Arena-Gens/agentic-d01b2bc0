"""Configuration module for Helvetia Meta bot."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMP_DIR = BASE_DIR / "temp"

# Create directories
DATA_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)

# Telegram Bot
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", 0))

# Cryptomus
CRYPTOMUS_API_KEY = os.getenv("CRYPTOMUS_API_KEY")
CRYPTOMUS_MERCHANT_ID = os.getenv("CRYPTOMUS_MERCHANT_ID")
CRYPTOMUS_API_URL = "https://api.cryptomus.com/v1"

# Webhook
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", 8080))

# Database
DATABASE_PATH = DATA_DIR / "helvetia.db"

# Media processing
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 52428800))  # 50MB
MAX_CONCURRENT_PROCESSING = int(os.getenv("MAX_CONCURRENT_PROCESSING", 1))

# Pricing
PRICE_TRIAL = int(os.getenv("PRICE_TRIAL", 0))
PRICE_MONTH = int(os.getenv("PRICE_MONTH", 15))
PRICE_LIFETIME = int(os.getenv("PRICE_LIFETIME", 90))

# Trial limits
TRIAL_PROCESSES = 3

# Banner
BANNER_URL = os.getenv("BANNER_URL", "")

# Validation
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN must be set in .env file")

if not CRYPTOMUS_API_KEY or not CRYPTOMUS_MERCHANT_ID:
    print("Warning: Cryptomus credentials not set. Payment features will be disabled.")
