import abc
import json
import logging
from typing import Any, Optional

# Import the models we'll be working with
from .models import TradingStrategy, ValidationResult

# Import the specific libraries for each LLM provider
import google.generativeai as genai
from openai import OpenAI
import anthropic
import ollama

logger = logging.getLogger(__name__)

class LLMProvider(abc.ABC):
    """
    Abstract base class for an LLM provider. Defines the common interface
    for validating a trading strategy.
    """
    @abc.abstractmethod
    def validate_strategy(self, strategy: TradingStrategy) -> ValidationResult:
        """
        Sends the strategy to the LLM and gets a validation assessment.

        Args:
            strategy: The TradingStrategy Pydantic model.

        Returns:
            A ValidationResult Pydantic model containing the LLM's feedback.
        """
        pass

    def _construct_prompt(self, strategy: TradingStrategy) -> str:
        """Helper method to create a standardized prompt for the LLM."""
        prompt = f"""
        As an expert in financial trading strategies, please analyze the following trading strategy extracted from a video.
        Provide your analysis in a structured JSON format.

        The strategy details are:
        - Name: {strategy.name}
        - Description: {strategy.description}
        - Timeframe: {strategy.timeframe}
        - Indicators: {[indicator.name for indicator in strategy.indicators]}
        - Entry Rules: {[rule.condition for rule in strategy.entry_rules]}
        - Exit Rules: {[rule.condition for rule in strategy.exit_rules]}
        - Risk Management: {strategy.risk_management.description}

        Based on this information, please return a JSON object with the following schema:
        {{
          "completeness": {{ "score": "integer from 0-10", "explanation": "string" }},
          "consistency": {{ "score": "integer from 0-10", "explanation": "string" }},
          "risk_management": {{ "score": "integer from 0-10", "explanation": "string" }},
          "suggestions": ["list of strings with actionable suggestions for improvement"],
          "overall_assessment": "A summary of your findings."
        }}
        """
        return prompt

    def _parse_llm_response(self, response_text: str) -> ValidationResult:
        """Helper method to parse the LLM's JSON response."""
        try:
            data = json.loads(response_text)
            # A simple conversion from the LLM's JSON to our ValidationResult model
            # A more robust implementation would handle variations in the LLM output.
            avg_score = (
                data.get("completeness", {}).get("score", 0) +
                data.get("consistency", {}).get("score", 0) +
                data.get("risk_management", {}).get("score", 0)
            ) / 30.0  # Normalize to 0-1 scale

            return ValidationResult(
                is_valid=True, # If we got a valid parse, we consider it valid for now
                confidence_score=avg_score,
                suggestions=data.get("suggestions", []),
                warnings=[data.get("overall_assessment", "")]
            )
        except (json.JSONDecodeError, TypeError) as e:
            logger.error(f"Failed to parse LLM JSON response: {e}\nResponse was: {response_text}")
            return ValidationResult(
                is_valid=False,
                errors=["LLM did not return valid JSON."],
                confidence_score=0.0
            )

class OllamaValidator(LLMProvider):
    """LLM Validator using a local Ollama instance."""
    def __init__(self, model: str = "llama3"):
        self.model = model
        self.client = ollama.Client()
        logger.info(f"OllamaValidator initialized with model: {self.model}")

    def validate_strategy(self, strategy: TradingStrategy) -> ValidationResult:
        prompt = self._construct_prompt(strategy)
        try:
            response = self.client.chat(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                format="json" # Request JSON output from supported models
            )
            return self._parse_llm_response(response['message']['content'])
        except Exception as e:
            logger.error(f"Ollama request failed: {e}")
            return ValidationResult(is_valid=False, errors=[str(e)], confidence_score=0.0)

class OpenAIValidator(LLMProvider):
    """LLM Validator for OpenAI and compatible APIs."""
    def __init__(self, api_key: str, model: str = "gpt-4", base_url: Optional[str] = None):
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        logger.info(f"OpenAIValidator initialized with model: {self.model}")

    def validate_strategy(self, strategy: TradingStrategy) -> ValidationResult:
        prompt = self._construct_prompt(strategy)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"}
            )
            return self._parse_llm_response(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"OpenAI request failed: {e}")
            return ValidationResult(is_valid=False, errors=[str(e)], confidence_score=0.0)

class GeminiValidator(LLMProvider):
    """LLM Validator for Google's Gemini API."""
    def __init__(self, api_key: str, model: str = "gemini-pro"):
        self.model_name = model
        genai.configure(api_key=api_key)
        self.client = genai.GenerativeModel(self.model_name)
        logger.info(f"GeminiValidator initialized with model: {self.model_name}")

    def validate_strategy(self, strategy: TradingStrategy) -> ValidationResult:
        prompt = self._construct_prompt(strategy)
        try:
            # Gemini has specific generation config for JSON
            generation_config = genai.types.GenerationConfig(response_mime_type="application/json")
            response = self.client.generate_content(prompt, generation_config=generation_config)
            return self._parse_llm_response(response.text)
        except Exception as e:
            logger.error(f"Gemini request failed: {e}")
            return ValidationResult(is_valid=False, errors=[str(e)], confidence_score=0.0)

class AnthropicValidator(LLMProvider):
    """LLM Validator for Anthropic's Claude API."""
    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        self.model = model
        self.client = anthropic.Anthropic(api_key=api_key)
        logger.info(f"AnthropicValidator initialized with model: {self.model}")

    def validate_strategy(self, strategy: TradingStrategy) -> ValidationResult:
        prompt = self._construct_prompt(strategy)
        try:
            # Anthropic prefers the system prompt to be passed separately
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                system="You are an expert trading strategy analyst. Respond only with the requested JSON object.",
                messages=[{"role": "user", "content": prompt}]
            )
            return self._parse_llm_response(response.content[0].text)
        except Exception as e:
            logger.error(f"Anthropic request failed: {e}")
            return ValidationResult(is_valid=False, errors=[str(e)], confidence_score=0.0)

def get_llm_provider(provider_name: str, **kwargs: Any) -> Optional[LLMProvider]:
    """Factory function to get an instance of a specific LLM provider."""
    provider_name = provider_name.lower()
    api_key = kwargs.get("api_key")

    if provider_name == "ollama":
        return OllamaValidator(model=kwargs.get("model", "llama3"))

    if not api_key:
        logger.error(f"API key is required for '{provider_name}' but was not provided.")
        return None

    if provider_name == "openai":
        return OpenAIValidator(api_key=api_key, model=kwargs.get("model", "gpt-4"), base_url=kwargs.get("base_url"))
    elif provider_name == "gemini":
        return GeminiValidator(api_key=api_key, model=kwargs.get("model", "gemini-pro"))
    elif provider_name == "anthropic":
        return AnthropicValidator(api_key=api_key, model=kwargs.get("model", "claude-3-sonnet-20240229"))
    else:
        logger.error(f"Unknown LLM provider requested: {provider_name}")
        return None
