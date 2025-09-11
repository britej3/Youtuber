import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field

# It's good practice for modules to have their own logger
logger = logging.getLogger(__name__)

class StrategyRule(BaseModel):
    """
    A Pydantic model to represent a single rule (e.g., entry or exit condition)
    within a trading strategy.
    """
    condition: str = Field(..., min_length=5, description="The condition that triggers the rule.")
    action: str = Field(..., description="The action to take (e.g., 'BUY', 'SELL').")
    confidence: float = Field(default=0.5, ge=0, le=1, description="The confidence score of the extraction.")

class StrategyComponent(BaseModel):
    """
    A Pydantic model for a component of a strategy, such as an indicator
    or a risk management rule.
    """
    name: str = Field(..., description="The name of the component (e.g., 'RSI', 'Stop Loss').")
    description: str = Field(..., description="A description of the component.")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the component (e.g., {'period': 14}).")
    confidence: float = Field(default=0.5, ge=0, le=1, description="The confidence score of the extraction.")

class ValidationResult(BaseModel):
    """
    A Pydantic model to hold the results of a strategy validation process.
    """
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0, le=1)
    suggestions: List[str] = Field(default_factory=list)

class TradingStrategy(BaseModel):
    """
    The main Pydantic model representing a complete, structured trading strategy.
    """
    name: str = Field(..., description="The name of the trading strategy.")
    description: str = Field(..., description="A detailed description of the strategy.")
    timeframe: str = Field(..., pattern=r'^(1m|3m|5m|15m|30m|1h|2h|4h|6h|8h|12h|1d|3d|1w|1M)$', description="The timeframe for the strategy (e.g., '1h', '4h').")
    symbols: List[str] = Field(default=["BTCUSDT"], description="A list of symbols the strategy applies to.")
    entry_rules: List[StrategyRule] = Field(..., min_items=1, description="A list of rules for entering a position.")
    exit_rules: List[StrategyRule] = Field(..., min_items=1, description="A list of rules for exiting a position.")
    risk_management: StrategyComponent
    indicators: List[StrategyComponent] = Field(..., min_items=1, description="A list of technical indicators used.")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="A dictionary of strategy parameters.")
    confidence_score: float = Field(default=0.0, ge=0, le=1, description="The overall confidence score of the strategy's validity.")
