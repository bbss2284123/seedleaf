"""Pacifica 볼륨 파밍 봇 실행 스크립트.

API 키는 환경변수로 주입한다 (.env.example 참고). 사용법:

    cp .env.example .env   # 값 채워넣기
    export $(grep -v '^#' .env | xargs)
    python run_volume_farmer.py
"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
from decimal import Decimal

from multiperpdex import create_exchange
from multiperpdex.strategies import VolumeFarmer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("run_volume_farmer")


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"환경변수 {name}가 설정되지 않았습니다. .env.example을 참고하세요.")
    return value


def _env_decimal(name: str, default: str) -> Decimal:
    return Decimal(os.environ.get(name, default))


async def main() -> None:
    credentials = {
        "public_key": _require_env("PACIFICA_PUBLIC_KEY"),
        "agent_public_key": _require_env("PACIFICA_AGENT_PUBLIC_KEY"),
        "agent_private_key": _require_env("PACIFICA_AGENT_PRIVATE_KEY"),
    }

    exchange = create_exchange("pacifica", credentials)

    farmer = VolumeFarmer(
        exchange=exchange,
        symbol=os.environ.get("VOLUME_FARMER_SYMBOL", "BTC"),
        order_size_min=_env_decimal("VOLUME_FARMER_ORDER_SIZE_MIN", "100"),
        order_size_max=_env_decimal("VOLUME_FARMER_ORDER_SIZE_MAX", "200"),
        cycle_interval=float(os.environ.get("VOLUME_FARMER_CYCLE_INTERVAL", "60")),
        daily_cost_limit=_env_decimal("VOLUME_FARMER_DAILY_COST_LIMIT", "50"),
        taker_fee_percent=_env_decimal("VOLUME_FARMER_TAKER_FEE_PERCENT", "0.05"),
    )

    loop = asyncio.get_running_loop()
    run_task = asyncio.create_task(farmer.run())

    def _request_shutdown() -> None:
        logger.warning("종료 신호를 받았습니다. 포지션을 정리하고 종료합니다.")
        run_task.cancel()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _request_shutdown)
        except NotImplementedError:
            pass

    try:
        await run_task
    except asyncio.CancelledError:
        await farmer.close_all_positions()
    finally:
        await exchange.close()


if __name__ == "__main__":
    asyncio.run(main())
