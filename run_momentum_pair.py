"""모멘텀 페어 트레이딩 봇 실행 스크립트 (Pacifica 전용, config.yaml 기반).

전략 파라미터(코인, 레버리지, DCA 설정, 익절/손절 기준 등)는 전부 config.yaml의
strategy 섹션에서 읽는다 - 코드에 하드코딩된 값이 없으므로 값을 바꿀 때 코드 수정이
필요 없다. 거래소 실행/재시작/시그널 처리/잔고 기반 자동 스케일링은 기존
multiperpdex.launcher.Launcher를 그대로 재사용한다.

사용법:
    cp config.example.yaml config.yaml   # Pacifica 계정 정보와 전략 파라미터를 채워넣기
    python run_momentum_pair.py [config.yaml 경로, 기본값 config.yaml]

config.yaml에는 지갑 개인키가 들어가므로 .gitignore에 등록돼 있다 - 절대 커밋하지 마세요.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from decimal import Decimal
from typing import Any

from multiperpdex.base import MultiPerpDex
from multiperpdex.launcher import Launcher
from multiperpdex.strategies import MomentumPairTrader

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("run_momentum_pair")

DEFAULT_CONFIG_PATH = "config.yaml"


def _build_trader(exchange: MultiPerpDex, strategy: dict[str, Any]) -> MomentumPairTrader:
    if type(exchange).__name__ != "PacificaExchange":
        raise NotImplementedError(
            f"MomentumPairTrader는 현재 Pacifica만 지원합니다 (받은 거래소: {type(exchange).__name__}). "
            "config.yaml에서 pacifica 외 다른 거래소는 enabled: false로 두세요."
        )

    dca_low, dca_high = strategy.get("dca_delay_range_seconds", [5.0, 30.0])
    order_low, order_high = strategy.get("order_jitter_range_seconds", [0.1, 1.0])

    return MomentumPairTrader(
        exchange=exchange,
        coin1=strategy["coin1"],
        coin2=strategy["coin2"],
        leverage=int(strategy["leverage"]),
        trading_margin=Decimal(str(strategy["trading_margin"])),
        trading_limit_count=int(strategy["trading_limit_count"]),
        entry_trigger_percent=Decimal(str(strategy["entry_trigger_percent"])),
        close_trigger_percent=Decimal(str(strategy["close_trigger_percent"])),
        stop_loss_percent=Decimal(str(strategy["stop_loss_percent"])),
        min_momentum_diff=Decimal(str(strategy["min_momentum_diff"])),
        scan_interval=float(strategy["scan_interval"]),
        candle_interval=strategy.get("candle_interval", "1m"),
        candle_limit=int(strategy.get("candle_limit", 250)),
        scan_interval_jitter_ratio=float(strategy.get("scan_interval_jitter_ratio", 0.2)),
        manage_interval=float(strategy.get("manage_interval", 5.0)),
        min_hold_seconds=float(strategy.get("min_hold_seconds", 120.0)),
        dca_delay_range=(float(dca_low), float(dca_high)),
        order_jitter_range=(float(order_low), float(order_high)),
    )


def main() -> None:
    config_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG_PATH
    launcher = Launcher(config_path, trader_factory=_build_trader)
    asyncio.run(launcher.run())


if __name__ == "__main__":
    main()
