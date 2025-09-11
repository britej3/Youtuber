import logging
from typing import Dict, Any, Optional

from pydantic import ValidationError

from .web_searcher import SearchProvider
from .llm_validator import LLMProvider
from .models import ValidationResult, TradingStrategy, StrategyRule, StrategyComponent

logger = logging.getLogger(__name__)

class StrategyValidator:
    """
    Validates an extracted trading strategy using Pydantic models, a search
    provider, and an optional LLM provider.
    """
    def __init__(
        self,
        strategy_data: Dict[str, Any],
        content: str,
        search_provider: SearchProvider,
        llm_provider: Optional[LLMProvider] = None
    ):
        if not isinstance(strategy_data, dict) or not isinstance(content, str):
            raise TypeError("Strategy data must be a dict and content must be a string.")
        self.strategy_data = strategy_data
        self.content = content
        self.search_provider = search_provider
        self.llm_provider = llm_provider
        self.strategy_model: Optional[TradingStrategy] = None

    def validate(self) -> ValidationResult:
        """
        Runs the full validation pipeline, including structural validation,
        web search, and optional LLM analysis.
        """
        logger.info(f"Starting validation for strategy: '{self.strategy_data.get('name')}'...")

        try:
            # Step 1: Structure the data with Pydantic. This is the primary validation.
            self.strategy_model = self._structure_with_pydantic()
        except ValidationError as e:
            logger.error(f"Pydantic validation failed: {e}")
            return ValidationResult(is_valid=False, errors=e.errors(), confidence_score=0.0)

        # Step 2: Use the search provider for context.
        logger.info(f"Using {type(self.search_provider).__name__} for web validation.")
        search_results = self.search_provider.search(
            self.strategy_model.name,
            [indicator.name for indicator in self.strategy_model.indicators]
        )
        logger.info(f"Found {len(search_results)} results from web search.")

        # Step 3: Get a baseline confidence score from structural analysis.
        base_confidence = self._calculate_confidence(self.strategy_model)
        final_result = ValidationResult(is_valid=True, confidence_score=base_confidence, suggestions=[f"Web search found {len(search_results)} similar results."])

        # Step 4: If an LLM is available, use it to enhance the validation.
        if self.llm_provider:
            logger.info(f"Using {type(self.llm_provider).__name__} for LLM validation.")
            llm_result = self.llm_provider.validate_strategy(self.strategy_model)

            if not llm_result.is_valid:
                final_result.is_valid = False
                final_result.errors.extend(llm_result.errors)

            # Combine results: average the scores (70% weight to LLM) and merge lists
            final_result.confidence_score = (base_confidence * 0.3) + (llm_result.confidence_score * 0.7)
            final_result.suggestions.extend(llm_result.suggestions)
            final_result.warnings.extend(llm_result.warnings)

            logger.info(f"LLM validation merged. Final confidence: {final_result.confidence_score:.2f}")
        else:
            logger.warning("No LLM provider configured. Confidence score is based on structural analysis only.")

        return final_result

    def _structure_with_pydantic(self) -> TradingStrategy:
        """Converts the raw dictionary into Pydantic models."""
        entry_rules = [StrategyRule(condition=rule, action="ENTER") for rule in self.strategy_data.get("entry_rules", [])]
        exit_rules = [StrategyRule(condition=rule, action="EXIT") for rule in self.strategy_data.get("exit_rules", [])]
        indicators = [StrategyComponent(name=ind, description=f"{ind} Indicator") for ind in self.strategy_data.get("indicators", [])]
        risk_management = StrategyComponent(name="Risk Rules", description=" ".join(self.strategy_data.get("risk_management", [])))

        if not entry_rules:
            entry_rules.append(StrategyRule(condition="Default entry", action="ENTER"))
        if not exit_rules:
            exit_rules.append(StrategyRule(condition="Default exit", action="EXIT"))
        if not indicators:
            indicators.append(StrategyComponent(name="Price Action", description="Price Action"))

        return TradingStrategy(
            name=self.strategy_data.get("name", "Unnamed"),
            description=self.strategy_data.get("description", ""),
            timeframe=self.strategy_data.get("timeframes", ["1h"])[0],
            entry_rules=entry_rules,
            exit_rules=exit_rules,
            indicators=indicators,
            risk_management=risk_management,
            parameters=self.strategy_data.get("parameters", {})
        )

    def _calculate_confidence(self, strategy: TradingStrategy) -> float:
        """Calculates a simple confidence score if no LLM is used."""
        score = 0.5
        if len(strategy.indicators) > 1:
            score += 0.1
        if strategy.parameters:
            score += 0.1
        if "Default" not in strategy.entry_rules[0].condition:
            score += 0.15
        if "Default" not in strategy.exit_rules[0].condition:
            score += 0.15
        return min(score, 1.0)
