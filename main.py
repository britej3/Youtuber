import sys
import json
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, List

# Import all the refactored components
from src.config import Config
from src.security import SecurityValidator
from src.database import setup_database
from src.youtube_processor import YouTubeProcessor
from src.content_summarizer import ContentSummarizer
from src.strategy_extractor import StrategyExtractor
from src.strategy_validator import StrategyValidator
from src.script_generator import TradingScriptGenerator
from src.backtester import BacktestRunner
from src.web_searcher import get_search_provider, SearchProvider
from src.llm_validator import get_llm_provider, LLMProvider

CONFIG_FILE = Path("app_config.json")
logger = logging.getLogger(__name__)

def setup_app_logging():
    # ... (same as before)
    log_dir = Config.LOGS_DIR
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                        handlers=[logging.FileHandler(log_dir / "app.log"), logging.StreamHandler(sys.stdout)])
    for log_name in ["pytube", "httpx", "urllib3"]:
        logging.getLogger(log_name).setLevel(logging.WARNING)

def load_config() -> Dict[str, Any]:
    # ... (same as before)
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {"search_provider": "exa", "llm_provider": "ollama", "api_keys": {}}

def save_config(config: Dict[str, Any]):
    # ... (same as before)
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def get_api_key(config: Dict[str, Any], provider: str, interactive: bool = True) -> str:
    """Gets an API key, prompting the user if in interactive mode."""
    key = config["api_keys"].get(provider)
    if not key and interactive:
        print(f"\nAPI Key for {provider.capitalize()} not found in configuration.")
        key = input(f"Please enter your API key for {provider.capitalize()}: ").strip()
        config["api_keys"][provider] = key
        save_config(config)
    elif not key and not interactive:
        raise ValueError(f"API key for {provider} not found in config or provided via arguments.")
    return key

def select_provider(config: Dict[str, Any], provider_type: str, available: List[str]):
    # ... (same as before, for interactive mode)
    print(f"\n--- Select {provider_type.upper()} Provider ---")
    current = config.get(f"{provider_type}_provider", "N/A")
    print(f"Current Provider: {current}")
    for i, provider in enumerate(available, 1):
        print(f"{i}. {provider.capitalize()}")
    try:
        choice = int(input("Enter choice number: ").strip())
        if 1 <= choice <= len(available):
            config[f"{provider_type}_provider"] = available[choice - 1]
            save_config(config)
            print(f"{provider_type.capitalize()} provider set to: {available[choice - 1]}")
        else:
            print("Invalid choice.")
    except ValueError:
        print("Invalid input. Please enter a number.")

def process_video_pipeline(url: str, searcher: SearchProvider, llm_validator: Optional[LLMProvider]) -> Dict[str, Any]:
    # ... (same as before)
    logger.info(f"--- Starting full pipeline for {url} ---")
    try:
        yt_processor = YouTubeProcessor(url)
        yt_processor.extract_audio()
        video_title = yt_processor.title
        transcribed_text = yt_processor.transcribe_audio()
        summarizer = ContentSummarizer(transcribed_text, video_title)
        summary = summarizer.summarize()
        extractor = StrategyExtractor(summary, video_title)
        strategy_data = extractor.extract()
        validator = StrategyValidator(strategy_data, transcribed_text, searcher, llm_validator)
        validation_result = validator.validate()
        if not validation_result.is_valid:
            raise ValueError(f"Strategy did not pass validation. Errors: {validation_result.errors}")
        validated_strategy = validator.strategy_model
        if not validated_strategy:
             raise ValueError("Strategy model was not created during validation.")
        backtester = BacktestRunner(validated_strategy)
        backtest_results = backtester.run()
        generator = TradingScriptGenerator(validated_strategy)
        script_path = generator.generate()
        logger.info(f"--- Pipeline finished successfully for {video_title} ---")
        return {"status": "success", "script_path": script_path, "title": video_title, "backtest": backtest_results}
    except Exception as e:
        logging.getLogger(__name__).error(f"--- Pipeline failed for {url}: {e} ---", exc_info=True)
        return {"status": "failed", "error": str(e)}

def main():
    """The main entrypoint for the application CLI."""
    parser = argparse.ArgumentParser(description="YouTube to Binance Trading Bot Generator.")
    parser.add_argument("--url", type=str, help="YouTube video URL to process.")
    parser.add_argument("--search-provider", type=str, help="Search provider to use (e.g., 'exa', 'brave').")
    parser.add_argument("--llm-provider", type=str, help="LLM provider to use (e.g., 'ollama', 'openai').")
    parser.add_argument("--llm-api-key", type=str, help="API key for the chosen LLM provider.")
    parser.add_argument("--llm-base-url", type=str, help="Base URL for OpenAI-compatible LLM providers.")
    parser.add_argument("--llm-model", type=str, help="The specific model name for the LLM provider.")
    args = parser.parse_args()

    setup_app_logging()
    config = load_config()

    # Non-interactive mode
    if args.url:
        if not SecurityValidator.validate_youtube_url(args.url):
            logger.error("❌ Invalid YouTube URL provided via arguments.")
            return

        search_provider_name = args.search_provider or config.get("search_provider", "exa")
        search_api_key = get_api_key(config, search_provider_name, interactive=False)
        searcher = get_search_provider(search_provider_name, search_api_key)
        if not searcher: return

        llm_provider_name = args.llm_provider or config.get("llm_provider", "ollama")
        llm_api_key = args.llm_api_key or ""
        if llm_provider_name != "ollama" and not llm_api_key:
            llm_api_key = get_api_key(config, llm_provider_name, interactive=False)

        llm_kwargs = {"api_key": llm_api_key}
        if args.llm_base_url: llm_kwargs["base_url"] = args.llm_base_url
        if args.llm_model: llm_kwargs["model"] = args.llm_model

        llm_validator = get_llm_provider(provider_name=llm_provider_name, **llm_kwargs)
        result = process_video_pipeline(args.url, searcher, llm_validator)
        # ... (print results) ...
    else:
        # Interactive mode
        while True:
            print("\n🚀 Welcome to the YouTube to Binance Bot Generator 🚀")
            print("1. Process a new YouTube URL")
            print("2. Configure Search Provider")
            print("3. Configure LLM Provider")
            print("4. Exit")
            choice = input("Enter your choice: ").strip()
            if choice == '1':
                url = input("Please enter a YouTube video URL: ").strip()
                if not SecurityValidator.validate_youtube_url(url):
                    print("❌ Invalid YouTube URL.")
                    continue
                search_provider_name = config.get("search_provider", "exa")
                search_api_key = get_api_key(config, search_provider_name)
                searcher = get_search_provider(search_provider_name, search_api_key)
                if not searcher: continue
                llm_provider_name = config.get("llm_provider", "ollama")
                llm_api_key = ""
                if llm_provider_name != "ollama":
                    llm_api_key = get_api_key(config, llm_provider_name)
                llm_validator = get_llm_provider(provider_name=llm_provider_name, api_key=llm_api_key)
                result = process_video_pipeline(url, searcher, llm_validator)
                # ... (print results) ...
            elif choice == '2':
                select_provider(config, "search", ["exa", "brave"])
            elif choice == '3':
                select_provider(config, "llm", ["ollama", "openai", "gemini", "anthropic"])
            elif choice == '4':
                print("👋 Goodbye!")
                break
            else:
                print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
