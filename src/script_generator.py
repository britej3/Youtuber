import os
import logging
from datetime import datetime

from .config import Config
from .security import SecurityValidator
from .models import TradingStrategy

logger = logging.getLogger(__name__)

class TradingScriptGenerator:
    """
    Generates an executable Python trading script from a validated
    TradingStrategy model.
    """
    def __init__(self, strategy: TradingStrategy):
        if not isinstance(strategy, TradingStrategy):
            raise TypeError("A TradingStrategy model instance is required.")
        self.strategy = strategy

    def generate(self) -> str:
        """
        Generates the full script as a string and saves it to a file.
        Returns the path to the saved script.
        """
        logger.info(f"Generating trading script for '{self.strategy.name}'...")
        script_content = self._build_script_template()
        return self._save_script(script_content)

    def _build_script_template(self) -> str:
        """
        Builds the Python script content from a template string.
        """
        # A simplified template. In a real scenario, this would be much more complex,
        # likely using a templating engine like Jinja2.

        indicator_code = "\n".join([f"    # TODO: Implement {ind.name} indicator" for ind in self.strategy.indicators])
        entry_logic = " and ".join([f"    # Condition: {rule.condition}" for rule in self.strategy.entry_rules])

        template = f"""
#!/usr/bin/env python3
#
# ---------------------------------------------------------------------------
# Trading Bot for: {self.strategy.name}
# Generated on: {datetime.now().isoformat()}
#
# Description: {self.strategy.description}
# Timeframe: {self.strategy.timeframe}
# ---------------------------------------------------------------------------
#
# DISCLAIMER: This is an auto-generated script. It is not financial advice.
# Always backtest thoroughly and use with extreme caution.
#
# ---------------------------------------------------------------------------

import os
import time
import logging
from binance.client import Client

# --- Configuration ---
API_KEY = os.getenv('BINANCE_API_KEY')
API_SECRET = os.getenv('BINANCE_API_SECRET')
SYMBOL = "{self.strategy.symbols[0]}"
TIMEFRAME = "{self.strategy.timeframe}"

# --- Main Bot Logic ---

def calculate_indicators(df):
    print("Calculating indicators...")
{indicator_code}
    return df

def check_strategy(df):
    print("Checking strategy conditions...")
{entry_logic}
    # Return "BUY", "SELL", or "HOLD"
    return "HOLD"

def main_loop():
    client = Client(API_KEY, API_SECRET)
    print(f"Bot started for {{SYMBOL}} on timeframe {{TIMEFRAME}}")

    while True:
        print("Fetching new data...")
        # klines = client.get_klines(...)
        # df = create_dataframe(klines)
        # df = calculate_indicators(df)
        # action = check_strategy(df)
        #
        # if action == "BUY":
        #     print("Executing BUY order.")
        # elif action == "SELL":
        #     print("Executing SELL order.")

        time.sleep(60) # Wait for the next candle

if __name__ == "__main__":
    print("Initializing trading bot...")
    main_loop()

"""
        return template

    def _save_script(self, content: str) -> str:
        """
        Saves the generated script content to a Python file.
        Returns the absolute path of the created file.
        """
        try:
            Config.SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

            sanitized_name = SecurityValidator.sanitize_filename(self.strategy.name)
            filename = Config.SCRIPTS_DIR / f"{sanitized_name}_bot.py"

            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)

            # Make the script executable
            os.chmod(filename, 0o755)

            logger.info(f"Successfully generated trading script: {filename}")
            return str(filename.resolve())

        except IOError as e:
            logger.error(f"Failed to save trading script: {e}")
            raise
