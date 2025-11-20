#!/usr/bin/env python3
"""
THE GOLDEN PYRAMID BOT - Startup Script
========================================

Entry point for The Golden Pyramid trading bot.

This bot implements a 3-step pyramiding strategy optimized for buying dips
and capturing momentum bounces in BTC and ETH.

BACKTEST RESULTS (Jan-Jun 2024):
- Total Return: +43.05%
- Starting Capital: $10,000
- Final Value: $14,304.96
- Total P&L: +$4,304.96
- Total Trades: 28
- Win Rate: 85.7% (24 wins, 4 losses)
- Max Drawdown: 11.34%
- Profit Factor: 12.29

Usage:
    python startup.py [config_path]

Author: Suhail Siyad
GitHub: https://github.com/Vulcan-byte-alt
Date: November 2025
"""

from __future__ import annotations

import sys
import os

# Import base infrastructure from base-bot-template
base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'

sys.path.insert(0, base_path)

# Import our strategy (this registers it)
import your_strategy

# Import base bot infrastructure
from universal_bot import UniversalBot


def main() -> None:
    """
    Main entry point for The Golden Pyramid Bot.

    Initializes the universal bot with velocity_churn strategy and starts trading.
    """
    config_path = sys.argv[1] if len(sys.argv) > 1 else None

    # Create bot instance
    bot = UniversalBot(config_path)

    # Print bot startup banner
    print("=" * 70)
    print("  THE GOLDEN PYRAMID - 3-Step Pyramiding Strategy")
    print("=" * 70)
    print(f"Bot ID:          {bot.config.bot_instance_id}")
    print(f"User ID:         {bot.config.user_id}")
    print(f"Strategy:        {bot.config.strategy.upper()}")
    print(f"Symbol:          {bot.config.symbol}")
    print(f"Exchange:        {bot.config.exchange}")
    print(f"Starting Cash:   ${bot.config.starting_cash:,.2f}")
    print("=" * 70)
    print("Bot initialized successfully. Starting trading...")
    print("=" * 70)
    print()

    # Start the bot
    bot.run()


if __name__ == "__main__":
    main()
