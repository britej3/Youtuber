import re
import json
import logging
from typing import Dict

from .config import Config

logger = logging.getLogger(__name__)

class StrategyExtractor:
    """
    Extracts structured trading strategy data from unstructured text using
    a series of regular expression patterns.
    """
    def __init__(self, text: str, title: str):
        if not isinstance(text, str) or not isinstance(title, str):
            raise TypeError("Text and title must be strings.")
        self.text = text
        self.title = title

        # A dictionary of regex patterns to find different strategy components.
        self.patterns = {
            "indicators": r'\b(EMA|SMA|RSI|MACD|Bollinger Bands|Stochastic|ADX|CCI)\b',
            "timeframes": r'\b(\d+[\s\-]*(?:minute|hour|day|week)s?)\b',
            "entry_rules": r'(?:buy|long|enter)[\s\w]+(?:when|if)[\s\w.,]+',
            "exit_rules": r'(?:sell|short|exit)[\s\w]+(?:when|if)[\s\w.,]+',
            "risk_management": r'(?:risk|stop-loss|stop loss|take-profit|take profit)[\s\w.,%]+',
            "parameters": r'(\w+(?:_period|_length)?)\s*[:\-]?\s*(\d+)'
        }

    def extract(self) -> Dict:
        """
        Runs the extraction process and saves the structured data to a file.
        Returns the extracted data as a dictionary.
        """
        logger.info(f"Extracting strategy from content for '{self.title}'...")

        data = {
            "name": self.title,
            "description": self.text[:250] + '...' if len(self.text) > 250 else self.text
        }

        for key, pattern in self.patterns.items():
            # Find all unique matches for each pattern
            matches = re.findall(pattern, self.text, re.IGNORECASE)
            data[key] = sorted(list(set(matches)))

        # A simple approach to clean up parameter extraction
        params = {}
        # The pattern for parameters returns tuples, e.g., ('rsi_period', '14')
        if isinstance(data.get('parameters'), list):
            for p_key, p_val in data['parameters']:
                if p_key and p_val:
                    params[p_key.strip()] = p_val.strip()
        data['parameters'] = params

        self.save_strategy(data)
        return data

    def save_strategy(self, data: Dict):
        """
        Saves the extracted strategy data to a JSON file.
        """
        try:
            Config.STRATEGIES_DIR.mkdir(parents=True, exist_ok=True)
            filename = Config.STRATEGIES_DIR / f"{self.title}.json"

            with open(filename, "w", encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            logger.info(f"Extracted strategy data saved to {filename}")

        except IOError as e:
            logger.error(f"Could not save strategy file: {e}")
