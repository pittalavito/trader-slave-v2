"""The pattern strategy, ported from the old trader-slave (BackTestPatternStrategyCommand, SignalUtils, PatternUtils).

At every cycle it looks for 16 chart patterns in the last 5-minute candles, keeps those whose breakout is
confirmed by the last close, and follows the newest one: bullish -> long, bearish -> short. The stop is a
fixed distance from the price; at the take profit the position closes only if the newest pattern no longer
confirms the trend. Three bugs of the old code are fixed (see `helpers/` and docs): the newest pattern is
really the newest, and falling wedge, pennant and double bottom have their own checks.
"""
