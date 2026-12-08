"""Hand-made price series shared by the pattern tests: each value is a close, high = close + 0.1 and low = close - 0.1."""

# Lows at bars 3 and 9 (11 and 11.05), highest bar between them is 6, last close breaks out above it.
DOUBLE_BOTTOM = (14, 13, 12, 11, 12, 13, 14, 13, 12, 11.05, 12, 13, 14, 16)
# The same, upside down: highs at 3 and 9, lowest bar between them is 6, last close breaks out below it.
DOUBLE_TOP = tuple(30 - close for close in DOUBLE_BOTTOM)
