from collections import deque
from enum import Enum
import time
from typing import Deque, Dict

class Side(Enum):
    BUY = 0
    SELL = 1

class Ticker(Enum):
    ETH = 0
    BTC = 1
    LTC = 2

def place_market_order(side: Side, ticker: Ticker, quantity: float) -> bool:
    """Place a market order - DO NOT MODIFY

    Parameters
    ----------
    side
        Side of order to place (Side.BUY or Side.SELL)
    ticker
        Ticker of order to place (Ticker.ETH, Ticker.BTC, or "LTC")
    quantity
        Volume of order to place
    """
    return True

def place_limit_order(side: Side, ticker: Ticker, quantity: float, price: float, ioc: bool = False) -> int:
    """Place a limit order - DO NOT MODIFY

    Parameters
    ----------
    side
        Side of order to place (Side.BUY or Side.SELL)
    ticker
        Ticker of order to place (Ticker.ETH, Ticker.BTC, or "LTC")
    quantity
        Volume of order to place
    price
        Price of order to place

    Returns
    -------
    order_id
    """
    return 0

def cancel_order(ticker: Ticker, order_id: int) -> bool:
    """Place a limit order - DO NOT MODIFY
    Parameters
    ----------
    ticker
        Ticker of order to place (Ticker.ETH, Ticker.BTC, or "LTC")
    order_id
        order_id returned by place_limit_order
    """
    return True

# You can use print() and view the logs after sandbox run has completed
# Might help for debugging
class Strategy:
    """
    Triple EMA Crossover Strategy:

    - Short, Medium, and Long EMAs per ticker
    - Buy when short EMA crosses above long EMA AND medium EMA confirms trend
    - Sell when short EMA crosses below long EMA OR medium EMA confirms reversal
    - Market orders with cooldown and position tracking
    """

    def __init__(
        self,
        short_window: int = 3,
        medium_window: int = 5,
        long_window: int = 10,
        order_quantity: float = 0.01,
        trade_cooldown_seconds: float = 0.0,  # zero for sandbox
    ):
        self.short_window = short_window
        self.medium_window = medium_window
        self.long_window = long_window
        self.order_quantity = order_quantity
        self.trade_cooldown_seconds = trade_cooldown_seconds

        # Price history
        self.prices: Dict[Ticker, Deque[float]] = {
            Ticker.ETH: deque(maxlen=long_window * 3),
            Ticker.BTC: deque(maxlen=long_window * 3),
            Ticker.LTC: deque(maxlen=long_window * 3),
        }

        # EMAs
        self.short_ema: Dict[Ticker, float] = {Ticker.ETH: None, Ticker.BTC: None, Ticker.LTC: None}
        self.medium_ema: Dict[Ticker, float] = {Ticker.ETH: None, Ticker.BTC: None, Ticker.LTC: None}
        self.long_ema: Dict[Ticker, float] = {Ticker.ETH: None, Ticker.BTC: None, Ticker.LTC: None}

        # Previous EMAs for cross detection
        self.prev_short_ema: Dict[Ticker, float] = {Ticker.ETH: None, Ticker.BTC: None, Ticker.LTC: None}
        self.prev_medium_ema: Dict[Ticker, float] = {Ticker.ETH: None, Ticker.BTC: None, Ticker.LTC: None}
        self.prev_long_ema: Dict[Ticker, float] = {Ticker.ETH: None, Ticker.BTC: None, Ticker.LTC: None}

        # Positions & capital
        self.position: Dict[Ticker, float] = {Ticker.ETH: 0.0, Ticker.BTC: 0.0, Ticker.LTC: 0.0}
        self.capital_remaining: float = 0.0
        self.last_trade_time: Dict[Ticker, float] = {Ticker.ETH: 0.0, Ticker.BTC: 0.0, Ticker.LTC: 0.0}

        # EMA smoothing
        self.alpha_short = 2 / (short_window + 1)
        self.alpha_medium = 2 / (medium_window + 1)
        self.alpha_long = 2 / (long_window + 1)

    # ---------- EMA update ----------
    def _update_emas(self, ticker: Ticker, price: float):
        # Short EMA
        if self.short_ema[ticker] is None:
            self.short_ema[ticker] = price
            self.prev_short_ema[ticker] = price
        else:
            self.prev_short_ema[ticker] = self.short_ema[ticker]
            self.short_ema[ticker] = self.alpha_short * price + (1 - self.alpha_short) * self.short_ema[ticker]

        # Medium EMA
        if self.medium_ema[ticker] is None:
            self.medium_ema[ticker] = price
            self.prev_medium_ema[ticker] = price
        else:
            self.prev_medium_ema[ticker] = self.medium_ema[ticker]
            self.medium_ema[ticker] = self.alpha_medium * price + (1 - self.alpha_medium) * self.medium_ema[ticker]

        # Long EMA
        if self.long_ema[ticker] is None:
            self.long_ema[ticker] = price
            self.prev_long_ema[ticker] = price
        else:
            self.prev_long_ema[ticker] = self.long_ema[ticker]
            self.long_ema[ticker] = self.alpha_long * price + (1 - self.alpha_long) * self.long_ema[ticker]

    # ---------- Crossover check ----------
    def _check_crossover_and_trade(self, ticker: Ticker):
        s = self.short_ema[ticker]
        m = self.medium_ema[ticker]
        l = self.long_ema[ticker]
        ps = self.prev_short_ema[ticker]
        pm = self.prev_medium_ema[ticker]
        pl = self.prev_long_ema[ticker]

        if None in [s, m, l, ps, pm, pl]:
            return

        if (time.time() - self.last_trade_time[ticker]) < self.trade_cooldown_seconds:
            return

        # Bullish signal: short crosses above long AND medium > long
        if ps <= pl and s > l and m > l and self.position[ticker] <= 0:
            qty = self.order_quantity
            if place_market_order(Side.BUY, ticker, qty):
                self.position[ticker] += qty
                self.last_trade_time[ticker] = time.time()
                print(f"[{ticker.name}] BUY: short={s:.2f}, med={m:.2f}, long={l:.2f}, qty={qty}")

        # Bearish signal: short crosses below long OR medium < long
        elif (ps >= pl and s < l) or (m < l and self.position[ticker] > 0):
            qty = self.position[ticker]
            if place_market_order(Side.SELL, ticker, qty):
                self.position[ticker] = 0.0
                self.last_trade_time[ticker] = time.time()
                print(f"[{ticker.name}] SELL: short={s:.2f}, med={m:.2f}, long={l:.2f}, qty={qty}")

    # ---------- Event handlers ----------
    def on_trade_update(self, ticker: Ticker, side: Side, quantity: float, price: float) -> None:
        if price > 0:
            self.prices[ticker].append(price)
            self._update_emas(ticker, price)
            self._check_crossover_and_trade(ticker)

    def on_orderbook_update(self, ticker: Ticker, side: Side, quantity: float, price: float) -> None:
        if price > 0:
            self.prices[ticker].append(price)
            self._update_emas(ticker, price)
            self._check_crossover_and_trade(ticker)

    def on_account_update(self, ticker: Ticker, side: Side, price: float, quantity: float, capital_remaining: float) -> None:
        self.capital_remaining = capital_remaining
        if side == Side.BUY:
            self.position[ticker] += quantity
        else:
            self.position[ticker] -= quantity
            if abs(self.position[ticker]) < 1e-9:
                self.position[ticker] = 0.0
        print(f"[{ticker.name}] Account update: side={side.name}, qty={quantity}, pos={self.position[ticker]:.8f}, capital={capital_remaining:.2f}")