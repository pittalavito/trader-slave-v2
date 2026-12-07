# Engine

The engine runs strategies. The folders follow the engine layers; the ways of launching it live in `modes/`.

```
engine/
├── interfaces.py      the interface of every layer (Strategy, RiskLayer, ExecutionLayer...)
├── cycle.py           one cycle of one strategy, at the close of a candle of its timeframe
├── models/            data shared by the whole engine
│   ├── enums.py       fixed choices: DirectionType, OrderType, EventType...
│   ├── decisions.py   what a strategy receives at each cycle and what it answers; what the layers decide
│   ├── market.py      candles, funding, what a strategy sees of a market
│   ├── events.py      the facts written in the run log
│   └── cycle_models.py which strategy a cycle runs and the layers it uses
├── market_data/       market data layer: the closed candles each strategy asked for
│   ├── series.py      longer timeframes built from 1-minute candles
│   └── backtest.py    candles of a backtest, kept in memory while the minutes go by
├── risk/              risk and sizing layers, set by people, never by a strategy
│   ├── models/risk_models.py  the numbers (risk per trade, leverage, brakes)
│   ├── interfaces.py  what the brakes read from the portfolio
│   ├── limits.py      checks on the numbers
│   ├── brakes.py      daily loss and max open positions: they block new entries
│   ├── sizing.py      how much to buy or sell, from the stop
│   └── margin.py      isolated margin and liquidation price
├── execution/         execution and portfolio layers
│   └── simulated/     orders filled on 1-minute candles (backtest and simulation); data in models/book_models.py
└── modes/             how the engine is launched
    ├── backtest/      the same cycle, minute by minute on stored candles (interfaces.py: candles, progress, stop)
    ├── simulation/    24/7 simulation (later)
    └── live/          real money (later)
```

The engine is closed: it imports only itself and the shared values, ids and enums (`app/core/models`), errors and logs of `app/core`
(checked by `tests/test_architecture.py`). The commands the engine understands (start, stop, emergency) live
in `app/modules/engine_commands`, with their table.

The strategies (signal layer) and the list of known strategies live in `app/modules/strategies/`.
Run tables and their repositories live in `app/modules/engine_runs/`.

## One cycle

At the close of a candle of its timeframe, a strategy gets its candles and open positions
(`models/decisions.py`) and answers with exits, stop moves and entries. `cycle.py` then, in this order:

1. sends the exits to execution;
2. moves stops, only toward less risk;
3. passes each entry through the engine rules, the brakes (`risk/brakes.py`) and the sizing
   (`risk/sizing.py`), then sends it to execution.

The cycle is the same in every mode: a mode only chooses the layers (stored or live candles,
simulated or real execution).

## Where to start reading

1. `models/decisions.py` and `interfaces.py`: what goes in and out.
2. `cycle.py`: the order of the steps.
3. `modes/backtest/runner.py`: how a mode drives the cycle minute by minute.

The reasons behind each choice are in the engine design document, table "Costruzione".
