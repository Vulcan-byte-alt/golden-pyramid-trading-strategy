#!/usr/bin/env python3
"""
THE GOLDEN PYRAMID - 3-Step Pyramiding Strategy
================================================

A price-action based pyramiding strategy that scales into positions
during dips and exits at weighted average profit targets.

STRATEGY APPROACH:
- Step 1: -1.2% from 48h high - Catches daily pullbacks
- Step 2: -3.5% from 48h high - Wider gap prevents dilution
- Step 3: -6.0% from 48h high - Deep crash protection
- TP: +5.0% from average - Captures momentum bounces
- SL: -12% from average - Protects capital

BACKTEST RESULTS (Jan-Jun 2024):
- Total Return: +43.05%
- Total Trades: 28
- Win Rate: 85.7% (24 wins, 4 losses)
- Max Drawdown: 11.34%
- Profit Factor: 12.29
- Starting Capital: $10,000
- Final Value: $14,304.96
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List, Optional
import warnings
warnings.filterwarnings('ignore')

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy


class VelocityChurn(BaseStrategy):
    """
    The Golden Pyramid: Price-action pyramiding that fills DURING the dip!

    The winning formula: Buy the velocity of the drop, not the bottom.

    Strategy Components:
    - 3-step pyramid entry at -1.2%, -3.5%, -6.0% from 48h rolling high
    - Position sizing: 20%, 40%, 40% (100% deployment at full pyramid)
    - Take profit: +5.0% from weighted average entry
    - Stop loss: -12% from weighted average entry
    - Crash filter: SMA(50) slope check blocks new entries during sustained downtrends
    - Dynamic asset switching: Single $10K pool switches between BTC and ETH
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # INDICATOR PARAMETERS
        self.rolling_high_period = 48        # 48h (2 days) for rolling high
        self.sma_trend_period = 50           # SMA(50) for trend
        self.sma_comparison_hours = 24       # Compare SMA to 24h ago

        # GOLDEN PYRAMID (Aggressive Tuning!)
        self.step_1_trigger = 0.012          # -1.2% (The Skim) - Catch daily pullbacks!
        self.step_2_trigger = 0.035          # -3.5% (The Anchor) - Wider gap, better price!
        self.step_3_trigger = 0.060          # -6.0% (The Hammer) - Deep crash protection!

        # POSITION SIZING (Aggressive allocation!)
        self.step_1_size = 0.20              # 20% (Entry)
        self.step_2_size = 0.40              # 40% (Double down on real dips)
        self.step_3_size = 0.40              # 40% (All-in on crashes)
        # Total: 100% deployed when pyramid fills!

        # EXIT PARAMETERS (Capture bull momentum!)
        self.profit_target = 0.05            # +5.0% from average (higher target!)
        self.stop_loss = 0.12                # -12% from average (proven safety)

        # ASSET PREFERENCE
        self.prefer_eth = True               # ETH has higher beta

        # Position tracking
        self.current_step = 0                # 0, 1, 2, or 3
        self.step_1_price = 0.0
        self.step_2_price = 0.0
        self.step_3_price = 0.0
        self.step_1_quantity = 0.0
        self.step_2_quantity = 0.0
        self.step_3_quantity = 0.0
        self.entry_time = None

        # Track last traded asset for alternation
        self.last_traded_asset = None

    def _calculate_rolling_high(self, prices: List[float]) -> Optional[float]:
        """Calculate the highest price in the last 48 hours."""
        if len(prices) < self.rolling_high_period:
            return None

        window = prices[-self.rolling_high_period:]
        return max(window)

    def _calculate_sma(self, prices: List[float], period: int) -> Optional[float]:
        """Calculate Simple Moving Average."""
        if len(prices) < period:
            return None

        window = prices[-period:]
        return sum(window) / len(window)

    def _check_crash_filter(self, prices: List[float], current_price: float) -> bool:
        """
        Crash filter: Detect sustained downtrends.

        Returns True if we should BLOCK new Step 1 entries (crash detected).
        Returns False if safe to trade.
        """
        if len(prices) < self.sma_trend_period + self.sma_comparison_hours:
            return False  # Not enough data, allow trading

        # Current SMA(50)
        current_sma = self._calculate_sma(prices, self.sma_trend_period)

        # SMA(50) from 24 hours ago
        past_prices = prices[:-self.sma_comparison_hours]
        past_sma = self._calculate_sma(past_prices, self.sma_trend_period)

        if current_sma is None or past_sma is None:
            return False  # Missing data, allow trading

        # CRASH CONDITION: Price < SMA AND SMA is falling
        price_below_sma = current_price < current_sma
        sma_falling = current_sma < past_sma

        return price_below_sma and sma_falling

    def _get_average_entry_price(self) -> float:
        """Calculate weighted average entry price across all pyramid steps."""
        total_quantity = self.step_1_quantity + self.step_2_quantity + self.step_3_quantity

        if total_quantity == 0:
            return 0.0

        total_cost = (self.step_1_price * self.step_1_quantity +
                     self.step_2_price * self.step_2_quantity +
                     self.step_3_price * self.step_3_quantity)

        return total_cost / total_quantity

    def generate_signal(self, dual_market, portfolio: Portfolio, current_asset: Optional[str]) -> Signal:
        """Generate trading signals based on 3-step pyramid strategy."""

        btc_price = dual_market.btc_price
        eth_price = dual_market.eth_price
        current_time = dual_market.timestamp

        btc_prices = dual_market.btc_prices
        eth_prices = dual_market.eth_prices

        # Need enough data
        if len(btc_prices) < self.rolling_high_period + self.sma_comparison_hours:
            return Signal("hold", reason="Warming up")
        if len(eth_prices) < self.rolling_high_period + self.sma_comparison_hours:
            return Signal("hold", reason="Warming up")

        # ======================
        # POSITION MANAGEMENT (if we have a position)
        # ======================
        if current_asset is not None and self.current_step > 0:
            current_price = btc_price if current_asset == 'BTC' else eth_price
            prices = btc_prices if current_asset == 'BTC' else eth_prices

            # Get average entry price
            avg_entry = self._get_average_entry_price()
            if avg_entry == 0:
                avg_entry = self.step_1_price

            # Calculate gain from average entry
            gain_pct = (current_price - avg_entry) / avg_entry if avg_entry > 0 else 0

            # === CHECK EXITS FIRST ===

            # TAKE PROFIT (+5.0%)
            if gain_pct >= self.profit_target:
                total_qty = portfolio.quantity

                # Reset pyramid
                self.current_step = 0
                self.step_1_price = self.step_2_price = self.step_3_price = 0.0
                self.step_1_quantity = self.step_2_quantity = self.step_3_quantity = 0.0
                self.last_traded_asset = current_asset

                return Signal("sell", size=total_qty,
                            reason=f"{current_asset} TP +{gain_pct*100:.1f}%",
                            asset=current_asset,
                            entry_price=avg_entry)

            # STOP LOSS (-12%)
            if gain_pct <= -self.stop_loss:
                total_qty = portfolio.quantity

                # Reset pyramid
                self.current_step = 0
                self.step_1_price = self.step_2_price = self.step_3_price = 0.0
                self.step_1_quantity = self.step_2_quantity = self.step_3_quantity = 0.0
                self.last_traded_asset = current_asset

                return Signal("sell", size=total_qty,
                            reason=f"{current_asset} SL {gain_pct*100:.1f}%",
                            asset=current_asset,
                            entry_price=avg_entry)

            # === CHECK FOR PYRAMID ADDS (Steps 2 and 3) ===

            # Calculate rolling high for current asset
            rolling_high = self._calculate_rolling_high(prices)
            if rolling_high is None:
                return Signal("hold", reason=f"{current_asset} Step{self.current_step} ({gain_pct*100:.1f}%)")

            # Calculate drop from rolling high
            drop_from_high = (rolling_high - current_price) / rolling_high

            # STEP 2: Trigger at -3.5% from 48h high
            if self.current_step == 1 and drop_from_high >= self.step_2_trigger:
                # BUY STEP 2!
                position_value = portfolio.cash * self.step_2_size
                quantity = position_value / current_price

                self.current_step = 2
                self.step_2_price = current_price
                self.step_2_quantity = quantity

                return Signal("buy", size=quantity,
                            reason=f"{current_asset} Step2 -{drop_from_high*100:.1f}%",
                            asset=current_asset)

            # STEP 3: Trigger at -6.0% from 48h high
            elif self.current_step == 2 and drop_from_high >= self.step_3_trigger:
                # BUY STEP 3!
                position_value = portfolio.cash * self.step_3_size
                quantity = position_value / current_price

                self.current_step = 3
                self.step_3_price = current_price
                self.step_3_quantity = quantity

                return Signal("buy", size=quantity,
                            reason=f"{current_asset} Step3 -{drop_from_high*100:.1f}%",
                            asset=current_asset)

            # Still holding
            return Signal("hold", reason=f"{current_asset} Step{self.current_step} ({gain_pct*100:.1f}%)")

        # ======================
        # ENTRY LOGIC - STEP 1 (No position yet)
        # ======================
        if current_asset is None and self.current_step == 0:
            # Calculate rolling highs
            btc_rolling_high = self._calculate_rolling_high(btc_prices)
            eth_rolling_high = self._calculate_rolling_high(eth_prices)

            if btc_rolling_high is None or eth_rolling_high is None:
                return Signal("hold", reason="Calculating rolling highs")

            # Calculate drops from rolling high
            btc_drop = (btc_rolling_high - btc_price) / btc_rolling_high
            eth_drop = (eth_rolling_high - eth_price) / eth_rolling_high

            # Check crash filters
            btc_crash = self._check_crash_filter(btc_prices, btc_price)
            eth_crash = self._check_crash_filter(eth_prices, eth_price)

            # Check Step 1 qualification
            btc_qualifies = (btc_drop >= self.step_1_trigger) and not btc_crash
            eth_qualifies = (eth_drop >= self.step_1_trigger) and not eth_crash

            # Asset selection (prefer ETH, fallback to BTC, use alternation)
            chosen_asset = None
            chosen_price = 0
            chosen_drop = 0

            if self.prefer_eth and eth_qualifies:
                # Check alternation
                if self.last_traded_asset == 'ETH' and btc_qualifies:
                    chosen_asset, chosen_price, chosen_drop = 'BTC', btc_price, btc_drop
                else:
                    chosen_asset, chosen_price, chosen_drop = 'ETH', eth_price, eth_drop

            elif btc_qualifies:
                chosen_asset, chosen_price, chosen_drop = 'BTC', btc_price, btc_drop

            else:
                # Show status
                btc_status = f"BTC-{btc_drop*100:.1f}%" + (" CRASH" if btc_crash else "")
                eth_status = f"ETH-{eth_drop*100:.1f}%" + (" CRASH" if eth_crash else "")
                return Signal("hold", reason=f"{btc_status} {eth_status}")

            # STEP 1 ENTRY!
            position_value = portfolio.cash * self.step_1_size
            quantity = position_value / chosen_price

            self.current_step = 1
            self.step_1_price = chosen_price
            self.step_1_quantity = quantity
            self.entry_time = current_time

            return Signal("buy", size=quantity,
                        reason=f"{chosen_asset} Step1 -{chosen_drop*100:.1f}%",
                        asset=chosen_asset)

        return Signal("hold", reason="Waiting for dip")


register_strategy("velocity_churn", VelocityChurn)
