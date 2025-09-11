import abc
import logging
import requests
from typing import List, Dict, Any, Optional

# Import the specific library for Exa
from exa_py import Exa

logger = logging.getLogger(__name__)

class SearchProvider(abc.ABC):
    """
    An abstract base class that defines the common interface for any search
    provider.
    """
    @abc.abstractmethod
    def search(self, query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        """
        Performs a search and returns a list of result dictionaries.
        """
        pass

class ExaSearcher(SearchProvider):
    """An implementation of SearchProvider for the Exa search engine."""
    def __init__(self, api_key: str):
        self.client = Exa(api_key=api_key)
        logger.info("ExaSearcher initialized.")

    def search(self, query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        logger.info(f"Searching Exa for: '{query}'")
        try:
            response = self.client.search_and_contents(
                query,
                num_results=num_results,
                text=True,
                highlights=True
            )
            return [
                {
                    "title": result.title,
                    "url": result.url,
                    "snippet": "\n".join(result.highlights) if result.highlights else result.text[:250]
                }
                for result in response.results
            ]
        except Exception as e:
            logger.error(f"Exa search failed: {e}")
            return []

class BraveSearcher(SearchProvider):
    """
    An implementation of SearchProvider for Brave, using direct REST API calls.
    """
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.search.brave.com/res/v1/web/search"
        logger.info("BraveSearcher initialized.")

    def search(self, query: str, num_results: int = 5) -> List[Dict[str, Any]]:
        logger.info(f"Searching Brave for: '{query}'")
        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self.api_key
        }
        params = {
            "q": query,
            "count": num_results
        }
        try:
            response = requests.get(self.base_url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            # The Brave API has a 'web' key which contains search results
            results = data.get("web", {}).get("results", [])

            return [
                {
                    "title": result.get("title"),
                    "url": result.get("url"),
                    "snippet": result.get("snippet")
                }
                for result in results
            ]
        except requests.RequestException as e:
            logger.error(f"Brave search API request failed: {e}")
            return []
        except Exception as e:
            logger.error(f"Brave search failed unexpectedly: {e}")
            return []

def get_search_provider(provider_name: str, api_key: str) -> Optional[SearchProvider]:
    """
    Factory function to get an instance of a specific search provider.
    """
    provider_name = provider_name.lower()
    if provider_name == 'exa':
        return ExaSearcher(api_key=api_key)
    elif provider_name == 'brave':
        return BraveSearcher(api_key=api_key)
    else:
        logger.error(f"Unknown search provider requested: {provider_name}")
        return None
