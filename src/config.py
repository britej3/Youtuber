import os
from pathlib import Path

class Config:
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
    BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET')
    GOOGLE_TRANSLATE_API_KEY = os.getenv('GOOGLE_TRANSLATE_API_KEY')
    SERPAPI_KEY = os.getenv('SERPAPI_KEY')
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    WHISPER_MODEL = "base"
    SUMMARY_SENTENCES = 5
    MAX_VIDEO_LENGTH_HOURS = 2
    BINANCE_RATE_LIMIT = 1200
    GOOGLE_TRANSLATE_RATE_LIMIT = 100
    SERPAPI_RATE_LIMIT = 100
    MAX_FILE_SIZE_MB = 500
    ALLOWED_VIDEO_DOMAINS = ['youtube.com', 'youtu.be']
    DB_PATH = "trading_bot.db"
    BASE_DIR = Path("trading_bot_data")
    SUMMARIES_DIR = BASE_DIR / "summaries"
    STRATEGIES_DIR = BASE_DIR / "strategies"
    VALIDATION_DIR = BASE_DIR / "validation_reports"
    SCRIPTS_DIR = BASE_DIR / "generated_strategies"
    BACKTEST_DIR = BASE_DIR / "backtests"
    LOGS_DIR = BASE_DIR / "logs"
