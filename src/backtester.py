import logging
from typing import Dict, Any
import backtrader as bt
import yfinance as yf

from .models import TradingStrategy

logger = logging.getLogger(__name__)

class _Strategy(bt.Strategy):
    """
    A generic backtrader strategy that will be configured by the
    parameters from the validated TradingStrategy model.
    """
    params = (
        ('ema_period', 20),
        ('rsi_period', 14),
        ('stop_loss_pct', 0.02),
        ('take_profit_pct', 0.04),
    )

    def __init__(self):
        self.ema = bt.indicators.EMA(period=self.params.ema_period)
        self.rsi = bt.indicators.RSI(period=self.params.rsi_period)
        self.order = None

    def next(self):
        if self.order:
            return  # An order is pending, do not send another

        if not self.position:  # Not in the market
            if self.rsi < 30 and self.data.close > self.ema:
                self.order = self.buy()
        else:  # In the market
            if self.rsi > 70:
                self.order = self.sell()

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return # Do nothing for these statuses

        if order.status in [order.Completed]:
            if order.isbuy():
                logger.info(f"BUY EXECUTED, Price: {order.executed.price:.2f}, Cost: {order.executed.value:.2f}")
            else: # Sell
                logger.info(f"SELL EXECUTED, Price: {order.executed.price:.2f}, Cost: {order.executed.value:.2f}")

        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            logger.warning(f"Order Canceled/Margin/Rejected: {order.getstatusname()}")

        self.order = None # Reset order status

class BacktestRunner:
    """
    Runs a backtest for a given strategy using historical data.
    """
    def __init__(self, strategy: TradingStrategy):
        if not isinstance(strategy, TradingStrategy):
            raise TypeError("A TradingStrategy model instance is required.")
        self.strategy = strategy
        self.results: Dict[str, Any] = {}

    def run(self, start_date='2023-01-01', end_date='2024-01-01', initial_cash=10000.0) -> Dict:
        """
        Executes the backtest.
        """
        logger.info(f"Running backtest for '{self.strategy.name}' from {start_date} to {end_date}...")

        cerebro = bt.Cerebro()

        # Add strategy with parameters from our model
        cerebro.addstrategy(_Strategy, **self.strategy.parameters)

        # Fetch data
        try:
            data = yf.download(
                self.strategy.symbols[0],
                start=start_date,
                end=end_date,
                interval=self.strategy.timeframe
            )
            if data.empty:
                raise ValueError("No data fetched for the given symbol and date range.")
        except Exception as e:
            logger.error(f"Could not download yfinance data: {e}")
            return {"error": str(e)}

        data_feed = bt.feeds.PandasData(dataname=data)
        cerebro.adddata(data_feed)
        cerebro.broker.setcash(initial_cash)
        cerebro.broker.setcommission(commission=0.001) # 0.1%

        # Add analyzers
        cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
        cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')

        try:
            results = cerebro.run()
            final_value = cerebro.broker.getvalue()

            # Extract analysis
            analysis = results[0].analyzers
            self.results = {
                "start_portfolio": initial_cash,
                "final_portfolio": final_value,
                "sharpe_ratio": analysis.sharpe.get_analysis().get('sharperatio', 0),
                "max_drawdown": analysis.drawdown.get_analysis().get('max', {}).get('drawdown', 0),
                "total_return_pct": analysis.returns.get_analysis().get('rtot', 0) * 100
            }
            logger.info(f"Backtest complete. Final portfolio value: {final_value:.2f}")
            self.save_results()
            return self.results

        except Exception as e:
            logger.error(f"Backtest execution failed: {e}")
            return {"error": str(e)}

    def save_results(self):
        """Saves backtest results to the database."""
        # This is a placeholder for saving results. A full implementation
        # would write the contents of self.results to the 'backtests' table.
        logger.info("Saving backtest results to the database (placeholder).")
