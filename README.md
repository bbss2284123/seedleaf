# Seedleaf

멀티 퍼프 DEX 위에서 상대 모멘텀을 비교하고, 강한 자산은 Long / 약한 자산은 Short으로 운용하는 트레이딩 스택입니다. 단일 거래소용 매매 스크립트가 아니라, 여러 거래소 래퍼를 하나의 인터페이스로 묶고 전략, 런처, 안전장치, 실행 유틸을 조합할 수 있게 만든 구조입니다.

현재 가장 구체적으로 동작하는 예시는 Pacifica 기반 BTC/ETH 모멘텀 페어 트레이더입니다. 하지만 프로젝트의 방향은 Pacifica 전용 봇이 아니라, 거래소를 바꿔도 전략 코드를 크게 바꾸지 않는 `MultiPerpDex` 기반 트레이딩 프레임워크입니다.

## 이 저장소가 무엇인가

Seedleaf는 크립토 퍼프 거래소들을 공통 인터페이스로 감싸고, 그 위에서 모멘텀 페어 트레이딩, 볼륨 파밍, 거래소 간 가격 차이 스캐닝 같은 전략을 실험하기 위한 코드베이스입니다.

흔한 "확정 수익 봇" 저장소가 아닙니다. 실제 거래소 API, 레버리지, 수수료, 주문 실패, 재시작 복구, reduce-only 청산처럼 실전에서 바로 부딪히는 문제를 코드 구조 안에 넣어 다루는 쪽에 가깝습니다.

이런 분들에게 맞습니다.

- 여러 퍼프 DEX를 하나의 전략 엔진에서 다루고 싶은 분
- 단순 매수/매도 봇보다 상대 강도, 모멘텀, 페어 포지션 로직을 실험하고 싶은 분
- 거래소 래퍼와 전략 코드를 분리해서 재사용 가능한 구조를 만들고 싶은 분
- 작은 자본으로 실거래 환경의 API, 체결, 리스크 관리 흐름을 검증하고 싶은 분

## 핵심 아이디어

### MultiPerpDex 인터페이스

전략 코드는 거래소 SDK를 직접 보지 않습니다. `MultiPerpDex` 인터페이스만 바라봅니다.

```python
async def create_order(...)
async def get_position(...)
async def get_collateral(...)
async def get_mark_price(...)
async def get_orderbook(...)
async def cancel_orders(...)
async def update_leverage(...)
async def close(...)
```

새 거래소를 추가할 때는 이 인터페이스를 구현하고 `factory.py`에 등록합니다. 전략 쪽 코드는 가능한 그대로 둡니다.

### Momentum Pair Trader

현재 메인 전략은 BTC/ETH 같은 두 자산의 모멘텀 점수를 비교합니다.

- 점수가 강한 자산: Long
- 점수가 약한 자산: Short
- 점수 차이가 기준 이하로 약해지면 청산
- 방향이 뒤집히면 기존 포지션 정리 후 반대 방향 재진입
- 손실 구간에서는 설정된 한도 안에서 DCA
- 익절, 손절, 최소 보유시간, 랜덤 지터를 함께 적용

모멘텀 점수는 가격 변화율, 이동평균 정렬, RSI, 거래량 변화, Sharpe, 캔들 일관성 등을 조합해서 계산합니다.

### Safety First

이 프로젝트에서 가장 중요한 것은 "주문을 낼 수 있다"가 아니라 "잘못됐을 때 폭발 반경을 줄인다"입니다.

현재 포함된 방어 로직:

- `config.yaml` 비공개 운용
- 잔고 기반 포지션 스케일링
- DCA 총 마진 한도
- 수수료 대비 익절 목표 체크
- 재시작 시 기존 페어 포지션 복구
- 한쪽 다리만 체결된 경우 롤백
- 청산 주문 후 포지션 잔존 확인
- Pacifica reduce-only 청산
- 주문 타이밍 랜덤 지터

## 현재 포함된 모듈

```text
multiperpdex/
  analysis/             모멘텀 점수 계산
  exchanges/            거래소별 MultiPerpDex 구현
  execution/            maker-first 등 주문 실행 유틸
  strategies/           전략 모듈
  base.py               공통 거래소 인터페이스
  factory.py            거래소 생성 factory
  launcher.py           config 기반 실행/재시작/스케일링
  safety.py             수수료/DCA 안전장치
  symbols.py            거래소별 심볼 변환
  ws_pool.py            WebSocket pool

run_momentum_pair.py    모멘텀 페어 전략 실행 스크립트
run_volume_farmer.py    볼륨 파밍 전략 실행 스크립트
config.example.yaml     공개 가능한 설정 예시
```

## 지원 거래소 구조

`factory.py` 기준으로 다음 거래소 래퍼가 등록되어 있습니다.

- Hyperliquid
- Backpack
- Paradex
- EdgeX
- GRVT
- Lighter
- TreadFi
- Pacifica

단, 모든 거래소가 같은 수준으로 완성되어 있는 것은 아닙니다. 현재 모멘텀 페어 전략의 캔들 조회(`get_candles`)는 Pacifica 구현이 가장 구체적입니다. 다른 거래소에서 같은 전략을 돌리려면 해당 거래소의 캔들 API 구현이 필요합니다.

## Quick Start

### 1. 설치

