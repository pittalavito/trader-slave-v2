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
from collections.abc import Sequence
from datetime import UTC, datetime

import httpx
from sqlalchemy import select

from app.clients.binance.api import BinanceApi
from app.clients.binance.archive import BinanceArchive
from app.core.config import get_settings
from app.core.container import Container, build_container
from app.core.errors import AppError
from app.core.observability import configure_observability
from app.core.runtime import run_async
from app.core.security import Role
from app.core.types import MarketType, Symbol
from app.modules.market.models import AnomalyStatus, DataAnomaly
from app.modules.market.quality import QualityChecker
from app.modules.market.reader import MarketDataReader
from app.modules.market.service import MarketImporter
from app.modules.users.service import UserService

DEFAULT_SYMBOLS = ["SOL/USDT", "BTC/USDT", "ETH/USDT"]


async def run(args: argparse.Namespace) -> None:
    settings = get_settings()
    container = build_container(settings)
    quality = QualityChecker(container.session_factory, settings.quality_max_move, settings.quality_max_range)
    try:
        if args.command == "create-user":
            password = getpass.getpass("Password: ")
            if getpass.getpass("Repeat password: ") != password:
                raise SystemExit("Error: the two passwords are different")
            user = await UserService(container.session_factory, container.passwords).create(args.email, password, Role(args.role))
            print(f"User #{user.id} {user.email} created with role {user.role.value}")
        elif args.command == "import":
            await _import(args, container, quality)
        elif args.command == "summary":
            for row in await MarketDataReader(container.session_factory).summary():
                period = f"{row.first_time:%Y-%m-%d} -> {row.last_time:%Y-%m-%d %H:%M}" if row.first_time and row.last_time else "no data"
                print(
                    f"#{row.market_id} {row.source} {row.market_type.value} {row.symbol}: {period}, {row.candles} candles, "
                    f"to review: {row.gaps_to_review} gaps, {row.suspicious_to_review} suspicious"
                )
        elif args.command == "anomalies":
            async with container.session_factory() as session:
                query = select(DataAnomaly).where(DataAnomaly.status == AnomalyStatus(args.status)).order_by(DataAnomaly.start_time)
                for a in await session.scalars(query.limit(args.limit)):
                    print(f"#{a.id} market {a.market_id} {a.kind.value} {a.start_time:%Y-%m-%d %H:%M} -> {a.end_time:%H:%M} {a.details}")
        elif args.command == "decide":
            await quality.decide(args.anomaly_id, AnomalyStatus(args.status), args.note)
            print(f"Anomaly #{args.anomaly_id}: {args.status}")
    finally:
        await container.close()


async def _import(args: argparse.Namespace, container: Container, quality: QualityChecker) -> None:
    start = datetime.fromisoformat(args.since).replace(tzinfo=UTC)
    imported: set[tuple[str, MarketType]] = set()
    async with httpx.AsyncClient(timeout=60) as http:
        api = BinanceApi()
        importer = MarketImporter(container.session_factory, BinanceArchive(http), api, container.clock)
        try:
            for value in args.symbol or DEFAULT_SYMBOLS:
                symbol = Symbol.parse(value)
                for market_type in [MarketType(args.type)] if args.type else list(MarketType):
                    written = await importer.import_history(symbol, market_type, start)
                    imported.add((str(symbol), market_type))
                    print(f"{symbol} {market_type.value}: {written} candles written")
        finally:
            await api.close()
    # Quality checks only on the markets just imported.
    for row in await MarketDataReader(container.session_factory).summary():
        if row.source != api.source or (row.symbol, row.market_type) not in imported:
            continue
        found = await quality.check(row.market_id, start, container.clock.now())
        print(f"{row.symbol} {row.market_type.value}: {found} new anomalies")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Terminal commands")
    commands = parser.add_subparsers(dest="command", required=True)
    create_user = commands.add_parser("create-user", help="create a user; the password is asked on screen")
    create_user.add_argument("--email", required=True)
    create_user.add_argument("--role", required=True, choices=[r.value for r in Role])
    imp = commands.add_parser("import", help="download history from Binance, then run the quality checks")
    imp.add_argument("--since", required=True, help="start date, e.g. 2021-12-01 (UTC)")
    imp.add_argument("--symbol", action="append", help="e.g. BTC/USDT, repeatable; default SOL, BTC, ETH")
    imp.add_argument("--type", choices=[t.value for t in MarketType], help="default: both")
    commands.add_parser("summary", help="period, candles and anomalies to review for each market")
    anomalies = commands.add_parser("anomalies", help="list anomalies")
    anomalies.add_argument("--status", default=AnomalyStatus.TO_REVIEW.value, choices=[s.value for s in AnomalyStatus])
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
