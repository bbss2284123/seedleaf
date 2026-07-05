from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Any

from .analysis import Candle


class Side(str, Enum):
    """포지션/주문 방향."""

    LONG = "long"
    SHORT = "short"


@dataclass
class Position:
    """현재 보유 중인 포지션 정보."""

    symbol: str
    side: Side
    amount: Decimal
    entry_price: Decimal
    mark_price: Decimal
    unrealized_pnl: Decimal


@dataclass
class Order:
    """주문 정보."""

    order_id: str
    symbol: str
    side: Side
    amount: Decimal
    price: Decimal | None
    status: str


class MultiPerpDex(ABC):
    """여러 코인 선물(퍼프) 거래소를 하나의 규격으로 통합하는 베이스 클래스.

    이 클래스를 상속하는 모든 거래소 래퍼는 아래 abstractmethod를 반드시
    구현해야 하며, 그러지 않으면 인스턴스화 시점에 TypeError가 발생한다.
    전략 코드는 이 공통 인터페이스만 바라보고 동작하므로, 거래소가 몇 개가
    추가되든 전략 코드는 수정할 필요가 없다.
    """

    @abstractmethod
    async def create_order(
        self,
        symbol: str,
        side: Side,
        amount: Decimal,
        price: Decimal | None = None,
        post_only: bool = False,
    ) -> Order:
        """주문을 넣는다. price가 없으면 시장가로 즉시 체결한다.

        post_only=True면 즉시 체결(taker)될 주문은 거래소가 대신 거부해야
        한다 (Maker 전용). price가 None인 시장가 주문과 post_only=True를
        같이 쓰는 건 의미가 없으므로 구현체는 ValueError를 던져야 한다.
        post_only 주문이 거부되면 반환하는 Order의 status는 "rejected"여야
        한다 (예외를 던지지 않고, 호출 쪽에서 재시도 여부를 판단할 수 있게).
        """
        raise NotImplementedError

    @abstractmethod
    async def get_position(self, symbol: str) -> Position | None:
        """symbol에 대한 현재 포지션(Long/Short, 수량, 진입가, 손익 등)을 가져온다.

        포지션이 없으면 None을 반환한다.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_collateral(self) -> Decimal:
        """계좌 담보(잔고)를 조회한다."""
        raise NotImplementedError

    @abstractmethod
    async def get_mark_price(self, symbol: str) -> Decimal:
        """symbol의 현재 마크 가격(코인 가격)을 조회한다."""
        raise NotImplementedError

    @abstractmethod
    async def get_orderbook(self, symbol: str) -> dict[str, Any]:
        """symbol의 호가창(매수/매도 호가 목록)을 조회한다."""
        raise NotImplementedError

    @abstractmethod
    async def cancel_orders(self, symbol: str) -> None:
        """symbol에 대한 미체결 주문을 전부 취소한다."""
        raise NotImplementedError

    @abstractmethod
    async def update_leverage(self, symbol: str, leverage: int) -> None:
        """symbol의 레버리지를 변경한다.

        레버리지는 적은 돈으로 큰 금액을 거래하는 배율이다.
        예를 들어 10배면 100달러로 1000달러어치 거래가 가능하다.
        """
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """프로그램 종료 시 연결(웹소켓/세션 등)을 정리한다."""
        raise NotImplementedError

    # 기본 구현: 서브클래스에서 그대로 써도 되고, 필요하면 오버라이드해도 된다.

    async def close_position(self, symbol: str, position: Position) -> Order:
        """포지션의 반대 방향으로 시장가 주문을 넣어 청산한다."""
        opposite_side = Side.SHORT if position.side == Side.LONG else Side.LONG
        return await self.create_order(
            symbol=symbol,
            side=opposite_side,
            amount=position.amount,
            price=None,
        )

    async def get_open_orders(self, symbol: str) -> list[Order]:
        """아직 체결되지 않은 주문 목록을 가져온다.

        기본 구현은 서브클래스가 `self.client`에 거래소 라이브러리의 클라이언트
        객체를 들고 있고, 그 객체가 `fetch_open_orders(symbol)`(async) 메서드를
        제공한다고 가정하고 그대로 위임한다. 거래소 라이브러리의 메서드 이름이
        다르면 서브클래스에서 이 메서드를 오버라이드한다.
        """
        client = getattr(self, "client", None)
        if client is None or not hasattr(client, "fetch_open_orders"):
            raise NotImplementedError(
                "get_open_orders 기본 구현을 쓰려면 self.client에 "
                "fetch_open_orders(symbol) 메서드가 있는 거래소 클라이언트를 "
                "설정하거나, 이 메서드를 직접 오버라이드해야 합니다."
            )
        return await client.fetch_open_orders(symbol)

    async def get_candles(self, symbol: str, interval: str, limit: int = 300) -> list[Candle]:
        """symbol의 과거 캔들(오래된 것 -> 최신 순)을 가져온다.

        기본 구현은 지원하지 않는다는 에러를 던진다. 캔들 조회를 지원하는
        거래소(예: Pacifica)의 서브클래스에서 이 메서드를 오버라이드해야 한다.
        """
        raise NotImplementedError(
            f"{type(self).__name__}은(는) get_candles를 지원하지 않습니다. "
            "캔들 조회가 필요하면 이 메서드를 오버라이드하세요."
        )