```bash
git clone https://github.com/YOUR_USERNAME/seedleaf.git
cd seedleaf

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Windows에서는 가상환경 활성화 명령이 다릅니다.

```bash
.venv\Scripts\activate
```

### 2. 설정 파일 만들기

```bash
cp config.example.yaml config.yaml
```

`config.yaml`에 거래소 키와 전략 파라미터를 입력합니다.

중요: `config.yaml`은 절대 커밋하지 마세요. 개인키, 지갑 주소, API key가 들어갈 수 있습니다.

### 3. 모멘텀 페어 트레이더 실행

```bash
python run_momentum_pair.py config.yaml
```

현재 기본 예시는 Pacifica 중심입니다. 다른 거래소를 `enabled: true`로 켜려면 해당 거래소가 전략에 필요한 메서드를 모두 구현했는지 먼저 확인하세요.

## 설정 예시

```yaml
strategy:
  coin1: "BTC"
  coin2: "ETH"
  leverage: 20
  trading_margin: 1000
  trading_limit_count: 20
  entry_trigger_percent: 0.5
  close_trigger_percent: 3.0
  stop_loss_percent: 5.0
  min_momentum_diff: 4.0
  scan_interval: 60

  candle_interval: "1m"
  candle_limit: 250
  manage_interval: 5.0
  min_hold_seconds: 120.0

scaling:
  enabled: true
  reference_equity: 20000
  allocation_ratio: 0.8
  max_risk_ratio: 0.5

exchanges:
  pacifica:
    enabled: true
    fee_percent: 0.05
    keys:
      public_key: "..."
      agent_public_key: "..."
      agent_private_key: "..."
```

실제 운용에서는 `trading_margin`이 잔고 기준으로 스케일링됩니다. 작은 계정에서 과도한 DCA 횟수나 레버리지를 사용하면 설정 단계에서 에러가 나거나 청산 위험이 커질 수 있습니다.

## 전략들

### MomentumPairTrader

두 코인의 상대 모멘텀을 비교해서 페어 포지션을 잡습니다.

상태는 크게 두 가지입니다.

- `SCANNING`: 포지션 없음. 모멘텀 차이가 기준 이상이면 진입.
- `IN_POSITION`: 포지션 보유. 익절, 손절, 모멘텀 약화, 방향 전환, DCA 조건을 관리.

이 전략은 방향성 Long-only 전략이 아닙니다. 두 자산의 상대 강도에 베팅하는 구조입니다.

### VolumeFarmer

시장가 진입과 청산을 반복해 거래량을 만드는 단순 전략입니다. 비용 추정, 일일 비용 한도, 청산 재시도 로직이 포함되어 있습니다.

### GapArbitrage

여러 거래소의 동일 자산 가격을 비교해 가격 차이가 벌어진 구간을 탐지하고, 싼 곳 Long / 비싼 곳 Short 구조를 만드는 전략 템플릿입니다.

## 아키텍처 원칙

### Async-first

거래소 API 호출은 기본적으로 `asyncio` 기반입니다. 가격 조회, 주문, 포지션 확인을 비동기로 묶어 전략 지연을 줄입니다.

### Factory Pattern

거래소 생성은 `create_exchange("pacifica", keys)` 형태로 통일합니다. 전략은 특정 SDK 생성자나 인증 방식을 직접 알 필요가 없습니다.

### Strategy와 Exchange 분리

전략은 `MultiPerpDex` 인터페이스만 사용합니다. 거래소별 심볼 포맷, 서명, REST 스키마, lot size 반올림은 래퍼 안에 숨깁니다.

### Runtime Safety

실거래 봇은 "돌아가는 코드"보다 "멈출 때 안전한 코드"가 더 중요합니다. 이 저장소는 청산 실패, 한쪽 다리 체결 실패, 재시작 복구 같은 어색하고 현실적인 케이스를 우선적으로 다룹니다.

## 공개 저장소에 올리기 전 체크리스트

커밋 전에 반드시 확인하세요.

```bash
git status
```

다음 파일은 공개 저장소에 올리지 않는 것을 권장합니다.

- `config.yaml`
- `.env`
- `.venv/`
- `.multiperpdex_sessions/`
- `*.log`
- `MOMENTUM_PAIR_REVIEW.md`
- 실거래 주문 내역, 지갑 주소, API key가 들어간 모든 파일

## Roadmap

- 거래소별 `get_candles()` 구현 확대
- 드라이런 모드 추가
- Telegram 알림/컨트롤 플레인
- 포지션 상태 파일 영속화
- 테스트 스위트 추가
- 전략별 백테스트/리플레이 도구
- 거래소별 최소 주문 단위와 수수료 자동 조회

## Disclaimer

이 저장소의 어떤 내용도 투자, 법률, 세무 조언이 아닙니다. 크립토 트레이딩은 원금 손실 가능성이 크며, 레버리지 거래는 손실을 빠르게 확대할 수 있습니다.

직접 감사하지 않은 코드를 실자금으로 실행하지 마세요. 예시 설정은 설명용이며 수익을 보장하지 않습니다. 거래소 사용, API key 발급, 실거래 실행은 모두 사용자 본인의 판단과 책임입니다.

## License

아직 라이선스가 지정되어 있지 않습니다. 공개 배포를 의도한다면 코드에는 MIT, 문서에는 CC BY-NC 4.0 같은 조합을 검토할 수 있습니다.
