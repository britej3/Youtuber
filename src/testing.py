import unittest
import logging
from typing import List, Dict, Any

from .security import SecurityValidator
from .youtube_processor import YouTubeProcessor
from .strategy_extractor import StrategyExtractor
from .strategy_validator import StrategyValidator
from .web_searcher import SearchProvider

# Configure logging for tests
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

class MockSearchProvider(SearchProvider):
    """A mock search provider that returns an empty list for search results."""
    def search(self, query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        logging.info(f"MockSearchProvider received query: '{query}'")
        return []

class TestBotComponents(unittest.TestCase):
    """
    A suite of unit tests for the various components of the trading bot generator.
    """

    def test_01_security_validator(self):
        """Tests the URL and filename validation."""
        self.assertTrue(SecurityValidator.validate_youtube_url('https://www.youtube.com/watch?v=dQw4w9WgXcQ'))
        self.assertFalse(SecurityValidator.validate_youtube_url('https://example.com'))
        logging.info("SecurityValidator tests passed.")

    def test_02_youtube_processor_init(self):
        """Tests the initialization of the YouTubeProcessor."""
        with self.assertRaises(ValueError):
            YouTubeProcessor('https://example.com')
        logging.info("YouTubeProcessor initialization tests passed.")

    def test_03_strategy_extractor(self):
        """Tests the basic functionality of the StrategyExtractor."""
        sample_text = "This strategy uses an EMA and RSI. We enter on a 4-hour timeframe when the RSI is oversold."
        extractor = StrategyExtractor(sample_text, "EMA RSI Strategy")
        data = extractor.extract()

        self.assertIn("EMA", data["indicators"])
        self.assertIn("RSI", data["indicators"])
        # The regex now handles "4-hour"
        self.assertTrue(any("4-hour" in tf for tf in data["timeframes"]))
        logging.info("StrategyExtractor tests passed.")

    def test_04_strategy_validator(self):
        """Tests the StrategyValidator with a mock search provider."""
        mock_strategy_data = {
            "name": "Test Strategy",
            "description": "A test strategy.",
            "indicators": ["RSI", "EMA"],
            "timeframes": ["1h"],
            "entry_rules": ["Buy when RSI is below 30"],
            "exit_rules": ["Sell when RSI is above 70"],
            "risk_management": ["Use a 2% stop loss"],
            "parameters": {"rsi_period": "14"}
        }

        # Instantiate and use the mock search provider
        mock_searcher = MockSearchProvider()
        validator = StrategyValidator(mock_strategy_data, "mock content", search_provider=mock_searcher)
        result = validator.validate()

        self.assertTrue(result.is_valid)
        self.assertGreater(result.confidence_score, 0.5)
        logging.info("StrategyValidator tests passed.")

# This allows running the tests directly from the command line
if __name__ == '__main__':
    unittest.main()
