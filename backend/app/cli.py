"""Commands from the terminal. Thin shell over the services: the API calls the same ones.

uv run python -m app.cli create-user --email admin@example.com --role admin   # asks for the password

uv run python -m app.cli import --since 2021-12-01                 # SOL, BTC, ETH, spot and perpetual
uv run python -m app.cli import --symbol BTC/USDT --type perpetual --since 2021-12-01
uv run python -m app.cli summary
uv run python -m app.cli anomalies
uv run python -m app.cli decide 12 filled "Exchange maintenance"
"""

import argparse
import getpass
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, datetime

import httpx

from app.clients.binance.api import BinanceApi
from app.clients.binance.archive import BinanceArchive
from app.core.config import get_settings
from app.core.container import Container, build_container
from app.core.errors import AppError
from app.core.observability import configure_observability
from app.core.runtime import run_async
from app.core.security import Role
from app.core.types import MarketType, Period, Symbol
from app.modules.market.repositories.models.query_params import QualityThresholds
from app.modules.market.repositories.models.tables import AnomalyStatus
from app.modules.market.services.import_service import MarketImporter
from app.modules.market.services.quality_service import QualityChecker
from app.modules.market.services.reader_service import MarketDataReader
from app.modules.users.services.user_service import UserService

DEFAULT_SYMBOLS = ["SOL/USDT", "BTC/USDT", "ETH/USDT"]
HTTP_TIMEOUT_SECONDS = 60  # one monthly archive file can take a while to download


CommandHandler = Callable[[argparse.Namespace, Container], Awaitable[None]]


async def run(args: argparse.Namespace) -> None:
    """Runs one terminal command with a fresh container, closed at the end."""
    container = build_container(get_settings())
    try:
        await COMMANDS[args.command](args, container)
    finally:
        await container.close()


async def _create_user(args: argparse.Namespace, container: Container) -> None:
    password = getpass.getpass("Password: ")
    if getpass.getpass("Repeat password: ") != password:
        raise SystemExit("Error: the two passwords are different")
    user = await UserService(container.session_factory, container.passwords).create(args.email, password, Role(args.role))
    print(f"User #{user.id} {user.email} created with role {user.role.value}")


async def _import(args: argparse.Namespace, container: Container) -> None:
    start = datetime.fromisoformat(args.since).replace(tzinfo=UTC)
    imported_markets = await _download(args, container, start)
    # Quality checks only on the markets just imported.
    quality = _quality_checker(container)
    for summary in await MarketDataReader(container.session_factory).summary():
        if (summary.source, summary.symbol, summary.market_type) not in imported_markets:
            continue
        found = await quality.check(summary.market_id, Period(start, container.clock.now()))
        print(f"{summary.symbol} {summary.market_type.value}: {found} new anomalies")


async def _download(args: argparse.Namespace, container: Container, start: datetime) -> set[tuple[str, str, MarketType]]:
    """Downloads the requested markets from Binance; returns (source, symbol, type) of each one."""
    market_types = [MarketType(args.type)] if args.type else list(MarketType)
    imported_markets: set[tuple[str, str, MarketType]] = set()
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as http:
        api = BinanceApi()
        importer = MarketImporter(container.session_factory, BinanceArchive(http), api, container.clock)
        try:
            for symbol in [Symbol.parse(value) for value in args.symbol or DEFAULT_SYMBOLS]:
                for market_type in market_types:
                    written = await importer.import_history(symbol, market_type, start)
                    imported_markets.add((api.source, str(symbol), market_type))
                    print(f"{symbol} {market_type.value}: {written} candles written")
        finally:
            await api.close()
    return imported_markets


async def _summary(_: argparse.Namespace, container: Container) -> None:
    for summary in await MarketDataReader(container.session_factory).summary():
        has_data = summary.first_time is not None and summary.last_time is not None
        period = f"{summary.first_time:%Y-%m-%d} -> {summary.last_time:%Y-%m-%d %H:%M}" if has_data else "no data"
        print(
            f"#{summary.market_id} {summary.source} {summary.market_type.value} {summary.symbol}: {period}, {summary.candles} candles, "
            f"to review: {summary.gaps_to_review} gaps, {summary.suspicious_to_review} suspicious"
        )


async def _anomalies(args: argparse.Namespace, container: Container) -> None:
    for anomaly in await _quality_checker(container).list_anomalies(AnomalyStatus(args.status), args.limit):
        period = f"{anomaly.start_time:%Y-%m-%d %H:%M} -> {anomaly.end_time:%H:%M}"
        print(f"#{anomaly.id} market {anomaly.market_id} {anomaly.kind.value} {period} {anomaly.details}")


async def _decide(args: argparse.Namespace, container: Container) -> None:
    await _quality_checker(container).decide(args.anomaly_id, AnomalyStatus(args.status), args.note)
    print(f"Anomaly #{args.anomaly_id}: {args.status}")


def _quality_checker(container: Container) -> QualityChecker:
    settings = container.settings
    thresholds = QualityThresholds(max_move=settings.quality_max_move, max_range=settings.quality_max_range)
    return QualityChecker(container.session_factory, thresholds)


COMMANDS: dict[str, CommandHandler] = {
    "create-user": _create_user,
    "import": _import,
    "summary": _summary,
    "anomalies": _anomalies,
    "decide": _decide,
}


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Terminal commands")
    commands = parser.add_subparsers(dest="command", required=True)
    create_user = commands.add_parser("create-user", help="create a user; the password is asked on screen")
    create_user.add_argument("--email", required=True)
    create_user.add_argument("--role", required=True, choices=[role.value for role in Role])
    imp = commands.add_parser("import", help="download history from Binance, then run the quality checks")
    imp.add_argument("--since", required=True, help="start date, e.g. 2021-12-01 (UTC)")
    imp.add_argument("--symbol", action="append", help="e.g. BTC/USDT, repeatable; default SOL, BTC, ETH")
    imp.add_argument("--type", choices=[t.value for t in MarketType], help="default: both")
    commands.add_parser("summary", help="period, candles and anomalies to review for each market")
    anomalies = commands.add_parser("anomalies", help="list anomalies")
    anomalies.add_argument("--status", default=AnomalyStatus.TO_REVIEW.value, choices=[status.value for status in AnomalyStatus])
    anomalies.add_argument("--limit", type=int, default=50)
    decide = commands.add_parser("decide", help="record the decision on an anomaly")
    decide.add_argument("anomaly_id", type=int)
    decide.add_argument("status", choices=[AnomalyStatus.FILLED.value, AnomalyStatus.KEPT.value])
    decide.add_argument("note")
    return parser.parse_args(argv)


def main() -> None:
    settings = get_settings()
    configure_observability(level="WARNING", json_logs=settings.is_production, otel_console=False)
    try:
        run_async(run(parse_args()))
    except AppError as exc:
        raise SystemExit(f"Error: {exc.message} {exc.details}") from exc


if __name__ == "__main__":
    main()
