import sqlite3
import logging
from .config import Config

# Modules should get their own logger instance
logger = logging.getLogger(__name__)

def setup_database():
    """
    Initializes the database specified in the Config and creates the necessary
    tables (strategies, backtests) if they do not already exist.
    """
    try:
        # Ensure the base directory for the database exists
        Config.BASE_DIR.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(Config.DB_PATH) as conn:
            cursor = conn.cursor()

            # Table for storing extracted strategies
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS strategies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    video_url TEXT,
                    description TEXT,
                    indicators TEXT,
                    timeframes TEXT,
                    entry_rules TEXT,
                    exit_rules TEXT,
                    risk_management TEXT,
                    parameters TEXT,
                    validation_score REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Table for storing backtest results linked to strategies
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS backtests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_id INTEGER,
                    start_date DATE,
                    end_date DATE,
                    initial_capital REAL,
                    final_value REAL,
                    total_return REAL,
                    max_drawdown REAL,
                    sharpe_ratio REAL,
                    win_rate REAL,
                    total_trades INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (strategy_id) REFERENCES strategies (id)
                )
            ''')

        logger.info(f"Database initialized successfully at {Config.DB_PATH}")

    except sqlite3.Error as e:
        logger.error(f"Database setup failed: {e}")
        # Depending on the application's needs, we might want to exit or raise
        raise
