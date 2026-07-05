from __future__ import annotations

import importlib
from typing import Any

from .base import MultiPerpDex

# 거래소 이름 -> (모듈 경로, 클래스 이름).
# 모듈은 create_exchange가 호출되는 시점에만 지연 임포트(lazy import)된다.
# 거래소마다 필요한 의존 라이브러리가 다르고 무거우므로, 실제로 쓰는
# 거래소의 코드만 로드하기 위함이다. (안 그러면 여러 거래소를 한꺼번에
# 임포트할 때 시작 시간이 크게 늘어난다.)
_EXCHANGE_REGISTRY: dict[str, tuple[str, str]] = {
    "hyperliquid": (".exchanges.hyperliquid", "HyperliquidExchange"),
    "backpack": (".exchanges.backpack", "BackpackExchange"),
    "paradex": (".exchanges.paradex", "ParadexExchange"),
    "edgex": (".exchanges.edgex", "EdgeXExchange"),
    "grvt": (".exchanges.grvt", "GrvtExchange"),
    "lighter": (".exchanges.lighter", "LighterExchange"),
    "treadfi": (".exchanges.treadfi", "TreadFiExchange"),
    "pacifica": (".exchanges.pacifica", "PacificaExchange"),
}


def create_exchange(
    name: str,
    credentials: dict[str, Any] | None = None,
    **kwargs: Any,
) -> MultiPerpDex:
    """거래소 이름 하나로 MultiPerpDex 인스턴스를 생성한다.

    예: exchange = create_exchange("hyperliquid", {"private_key": "..."})

    호출된 거래소에 해당하는 모듈만 그 시점에 임포트되므로, 쓰지 않는
    거래소의 무거운 의존 라이브러리는 아예 로드되지 않는다.
    """
    key = name.lower()
    entry = _EXCHANGE_REGISTRY.get(key)
    if entry is None:
        supported = ", ".join(sorted(_EXCHANGE_REGISTRY))
        raise ValueError(f"지원하지 않는 거래소입니다: {name} (지원 목록: {supported})")

    module_path, class_name = entry
    module = importlib.import_module(module_path, package=__package__)
    exchange_cls = getattr(module, class_name)
    return exchange_cls(credentials or {}, **kwargs)
