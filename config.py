from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

# fee_percent를 config에 안 적어뒀을 때 쓰는 보수적인 기본값(왕복 추정용 편도 %).
# 실제로는 거래소마다 수수료율이 다르니 config.yaml에 꼭 실제 값을 채워 넣어야 한다.
DEFAULT_FEE_PERCENT = Decimal("0.1")

# strategy 섹션에 반드시 있어야 하는 필드들. 하나라도 빠지면 config 로드 시점에 바로 에러.
REQUIRED_STRATEGY_FIELDS = [
    "coin1",
    "coin2",
    "leverage",
    "trading_margin",
    "trading_limit_count",
    "entry_trigger_percent",
    "close_trigger_percent",
    "stop_loss_percent",
    "min_momentum_diff",
    "scan_interval",
]


@dataclass
class ExchangeConfig:
    """exchanges.<name> 아래 설정 하나."""

    name: str
    enabled: bool
    keys: dict[str, Any] = field(default_factory=dict)
    # 편도 예상 수수료율(%). 익절 목표 대비 수수료 체크에 쓰인다. 거래소마다
    # 실제 수수료율이 다르므로 config.yaml에서 꼭 override할 것.
    fee_percent: Decimal = DEFAULT_FEE_PERCENT


@dataclass
class AppConfig:
    """config.yaml 전체를 담는 객체. 모든 파라미터를 여기 한 곳에서 관리한다.

    - strategy: 모든 거래소가 공유하는 전략 파라미터 (거래소별로 잔고에 맞게 스케일링됨)
    - scaling: 잔고 기반 오토 스케일링 설정
    - exchanges: 거래소 이름 -> {enabled, keys(인증 정보)}
    - telegram: 알림 설정 (현재는 값만 담아두고, 실제 전송 연동은 아직 없음)
    """

    strategy: dict[str, Any]
    scaling: dict[str, Any]
    exchanges: dict[str, ExchangeConfig]
    telegram: dict[str, Any]

    def enabled_exchanges(self) -> list[ExchangeConfig]:
        return [ex for ex in self.exchanges.values() if ex.enabled]


def load_config(path: str | Path) -> AppConfig:
    """config.yaml 하나를 읽어 AppConfig로 반환한다.

    strategy의 필수 필드가 빠져 있으면 ValueError를 던져서, 잘못된 설정으로
    거래소마다 다르게 실패하는 대신 시작 시점에 바로 알 수 있게 한다.
    """
    with open(path) as f:
        raw = yaml.safe_load(f) or {}

    strategy = raw.get("strategy", {})
    missing = [key for key in REQUIRED_STRATEGY_FIELDS if key not in strategy]
    if missing:
        raise ValueError(f"config.yaml의 strategy에 필수 항목이 없습니다: {missing}")

    scaling = raw.get("scaling", {"enabled": False})

    exchanges = {
        name: ExchangeConfig(
            name=name,
            enabled=cfg.get("enabled", False),
            keys=cfg.get("keys", {}),
            fee_percent=Decimal(str(cfg.get("fee_percent", DEFAULT_FEE_PERCENT))),
        )
        for name, cfg in raw.get("exchanges", {}).items()
    }

    telegram = raw.get("telegram", {"enabled": False})

    return AppConfig(strategy=strategy, scaling=scaling, exchanges=exchanges, telegram=telegram)
